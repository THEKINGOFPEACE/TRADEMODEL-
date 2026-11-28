"""
Local AI Financial Reasoning & Executive Report Synthesizer
Synthesizes chart patterns, technical indicators, ML day-wise forecasts,
Monte Carlo simulation, and internet sentiment into a comprehensive trading intelligence memo.
Supports local LLMs (Ollama) if available, with robust built-in financial reasoning fallback.
"""

import json
try:
    import curl_cffi.requests as req_session
except ImportError:
    import requests as req_session


def query_local_ollama(prompt: str, model: str = "llama3") -> str | None:
    """
    Attempts to query a local Ollama instance (http://localhost:11434/api/generate) if running.
    Returns None if Ollama is not active.
    """
    try:
        url = "http://localhost:11434/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2, "top_p": 0.9}
        }
        res = req_session.post(url, json=payload, timeout=5)
        if res.status_code == 200:
            return res.json().get("response", "")
    except Exception:
        pass
    return None


def synthesize_trading_report(
    symbol: str,
    asset_name: str,
    meta: dict,
    technical_eval: dict,
    patterns: list[dict],
    key_levels: dict,
    ml_forecast: dict,
    mc_forecast: dict,
    sentiment_data: dict,
    trade_setup: dict
) -> dict:
    """
    Assembles all quantitative and qualitative signals into a structured AI Trading Analysis report.
    """
    curr_price = meta.get("regularMarketPrice", 0.0)
    currency = meta.get("currency", "USD")
    score = technical_eval.get("score", 0)
    rating = technical_eval.get("rating", "NEUTRAL")

    day1 = ml_forecast["day_wise"][0] if ml_forecast.get("day_wise") else {}
    day3 = ml_forecast["day_wise"][2] if len(ml_forecast.get("day_wise", [])) >= 3 else {}
    day5 = ml_forecast["day_wise"][-1] if ml_forecast.get("day_wise") else {}

    # Executive Summary Paragraph
    direction_word = "bullish upside" if score > 15 else ("bearish downside" if score < -15 else "neutral consolidation")
    win_prob = ml_forecast.get("win_probability", 50.0)
    max_upside = ml_forecast.get("max_upside_price", curr_price)
    max_gain = ml_forecast.get("max_upside_pct", 0.0)

    summary_text = (
        f"**{asset_name} ({symbol})** is currently trading at **{curr_price:,.2f} {currency}**. "
        f"The algorithmic technical model yields a score of **{score:+d}/100 ({rating})**, with a 5-day directional probability "
        f"of **{win_prob:.1f}%** for upward continuation. Based on the local machine learning ensemble and Monte Carlo stochastic modeling, "
        f"the maximum profitable high reachable over the next 5 days is estimated at **{max_upside:,.2f} {currency} (+{max_gain:.2f}%)**."
    )

    # Bull Case
    bull_factors = []
    if score > 0:
        bull_factors.append(f"Composite technical indicator momentum is in buyer territory (+{score} net score).")
    if technical_eval.get("rsi", 50) < 65:
        bull_factors.append(f"RSI (14) at {technical_eval.get('rsi')} displays healthy headroom before entering overbought exhaustion.")
    if sentiment_data.get("sentiment_score", 0) > 0:
        bull_factors.append(f"Online financial sentiment is positive ({sentiment_data.get('sentiment_score'):+d}/100) with {sentiment_data.get('bullish_pct')}% bullish headlines.")
    if patterns:
        bull_patterns = [p['name'] for p in patterns if p.get('type') == 'BULLISH']
        if bull_patterns:
            bull_factors.append(f"Candlestick reversal pattern detected: {', '.join(bull_patterns)}.")
    if not bull_factors:
        bull_factors.append(f"Strong support cluster established near {key_levels.get('support_levels', [curr_price*0.95])[0]:,.2f} {currency}.")

    # Bear Case / Key Risks
    bear_factors = []
    if technical_eval.get("rsi", 50) > 70:
        bear_factors.append("RSI is overbought (>70), increasing probability of mean-reverting pullback.")
    if score < 0:
        bear_factors.append("Moving average posture exhibits downward pressure (short-term momentum lagging).")
    if sentiment_data.get("bearish_pct", 0) > 35:
        bear_factors.append(f"Negative news headlines ({sentiment_data.get('bearish_pct')}%) indicate active macro/industry headwinds.")
    bear_factors.append(f"Primary overhead resistance ceiling sits at {key_levels.get('resistance_levels', [curr_price*1.05])[0]:,.2f} {currency}.")
    bear_factors.append(f"Stop-loss breach level at {trade_setup.get('stop_loss', curr_price*0.95):,.2f} {currency} would invalidate the setup.")

    # Day-wise Narrative
    daywise_narrative = [
        f"**Day 1 (Immediate)**: Projected Target **{day1.get('target', curr_price):,.2f}**, expected trading band **{day1.get('low', curr_price):,.2f} - {day1.get('high', curr_price):,.2f}** ({day1.get('prob_up', 50)}% green probability).",
        f"**Day 3 (Mid-Week)**: Projected Target **{day3.get('target', curr_price):,.2f}**, expected peak **{day3.get('high', curr_price):,.2f}** (+{day3.get('high_potential_pct', 0)}%).",
        f"**Day 5 (Swing Horizon)**: Projected Target **{day5.get('target', curr_price):,.2f}**, upper resistance barrier **{day5.get('high', curr_price):,.2f}** (+{day5.get('high_potential_pct', 0)}%).",
    ]

    # Check if local Ollama adds custom commentary
    ollama_commentary = None
    prompt_for_llm = f"""
    Act as a senior quantitative trader. Summarize this trade setup in 2 concise sentences:
    Asset: {symbol} at {curr_price} {currency}.
    Technical Score: {score}/100 ({rating}).
    Day 1 Target: {day1.get('target')}, Day 5 Target: {day5.get('target')}. Max upside: +{max_gain}%.
    Sentiment: {sentiment_data.get('overall_sentiment')}.
    """
    ollama_res = query_local_ollama(prompt_for_llm)
    if ollama_res:
        ollama_commentary = ollama_res.strip()

    return {
        "symbol": symbol,
        "asset_name": asset_name,
        "executive_summary": summary_text,
        "bull_case": bull_factors,
        "bear_case": bear_factors,
        "daywise_narrative": daywise_narrative,
        "ollama_commentary": ollama_commentary,
        "trade_recommendation": trade_setup.get("direction", "NEUTRAL"),
        "confidence_level": ml_forecast.get("model_confidence", "MODERATE"),
    }
