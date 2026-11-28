"""
Trading AI Analyst - Fast Command Line Interface (CLI)
Usage:
    python analyze.py BTC-USD
    python analyze.py AAPL
    python analyze.py "https://www.tradingview.com/symbols/NASDAQ-NVDA/"
    python analyze.py gold
"""

import sys
import argparse
from engine import run_full_analysis


def print_banner():
    print("=" * 76)
    print("   AI TRADING ANALYST - LOCAL MULTI-HORIZON & SENTIMENT FORECAST")
    print("=" * 76)


def format_cli_report(res: dict):
    if not res.get("success"):
        print(f"\n[ERROR] {res.get('error')}\n")
        return

    sym = res["symbol"]
    name = res["asset_name"]
    price = res["current_price"]
    currency = res["currency"]
    rating = res["technical_rating"]
    score = res["technical_score"]
    trade = res["trade_setup"]
    ml = res["ml_forecast"]
    sentiment = res["sentiment"]
    ai = res["ai_report"]

    print_banner()
    print(f" Asset:           {name} ({sym})")
    print(f" Current Price:   {price:,.2f} {currency}")
    print(f" Technical Score: {score:+d}/100 -> {rating}")
    print(f" Trade Setup:     {trade.get('direction')} | Win Probability: {ml.get('win_probability')}%\n")

    # Trade Setup Box
    print("-" * 76)
    print(" [ACTIONABLE TRADE EXECUTION SETUP]")
    print("-" * 76)
    print(f"   * Entry Zone:            {trade.get('entry_range')} {currency}")
    print(f"   * Take-Profit 1 (Target): {trade.get('take_profit_1'):,.2f} {currency} ({trade.get('take_profit_1_pct'):+.2f}%)")
    print(f"   * Take-Profit 2 (Max Up): {trade.get('take_profit_2'):,.2f} {currency} ({trade.get('take_profit_2_pct'):+.2f}%)")
    print(f"   * Stop-Loss:             {trade.get('stop_loss'):,.2f} {currency} ({trade.get('stop_loss_pct'):-.2f}%)")
    print(f"   * Risk/Reward Ratio:     {trade.get('risk_reward_ratio')}")
    print(f"   * Max Profit Potential:  {trade.get('max_gain_potential')}\n")

    # Day-wise ML Forecast Table
    print("-" * 76)
    print(" [MULTI-HORIZON MACHINE LEARNING PERFORMANCE PROJECTION]")
    print("-" * 76)
    print(f" {'Horizon':<8} | {'Target Price':<14} | {'Expected High':<14} | {'Upside %':<10} | {'Win Prob %':<10}")
    print(" " + "-" * 72)
    for d in ml.get("day_wise", []):
        day_label = f"Day {d['day']}"
        tgt = f"{d['target']:,.2f} {currency}"
        high = f"{d['high']:,.2f} {currency}"
        up_pct = f"+{d['high_potential_pct']:.2f}%"
        win_p = f"{d['prob_up']:.1f}%"
        print(f" {day_label:<8} | {tgt:<14} | {high:<14} | {up_pct:<10} | {win_p:<10}")
    print()

    # Internet & News Sentiment
    print("-" * 76)
    print(f" [INTERNET & MARKET SENTIMENT] -> {sentiment.get('overall_sentiment')} ({sentiment.get('sentiment_score'):+d}/100)")
    print("-" * 76)
    print(f"   Sentiment Breakdown: {sentiment.get('bullish_pct')}% Bullish | {sentiment.get('neutral_pct')}% Neutral | {sentiment.get('bearish_pct')}% Bearish")
    print("   Recent Financial News Headlines:")
    for a in sentiment.get("articles", [])[:3]:
        badge = f"[{a['badge']}]"
        print(f"    * {badge:<9} {a['title'][:65]}... ({a['publisher']})")
    print()

    # Technical Signals & Patterns
    print("-" * 76)
    print(" [KEY CHART SIGNALS & TECHNICAL INDICATORS]")
    print("-" * 76)
    ind = res["indicators"]
    print(f"   RSI (14): {ind['rsi']} | MACD Hist: {ind['macd'] - ind['macd_signal']:+.3f} | ATR: {ind['atr']} ({ind['atr_pct']}%)")
    for sig in res["technical_signals"][:4]:
        print(f"   > {sig}")
    if res["patterns"]:
        for p in res["patterns"]:
            print(f"   [!] Candlestick Pattern: {p['name']} ({p['type']}) - {p['desc']}")
    print()

    # AI Executive Thesis
    print("-" * 76)
    print(" [AI EXECUTIVE THESIS & FORECAST SUMMARY]")
    print("-" * 76)
    print(f"   {ai.get('executive_summary')}\n")
    print("   Bull Case:")
    for b in ai.get("bull_case", [])[:2]:
        print(f"    + {b}")
    print("   Bear Case / Key Risks:")
    for br in ai.get("bear_case", [])[:2]:
        print(f"    - {br}")
    print("=" * 76 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Local AI Trading Analyst")
    parser.add_argument("query", nargs="?", default="BTC-USD", help="Asset ticker, name, or platform URL (e.g. BTC-USD, AAPL, Gold, TradingView URL)")
    parser.add_argument("--period", default="1y", help="Historical range (e.g. 3mo, 6mo, 1y, 2y)")
    args = parser.parse_args()

    print(f"\nAnalyzing '{args.query}' locally with Machine Learning and sentiment...")
    res = run_full_analysis(args.query, range_period=args.period)
    format_cli_report(res)


if __name__ == "__main__":
    main()
