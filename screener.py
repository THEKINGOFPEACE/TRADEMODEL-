"""
Asset Screener Engine
Provides quantitative filtering, ranking, and technical scanning across:
- US Tech & Growth
- Indian Equities (NSE / BSE)
- Cryptocurrencies
- Commodities & Global Currencies
"""

import time
import concurrent.futures
from data_loader import fetch_ohlcv, COMMON_ALIASES
from indicators import compute_indicators, evaluate_technical_score

# Master Asset Universe
SCREENER_UNIVERSE = [
    # US Tech
    {"symbol": "NVDA", "name": "NVIDIA Corporation", "category": "us_tech", "sector": "Semiconductors"},
    {"symbol": "AAPL", "name": "Apple Inc.", "category": "us_tech", "sector": "Consumer Electronics"},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "category": "us_tech", "sector": "Software & Cloud"},
    {"symbol": "TSLA", "name": "Tesla, Inc.", "category": "us_tech", "sector": "Automotive / EV"},
    {"symbol": "GOOGL", "name": "Alphabet Inc.", "category": "us_tech", "sector": "Internet Services"},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "category": "us_tech", "sector": "E-Commerce & Cloud"},
    {"symbol": "META", "name": "Meta Platforms Inc.", "category": "us_tech", "sector": "Social Media & VR"},
    {"symbol": "QQQ", "name": "Invesco QQQ Trust", "category": "us_tech", "sector": "Tech Index ETF"},
    {"symbol": "SPY", "name": "SPDR S&P 500 ETF Trust", "category": "us_tech", "sector": "Broad Market ETF"},

    # Indian Equities (NSE)
    {"symbol": "JAGRAN.NS", "name": "Jagran Prakashan Ltd", "category": "indian_nse", "sector": "Media & Publishing"},
    {"symbol": "TATSILV.NS", "name": "Tata Silver ETF", "category": "indian_nse", "sector": "Silver Commodity ETF"},
    {"symbol": "RELIANCE.NS", "name": "Reliance Industries Ltd", "category": "indian_nse", "sector": "Energy & Retail"},
    {"symbol": "TCS.NS", "name": "Tata Consultancy Services", "category": "indian_nse", "sector": "IT & Consulting"},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank Ltd", "category": "indian_nse", "sector": "Banking & Finance"},
    {"symbol": "INFY.NS", "name": "Infosys Ltd", "category": "indian_nse", "sector": "IT & Services"},
    {"symbol": "TMPV.NS", "name": "Tata Motors Ltd", "category": "indian_nse", "sector": "Automotive"},
    {"symbol": "SBIN.NS", "name": "State Bank of India", "category": "indian_nse", "sector": "Public Banking"},
    {"symbol": "ITC.NS", "name": "ITC Ltd", "category": "indian_nse", "sector": "FMCG"},

    # Crypto
    {"symbol": "BTC-USD", "name": "Bitcoin USD", "category": "crypto", "sector": "Digital Gold"},
    {"symbol": "ETH-USD", "name": "Ethereum USD", "category": "crypto", "sector": "Smart Contracts"},
    {"symbol": "SOL-USD", "name": "Solana USD", "category": "crypto", "sector": "High-Throughput L1"},
    {"symbol": "XRP-USD", "name": "Ripple USD", "category": "crypto", "sector": "Cross-Border Payments"},
    {"symbol": "DOGE-USD", "name": "Dogecoin USD", "category": "crypto", "sector": "Meme Store of Value"},
    {"symbol": "ADA-USD", "name": "Cardano USD", "category": "crypto", "sector": "Proof of Stake L1"},

    # Commodities & Forex
    {"symbol": "GC=F", "name": "Gold Continuous Futures", "category": "commodities", "sector": "Precious Metals"},
    {"symbol": "SI=F", "name": "Silver Continuous Futures", "category": "commodities", "sector": "Precious Metals"},
    {"symbol": "CL=F", "name": "Crude Oil Futures", "category": "commodities", "sector": "Energy"},
    {"symbol": "NG=F", "name": "Natural Gas Futures", "category": "commodities", "sector": "Energy"},
    {"symbol": "EURUSD=X", "name": "EUR / USD", "category": "commodities", "sector": "Foreign Exchange"},
]

# Simple in-memory cache to ensure sub-100ms screener responses
_CACHE = {
    "timestamp": 0,
    "data": []
}


def _scan_single_asset(item: dict) -> dict:
    sym = item["symbol"]
    try:
        df, meta = fetch_ohlcv(sym, range_period="3mo")
        if df.empty or len(df) < 5:
            return None

        df = compute_indicators(df)
        score_info = evaluate_technical_score(df)
        curr_price = float(meta.get("regularMarketPrice", df["Close"].iloc[-1]))
        prev_close = float(df["Close"].iloc[-2]) if len(df) >= 2 else curr_price
        chg_pct = round(((curr_price - prev_close) / prev_close) * 100.0, 2)

        # 5-day return momentum proxy for win prob
        ret_5d = float(df["Return_5d"].iloc[-1]) if "Return_5d" in df and len(df) >= 5 else 0.0
        win_prob = min(max(round(50.0 + (score_info["score"] * 0.35), 1), 25.0), 92.0)

        # Max gain target
        atr_pct = float(df["ATR_Pct"].iloc[-1]) if "ATR_Pct" in df else 2.5
        max_gain_pct = round(max(atr_pct * 2.2, 3.5), 2)
        if score_info["score"] < -15:
            max_gain_label = f"+{max_gain_pct}% (Short)"
        else:
            max_gain_label = f"+{max_gain_pct}%"

        currency = meta.get("currency", "USD")

        return {
            "symbol": sym,
            "name": item["name"],
            "category": item["category"],
            "sector": item["sector"],
            "price": round(curr_price, 2),
            "currency": currency,
            "change_pct": chg_pct,
            "score": score_info["score"],
            "signal": score_info["rating"],
            "win_prob": win_prob,
            "max_gain": max_gain_label,
            "rsi": score_info["rsi"],
            "volume_ratio": score_info["vol_ratio"],
        }
    except Exception as e:
        return None


def get_screener_data(category_filter: str = "all") -> list[dict]:
    """
    Returns screened assets with parallel thread execution and 60-second caching.
    """
    global _CACHE
    now = time.time()

    # Refresh cache if older than 90 seconds
    if now - _CACHE["timestamp"] > 90 or not _CACHE["data"]:
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            future_to_item = {executor.submit(_scan_single_asset, item): item for item in SCREENER_UNIVERSE}
            for future in concurrent.futures.as_completed(future_to_item):
                res = future.result()
                if res:
                    results.append(res)
        _CACHE["data"] = sorted(results, key=lambda x: x["score"], reverse=True)
        _CACHE["timestamp"] = now

    all_data = _CACHE["data"]
    if category_filter and category_filter != "all":
        return [x for x in all_data if x["category"] == category_filter]
    return all_data


if __name__ == "__main__":
    t0 = time.time()
    res = get_screener_data("all")
    print(f"Scanned {len(res)} assets in {round(time.time() - t0, 2)}s")
    for r in res[:5]:
        print(f"[{r['signal']:<12}] {r['symbol']:<10} {r['price']} {r['currency']} ({r['change_pct']:+5.2f}%) | Score: {r['score']:+3d}")
