"""
Market Data Loader & Universal URL / Ticker Resolver
Supports:
- Direct tickers: AAPL, BTC-USD, NVDA, TSLA, GC=F (Gold), EURUSD=X
- Product/Asset names: "Bitcoin", "Apple", "Gold", "Solana", "Nvidia"
- Trading platform URLs: TradingView, Yahoo Finance, Binance, CoinMarketCap, etc.
- Multi-source fallback: Direct Yahoo Chart API, Patched yfinance, and Binance API
"""

import re
import json
import time
import urllib.parse
import datetime
import pandas as pd
import numpy as np

# In-memory cache so 1-second live quote polling never re-scrapes Groww/TradingView URLs
_SYMBOL_RESOLVE_CACHE: dict[str, tuple[float, dict]] = {}

try:
    import curl_cffi.requests as req_session
except ImportError:
    import requests as req_session

COMMON_ALIASES = {
    "BITCOIN": "BTC-USD",
    "BTC": "BTC-USD",
    "ETHEREUM": "ETH-USD",
    "ETH": "ETH-USD",
    "SOLANA": "SOL-USD",
    "SOL": "SOL-USD",
    "RIPPLE": "XRP-USD",
    "XRP": "XRP-USD",
    "CARDANO": "ADA-USD",
    "DOGECOIN": "DOGE-USD",
    "DOGE": "DOGE-USD",
    "BNB": "BNB-USD",
    "GOLD": "GC=F",
    "SILVER": "SI=F",
    "CRUDE OIL": "CL=F",
    "OIL": "CL=F",
    "NATURAL GAS": "NG=F",
    "APPLE": "AAPL",
    "TESLA": "TSLA",
    "NVIDIA": "NVDA",
    "MICROSOFT": "MSFT",
    "AMAZON": "AMZN",
    "GOOGLE": "GOOGL",
    "ALPHABET": "GOOGL",
    "META": "META",
    "FACEBOOK": "META",
    "NETFLIX": "NFLX",
    "SP500": "^GSPC",
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "DOW": "^DJI",
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}


def resolve_symbol(raw_input: str) -> dict:
    """
    Parses any raw input: URL, company name, crypto name, or ticker symbol.
    Returns dict: {'symbol': '...', 'name': '...', 'source': '...'}
    """
    cleaned = raw_input.strip()
    if not cleaned:
        return {"symbol": "BTC-USD", "name": "Bitcoin USD", "source": "default"}

    # 1. Check if it's a URL
    if cleaned.startswith("http://") or cleaned.startswith("https://"):
        # Groww: https://groww.in/stocks/jagran-prakashan-ltd or https://groww.in/etfs/tata-silver-exchange-traded-fund
        groww_match = re.search(r"groww\.in/(?:stocks|etfs|indices|mutual-funds)/([a-zA-Z0-9\-]+)", cleaned, re.IGNORECASE)
        if groww_match:
            slug = groww_match.group(1).lower()
            try:
                # Scrape Groww page for exact NSE/BSE script codes
                r_gw = req_session.get(cleaned, headers=HEADERS, verify=False, timeout=10)
                if r_gw.status_code == 200:
                    m_data = re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', r_gw.text, re.DOTALL)
                    if m_data:
                        d_gw = json.loads(m_data.group(1))
                        pp = d_gw.get("props", {}).get("pageProps", {})
                        stk = pp.get("stockData") or pp.get("etfData") or pp.get("indexData") or pp.get("data") or {}
                        h_gw = stk.get("header", {})
                        nse = h_gw.get("nseScriptCode")
                        bse = h_gw.get("bseScriptCode")
                        disp_name = h_gw.get("displayName") or h_gw.get("shortName") or slug.replace("-", " ").title()
                        if nse:
                            return {"symbol": f"{nse.upper()}.NS", "name": disp_name, "source": "groww_nse"}
                        elif bse:
                            return {"symbol": f"{bse}.BO", "name": disp_name, "source": "groww_bse"}
            except Exception:
                pass

            # Fallback for Groww: clean slug search
            clean_q = slug.replace("-", " ")
            clean_q = re.sub(r"\bcorpn\b", "corporation", clean_q, flags=re.IGNORECASE)
            clean_q = re.sub(r"\binds\b", "industries", clean_q, flags=re.IGNORECASE)
            clean_q = re.sub(r"\b(ltd|limited|corp|inc|pvt|exchange|traded|fund|etf)\b", "", clean_q, flags=re.IGNORECASE).strip()
            try:
                url_search = f"https://query1.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(clean_q)}&quotesCount=5&newsCount=0"
                r_s = req_session.get(url_search, headers=HEADERS, verify=False, timeout=8)
                if r_s.status_code == 200:
                    quotes = r_s.json().get("quotes", [])
                    ind_quote = next((q for q in quotes if q.get("symbol", "").endswith((".NS", ".BO"))), None)
                    chosen = ind_quote or (quotes[0] if quotes else None)
                    if chosen:
                        return {
                            "symbol": chosen.get("symbol", "").upper(),
                            "name": chosen.get("shortname") or chosen.get("longname") or clean_q.title(),
                            "source": "groww_search_fallback"
                        }
            except Exception:
                pass
            cleaned = clean_q

        # TradingView symbol: https://www.tradingview.com/symbols/NASDAQ-AAPL/ or BINANCE-BTCUSDT/ or NSE-TCS/
        tv_match = re.search(r"(?:in\.)?tradingview\.com/symbols/(?:([a-zA-Z0-9]+)-)?([a-zA-Z0-9]+)", cleaned, re.IGNORECASE)
        if tv_match:
            exchange = (tv_match.group(1) or "").upper()
            sym = tv_match.group(2).upper()
            if exchange == "NSE":
                return {"symbol": f"{sym}.NS", "name": f"{sym} (NSE)", "source": "tradingview_nse"}
            elif exchange == "BSE":
                return {"symbol": f"{sym}.BO", "name": f"{sym} (BSE)", "source": "tradingview_bse"}
            elif sym.endswith("USDT"):
                sym = f"{sym[:-4]}-USD"
            return {"symbol": sym, "name": sym, "source": "tradingview_url"}

        # Upstox: https://upstox.com/stocks/jagran-prakashan-share-price/ or /stocks/reliance-industries-ltd/
        upstox_match = re.search(r"upstox\.com/stocks/([a-zA-Z0-9\-]+)", cleaned, re.IGNORECASE)
        if upstox_match:
            slug = upstox_match.group(1).replace("-share-price", "").replace("-", " ")
            clean_q = re.sub(r"\b(ltd|limited|corp|inc|pvt)\b", "", slug, flags=re.IGNORECASE).strip()
            cleaned = clean_q

        # Moneycontrol: https://www.moneycontrol.com/india/stockpricequote/...
        mc_match = re.search(r"moneycontrol\.com/india/stockpricequote/[^/]+/([a-zA-Z0-9\-]+)", cleaned, re.IGNORECASE)
        if mc_match:
            slug = mc_match.group(1).replace("-", " ")
            clean_q = re.sub(r"\b(ltd|limited|corp|inc|pvt)\b", "", slug, flags=re.IGNORECASE).strip()
            cleaned = clean_q

        # Yahoo Finance: https://finance.yahoo.com/quote/NVDA/
        yf_match = re.search(r"finance\.yahoo\.com/quote/([^/?&#]+)", cleaned, re.IGNORECASE)
        if yf_match:
            sym = yf_match.group(1).upper()
            return {"symbol": sym, "name": sym, "source": "yahoo_url"}

        # Binance: https://www.binance.com/en/trade/SOL_USDT
        bn_match = re.search(r"binance\.com/[a-z]{2,5}/trade/([a-zA-Z0-9]+)_([a-zA-Z0-9]+)", cleaned, re.IGNORECASE)
        if bn_match:
            base = bn_match.group(1).upper()
            quote = bn_match.group(2).upper().replace("USDT", "USD")
            sym = f"{base}-{quote}"
            return {"symbol": sym, "name": f"{base}/{quote}", "source": "binance_url"}

        # CoinMarketCap: https://coinmarketcap.com/currencies/solana/
        cmc_match = re.search(r"coinmarketcap\.com/currencies/([a-zA-Z0-9\-]+)", cleaned, re.IGNORECASE)
        if cmc_match:
            slug = cmc_match.group(1).replace("-", " ")
            cleaned = slug

    # 2. Check common aliases
    upper_input = cleaned.upper().replace("-", " ").replace("_", " ").strip()
    if upper_input in COMMON_ALIASES:
        sym = COMMON_ALIASES[upper_input]
        return {"symbol": sym, "name": cleaned.title(), "source": "alias_lookup"}

    # 3. Direct ticker check (e.g. BTC-USD, AAPL, GC=F)
    if re.match(r"^[A-Za-z0-9\.\-=]{1,10}$", cleaned) and not " " in cleaned:
        sym = cleaned.upper()
        # Crypto heuristic: if 3-4 chars like BTC, ETH, SOL, XRP and no dash, try crypto pair
        if sym in ["BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "AVAX", "DOT", "LINK", "BNB"]:
            sym = f"{sym}-USD"
        return {"symbol": sym, "name": sym, "source": "direct_symbol"}

    # 4. Search via Yahoo Autocomplete API
    try:
        encoded_query = urllib.parse.quote(cleaned)
        url = f"https://query1.finance.yahoo.com/v1/finance/search?q={encoded_query}&quotesCount=5&newsCount=0"
        resp = req_session.get(url, headers=HEADERS, verify=False, timeout=6)
        if resp.status_code == 200:
            data = resp.json()
            quotes = data.get("quotes", [])
            if quotes:
                top = quotes[0]
                sym = top.get("symbol", "").upper()
                name = top.get("shortname") or top.get("longname") or sym
                return {"symbol": sym, "name": name, "source": "autocomplete"}
    except Exception:
        pass

    # Fallback to normalized uppercase
    fallback = re.sub(r"[^A-Za-z0-9\-=]", "", cleaned).upper()
    return {"symbol": fallback, "name": cleaned, "source": "fallback"}


def fetch_ohlcv(symbol: str, range_period: str = "1y", interval: str = "1d") -> tuple[pd.DataFrame, dict]:
    """
    Fetches OHLCV historical candlestick data.
    range_period: '1mo', '3mo', '6mo', '1y', '2y', '5y'
    interval: '1d', '1wk', '1h'
    Returns (DataFrame with DatetimeIndex and columns [Open, High, Low, Close, Volume], metadata dict)
    """
    # Standardize range period for Yahoo API
    api_range = range_period
    if api_range in ["1M", "1m"]:
        api_range = "1mo"
    elif api_range in ["3M", "3m"]:
        api_range = "3mo"
    elif api_range in ["6M", "6m"]:
        api_range = "6mo"
    elif api_range in ["1Y", "1y"]:
        api_range = "1y"

    meta = {
        "symbol": symbol,
        "currency": "USD",
        "name": symbol,
        "exchange": "MARKET",
        "regularMarketPrice": 0.0,
        "previousClose": 0.0,
        "fiftyTwoWeekHigh": 0.0,
        "fiftyTwoWeekLow": 0.0,
    }

    df = pd.DataFrame()

    # 1. Primary method: Direct Yahoo Finance v8 Chart API
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range={api_range}&interval={interval}&includePrePost=false"
        resp = req_session.get(url, headers=HEADERS, verify=False, timeout=8)
        if resp.status_code == 200:
            payload = resp.json()
            chart_res = payload.get("chart", {}).get("result", [])
            if chart_res:
                result = chart_res[0]
                chart_meta = result.get("meta", {})
                meta["currency"] = chart_meta.get("currency", "USD")
                meta["exchange"] = chart_meta.get("exchangeName", "NMS")
                meta["regularMarketPrice"] = chart_meta.get("regularMarketPrice", 0.0)
                meta["previousClose"] = chart_meta.get("previousClose", chart_meta.get("chartPreviousClose", 0.0))
                meta["fiftyTwoWeekHigh"] = chart_meta.get("fiftyTwoWeekHigh", 0.0)
                meta["fiftyTwoWeekLow"] = chart_meta.get("fiftyTwoWeekLow", 0.0)
                meta["name"] = chart_meta.get("symbol", symbol)

                timestamps = result.get("timestamp", [])
                quotes = result.get("indicators", {}).get("quote", [{}])[0]

                if timestamps and quotes:
                    raw_data = {
                        "Open": quotes.get("open", []),
                        "High": quotes.get("high", []),
                        "Low": quotes.get("low", []),
                        "Close": quotes.get("close", []),
                        "Volume": quotes.get("volume", []),
                    }
                    dt_index = [datetime.datetime.fromtimestamp(ts) for ts in timestamps]
                    df = pd.DataFrame(raw_data, index=pd.DatetimeIndex(dt_index))
                    df = df.dropna(subset=["Close", "Open", "High", "Low"])
                    df = df[(df["High"] > 0) & (df["Low"] > 0) & (df["Close"] > 0)]
    except Exception as e:
        df = pd.DataFrame()

    # 2. Secondary fallback: Patched yfinance
    if df.empty:
        try:
            import yfinance as yf
            # Patch curl_cffi session to bypass SSL
            try:
                import curl_cffi.requests as req
                orig_init = req.Session.__init__
                req.Session.__init__ = lambda self, *args, **kwargs: (kwargs.update({"verify": False}), orig_init(self, *args, **kwargs))[1]
            except Exception:
                pass

            ticker_obj = yf.Ticker(symbol)
            hist = ticker_obj.history(period=api_range, interval=interval)
            if not hist.empty:
                df = hist[["Open", "High", "Low", "Close", "Volume"]].copy()
                info = ticker_obj.fast_info
                meta["regularMarketPrice"] = getattr(info, "last_price", 0.0) or (df["Close"].iloc[-1] if not df.empty else 0.0)
                meta["fiftyTwoWeekHigh"] = getattr(info, "year_high", 0.0)
                meta["fiftyTwoWeekLow"] = getattr(info, "year_low", 0.0)
        except Exception:
            pass

    # Clean & validate
    if not df.empty:
        df = df.sort_index()
        # Fill any missing volume with 0
        df["Volume"] = df["Volume"].fillna(0.0)
        # Ensure latest price matches last close if 0
        if meta["regularMarketPrice"] == 0.0:
            meta["regularMarketPrice"] = float(df["Close"].iloc[-1])
        if meta["fiftyTwoWeekHigh"] == 0.0:
            meta["fiftyTwoWeekHigh"] = float(df["High"].max())
        if meta["fiftyTwoWeekLow"] == 0.0:
            meta["fiftyTwoWeekLow"] = float(df["Low"].min())

    return df, meta


def resolve_symbol_cached(raw_input: str, ttl_seconds: int = 300) -> dict:
    """Cached wrapper around resolve_symbol for fast 1-second live polling."""
    key = raw_input.strip().lower()
    now = time.time()
    cached = _SYMBOL_RESOLVE_CACHE.get(key)
    if cached and (now - cached[0]) < ttl_seconds:
        return cached[1]
    res = resolve_symbol(raw_input)
    _SYMBOL_RESOLVE_CACHE[key] = (now, res)
    return res


def fetch_live_quote(raw_input: str, include_intraday: bool = True) -> dict:
    """
    Fetches ultra-fast live quote & intraday 1-minute ticks for real-time 1-second streaming charts,
    including session High Value, Low Value, Current/End Price, and High-to-End spread.
    """
    resolved = resolve_symbol_cached(raw_input)
    symbol = resolved["symbol"]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1d&interval=1m&includePrePost=true"
    try:
        resp = req_session.get(url, headers=HEADERS, verify=False, timeout=5)
        if resp.status_code != 200:
            return {"success": False, "symbol": symbol, "error": f"HTTP {resp.status_code}"}

        payload = resp.json()
        chart_res = payload.get("chart", {}).get("result", [])
        if not chart_res:
            return {"success": False, "symbol": symbol, "error": "Empty live feed"}

        result = chart_res[0]
        m = result.get("meta", {})
        timestamps = result.get("timestamp") or []
        quotes = (result.get("indicators", {}).get("quote") or [{}])[0]
        closes = quotes.get("close") or []
        highs = quotes.get("high") or []
        lows = quotes.get("low") or []

        valid_pts = [
            (ts, float(c))
            for ts, c in zip(timestamps, closes)
            if ts is not None and c is not None and c > 0
        ]
        valid_highs = [float(h) for h in highs if h is not None and h > 0]
        valid_lows = [float(l) for l in lows if l is not None and l > 0]

        live_price = float(m.get("regularMarketPrice") or (valid_pts[-1][1] if valid_pts else 0.0))
        prev_close = float(m.get("chartPreviousClose") or m.get("previousClose") or live_price)
        day_high = float(m.get("regularMarketDayHigh") or (max(valid_highs) if valid_highs else live_price))
        day_low = float(m.get("regularMarketDayLow") or (min(valid_lows) if valid_lows else live_price))
        day_high = max(day_high, live_price)
        day_low = min(day_low, live_price)

        change = live_price - prev_close
        change_pct = (change / prev_close * 100.0) if prev_close > 0 else 0.0
        high_to_end_diff = live_price - day_high
        high_to_end_pct = (high_to_end_diff / day_high * 100.0) if day_high > 0 else 0.0

        ticks = []
        if include_intraday and valid_pts:
            for ts, val in valid_pts[-45:]:
                ticks.append({
                    "time": datetime.datetime.fromtimestamp(ts).strftime("%H:%M:%S"),
                    "price": round(val, 4),
                })

        return {
            "success": True,
            "symbol": symbol,
            "name": resolved.get("name", symbol),
            "currency": m.get("currency", "USD"),
            "market_state": m.get("marketState", "REGULAR"),
            "price": round(live_price, 4),
            "previous_close": round(prev_close, 4),
            "day_high": round(day_high, 4),
            "day_low": round(day_low, 4),
            "change": round(change, 4),
            "change_pct": round(change_pct, 2),
            "high_to_end_diff": round(high_to_end_diff, 4),
            "high_to_end_pct": round(high_to_end_pct, 2),
            "volume": int(m.get("regularMarketVolume") or 0),
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
            "ticks": ticks,
        }
    except Exception as e:
        return {"success": False, "symbol": symbol, "error": str(e)}


if __name__ == "__main__":
    test_queries = [
        "https://www.tradingview.com/symbols/NASDAQ-AAPL/",
        "bitcoin",
        "NVDA",
        "gold",
    ]
    for q in test_queries:
        res = resolve_symbol(q)
        print(f"Query: '{q}' -> Resolved: {res}")
        df, m = fetch_ohlcv(res["symbol"], range_period="1mo")
        print(f"Data: {len(df)} candles, Current: {m['regularMarketPrice']} {m['currency']}")
