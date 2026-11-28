"""
Unified Trading Analysis Engine
Orchestrates data fetching, technical indicator calculation, multi-horizon ML predictions,
Monte Carlo simulation, internet sentiment scraping, and Plotly interactive chart generation.
"""

import json
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from data_loader import resolve_symbol, fetch_ohlcv
from indicators import compute_indicators, detect_candlestick_patterns, calculate_key_levels, evaluate_technical_score
from predictor import train_and_predict_horizons, run_monte_carlo_simulation, generate_trade_setup
from sentiment import fetch_internet_sentiment
from ai_agent import synthesize_trading_report


def build_candlestick_chart(df: pd.DataFrame, symbol: str, key_levels: dict, trade_setup: dict) -> str:
    """
    Constructs an interactive 2-pane candlestick chart with moving averages,
    Bollinger Bands, volume bars, and trade target annotations.
    Returns Plotly figure JSON.
    """
    if df.empty:
        return "{}"

    # Take recent 90-120 candles for clean interactive view
    display_df = df.tail(120).copy()

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.75, 0.25],
    )

    # 1. Candlestick trace
    fig.add_trace(
        go.Candlestick(
            x=display_df.index,
            open=display_df["Open"],
            high=display_df["High"],
            low=display_df["Low"],
            close=display_df["Close"],
            name="OHLC",
            increasing_line_color="#10b981",  # Emerald green
            decreasing_line_color="#ef4444",  # Crimson red
        ),
        row=1, col=1
    )

    # 2. Moving Average Overlays
    if "EMA_9" in display_df:
        fig.add_trace(
            go.Scatter(x=display_df.index, y=display_df["EMA_9"], name="EMA 9", line=dict(color="#38bdf8", width=1.5)),
            row=1, col=1
        )
    if "EMA_21" in display_df:
        fig.add_trace(
            go.Scatter(x=display_df.index, y=display_df["EMA_21"], name="EMA 21", line=dict(color="#a855f7", width=1.5)),
            row=1, col=1
        )
    if "SMA_50" in display_df:
        fig.add_trace(
            go.Scatter(x=display_df.index, y=display_df["SMA_50"], name="SMA 50", line=dict(color="#f59e0b", width=1.8, dash="dot")),
            row=1, col=1
        )

    # 3. Bollinger Bands (Upper, Lower shading)
    if "BB_Upper" in display_df and "BB_Lower" in display_df:
        fig.add_trace(
            go.Scatter(
                x=display_df.index, y=display_df["BB_Upper"],
                name="BB Upper",
                line=dict(color="rgba(148, 163, 184, 0.3)", width=1),
                showlegend=False
            ),
            row=1, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=display_df.index, y=display_df["BB_Lower"],
                name="BB Lower",
                line=dict(color="rgba(148, 163, 184, 0.3)", width=1),
                fill="tonexty",
                fillcolor="rgba(148, 163, 184, 0.05)",
                showlegend=False
            ),
            row=1, col=1
        )

    # 4. Support and Resistance Lines
    curr_price = float(display_df["Close"].iloc[-1])
    for s in key_levels.get("support_levels", [])[:2]:
        fig.add_hline(
            y=s, line_dash="dash", line_color="rgba(16, 185, 129, 0.6)", line_width=1,
            annotation_text=f"Sup: {s:,.2f}", annotation_position="top left",
            annotation_font=dict(color="#10b981", size=9),
            row=1, col=1
        )
    for r in key_levels.get("resistance_levels", [])[:2]:
        fig.add_hline(
            y=r, line_dash="dash", line_color="rgba(239, 68, 68, 0.6)", line_width=1,
            annotation_text=f"Res: {r:,.2f}", annotation_position="bottom left",
            annotation_font=dict(color="#ef4444", size=9),
            row=1, col=1
        )

    # 5. Volume Bar Subplot
    colors = ["#10b981" if c >= o else "#ef4444" for c, o in zip(display_df["Close"], display_df["Open"])]
    fig.add_trace(
        go.Bar(
            x=display_df.index,
            y=display_df["Volume"],
            name="Volume",
            marker_color=colors,
            opacity=0.6,
        ),
        row=2, col=1
    )

    # Layout styling (Dark mode fintech theme)
    fig.update_layout(
        template="plotly_dark",
        plot_bgcolor="#0b0f19",
        paper_bgcolor="#0b0f19",
        margin=dict(l=10, r=10, t=30, b=10),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=11)),
        height=520,
    )
    fig.update_xaxes(showgrid=True, gridcolor="#1e293b", row=1, col=1)
    fig.update_yaxes(showgrid=True, gridcolor="#1e293b", row=1, col=1)
    fig.update_xaxes(showgrid=True, gridcolor="#1e293b", row=2, col=1)
    fig.update_yaxes(showgrid=True, gridcolor="#1e293b", row=2, col=1)

    return fig.to_json()


def build_monte_carlo_chart(mc_data: dict, symbol: str) -> str:
    """
    Constructs a fan chart showing the 15-day forward stochastic cone (P10, P25, P50, P75, P90).
    """
    days = mc_data.get("days", [])
    if not days:
        return "{}"

    fig = go.Figure()

    # 90th percentile (Upper Bullish Bound)
    fig.add_trace(
        go.Scatter(
            x=days, y=mc_data["p90"],
            name="90th Pct (Max Bullish)",
            line=dict(color="#10b981", width=1.5, dash="dash"),
        )
    )
    # 75th percentile
    fig.add_trace(
        go.Scatter(
            x=days, y=mc_data["p75"],
            name="75th Pct",
            line=dict(color="#34d399", width=1),
            fill="tonexty",
            fillcolor="rgba(16, 185, 129, 0.15)",
        )
    )
    # 50th percentile (Median Projection)
    fig.add_trace(
        go.Scatter(
            x=days, y=mc_data["p50"],
            name="50th Pct (Expected Path)",
            line=dict(color="#38bdf8", width=2.5),
        )
    )
    # 25th percentile
    fig.add_trace(
        go.Scatter(
            x=days, y=mc_data["p25"],
            name="25th Pct",
            line=dict(color="#f87171", width=1),
            fill="tonexty",
            fillcolor="rgba(239, 68, 68, 0.15)",
        )
    )
    # 10th percentile (Lower Drawdown Floor)
    fig.add_trace(
        go.Scatter(
            x=days, y=mc_data["p10"],
            name="10th Pct (Bearish Floor)",
            line=dict(color="#ef4444", width=1.5, dash="dash"),
            fill="tonexty",
            fillcolor="rgba(239, 68, 68, 0.1)",
        )
    )

    fig.update_layout(
        title=f"15-Day Forward Stochastic Monte Carlo (1,000 Paths)",
        title_font=dict(size=13, color="#94a3b8"),
        template="plotly_dark",
        plot_bgcolor="#0b0f19",
        paper_bgcolor="#0b0f19",
        margin=dict(l=10, r=10, t=50, b=10),
        xaxis=dict(title="Days Ahead", showgrid=True, gridcolor="#1e293b"),
        yaxis=dict(title="Price", showgrid=True, gridcolor="#1e293b"),
        legend=dict(orientation="h", yanchor="top", y=-0.2, xanchor="center", x=0.5, font=dict(size=9)),
        height=320,
    )
    return fig.to_json()


def run_full_analysis(query_or_url: str, range_period: str = "1y") -> dict:
    """
    Runs the complete end-to-end trading analysis pipeline for any product/ticker/URL.
    """
    # 1. Resolve Symbol & Metadata
    resolved = resolve_symbol(query_or_url)
    symbol = resolved["symbol"]
    detected_name = resolved["name"]

    # 2. Fetch OHLCV Historical Data
    df, meta = fetch_ohlcv(symbol, range_period=range_period)
    if df.empty:
        return {
            "success": False,
            "error": f"Could not retrieve trading data for symbol '{symbol}' (from query '{query_or_url}'). Please check the ticker symbol or URL."
        }

    # 3. Calculate Technical Indicators & Candlestick Patterns
    df = compute_indicators(df)
    patterns = detect_candlestick_patterns(df)
    key_levels = calculate_key_levels(df)
    technical_eval = evaluate_technical_score(df)

    # 4. Multi-Horizon ML Predictions & Monte Carlo Simulation
    ml_forecast = train_and_predict_horizons(df)
    mc_forecast = run_monte_carlo_simulation(df, days_ahead=15, num_simulations=1000)

    # 5. Dynamic Trade Setup
    current_price = meta.get("regularMarketPrice", float(df["Close"].iloc[-1]))
    atr_val = float(df["ATR_14"].iloc[-1]) if "ATR_14" in df and pd.notna(df["ATR_14"].iloc[-1]) else current_price * 0.02
    trade_setup = generate_trade_setup(current_price, atr_val, key_levels, ml_forecast, mc_forecast)

    # 6. Internet News & Market Sentiment
    sentiment_data = fetch_internet_sentiment(symbol, detected_name)

    # 7. AI Executive Report Synthesizer
    ai_report = synthesize_trading_report(
        symbol=symbol,
        asset_name=detected_name,
        meta=meta,
        technical_eval=technical_eval,
        patterns=patterns,
        key_levels=key_levels,
        ml_forecast=ml_forecast,
        mc_forecast=mc_forecast,
        sentiment_data=sentiment_data,
        trade_setup=trade_setup,
    )

    # 8. Interactive Plotly Charts
    chart_json = build_candlestick_chart(df, symbol, key_levels, trade_setup)
    mc_chart_json = build_monte_carlo_chart(mc_forecast, symbol)

    # Compile Final Consolidated Package
    return {
        "success": True,
        "symbol": symbol,
        "asset_name": detected_name,
        "input_query": query_or_url,
        "meta": meta,
        "current_price": round(current_price, 2),
        "currency": meta.get("currency", "USD"),
        "technical_score": technical_eval["score"],
        "technical_rating": technical_eval["rating"],
        "technical_signals": technical_eval["signals"],
        "indicators": {
            "rsi": technical_eval["rsi"],
            "macd": technical_eval["macd"],
            "macd_signal": technical_eval["macd_signal"],
            "atr": technical_eval["atr"],
            "atr_pct": technical_eval["atr_pct"],
            "vol_ratio": technical_eval["vol_ratio"],
        },
        "patterns": patterns,
        "key_levels": key_levels,
        "ml_forecast": ml_forecast,
        "mc_forecast": mc_forecast,
        "trade_setup": trade_setup,
        "sentiment": sentiment_data,
        "ai_report": ai_report,
        "chart_json": chart_json,
        "mc_chart_json": mc_chart_json,
    }


if __name__ == "__main__":
    res = run_full_analysis("AAPL")
    print(f"Status: {res['success']} | Symbol: {res.get('symbol')} | Price: {res.get('current_price')}")
    print(f"Rating: {res.get('technical_rating')} ({res.get('technical_score')}/100)")
    print(f"Trade Direction: {res.get('trade_setup', {}).get('direction')}")
    print(f"Max Profit Potential: {res.get('trade_setup', {}).get('max_gain_potential')}")
