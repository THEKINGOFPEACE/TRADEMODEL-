"""
Technical Indicators & Candlestick Pattern Engine
Calculates standard quantitative trading indicators and detects algorithmic chart patterns.
"""

import pandas as pd
import numpy as np


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes all standard technical indicators on an OHLCV DataFrame.
    Returns the dataframe with added indicator columns.
    """
    data = df.copy()
    if len(data) < 5:
        return data

    close = data["Close"]
    high = data["High"]
    low = data["Low"]
    volume = data["Volume"]

    # 1. Moving Averages
    data["EMA_9"] = close.ewm(span=9, adjust=False).mean()
    data["EMA_21"] = close.ewm(span=21, adjust=False).mean()
    data["SMA_50"] = close.rolling(window=50, min_periods=10).mean()
    data["SMA_200"] = close.rolling(window=200, min_periods=20).mean()

    # 2. Relative Strength Index (RSI - 14)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=13, adjust=False).mean()
    avg_loss = loss.ewm(com=13, adjust=False).mean()
    rs = avg_gain / (avg_loss + 1e-9)
    data["RSI_14"] = 100 - (100 / (1 + rs))

    # 3. MACD (12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    data["MACD"] = ema_12 - ema_26
    data["MACD_Signal"] = data["MACD"].ewm(span=9, adjust=False).mean()
    data["MACD_Hist"] = data["MACD"] - data["MACD_Signal"]

    # 4. Bollinger Bands (20 periods, 2 std)
    sma_20 = close.rolling(window=20, min_periods=5).mean()
    std_20 = close.rolling(window=20, min_periods=5).std().fillna(0)
    data["BB_Upper"] = sma_20 + (std_20 * 2)
    data["BB_Middle"] = sma_20
    data["BB_Lower"] = sma_20 - (std_20 * 2)
    data["BB_Width"] = (data["BB_Upper"] - data["BB_Lower"]) / (data["BB_Middle"] + 1e-9)
    data["BB_Pct"] = (close - data["BB_Lower"]) / (data["BB_Upper"] - data["BB_Lower"] + 1e-9)

    # 5. Average True Range (ATR - 14)
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    data["ATR_14"] = true_range.rolling(window=14, min_periods=5).mean()
    data["ATR_Pct"] = (data["ATR_14"] / (close + 1e-9)) * 100

    # 6. Stochastic Oscillator (14, 3, 3)
    low_14 = low.rolling(window=14, min_periods=5).min()
    high_14 = high.rolling(window=14, min_periods=5).max()
    stoch_k = 100 * ((close - low_14) / (high_14 - low_14 + 1e-9))
    data["Stoch_K"] = stoch_k.rolling(window=3, min_periods=1).mean()
    data["Stoch_D"] = data["Stoch_K"].rolling(window=3, min_periods=1).mean()

    # 7. Volume Indicators
    data["Vol_SMA_20"] = volume.rolling(window=20, min_periods=5).mean()
    data["Vol_Ratio"] = volume / (data["Vol_SMA_20"] + 1e-9)

    # On-Balance Volume (OBV)
    obv_direction = np.sign(delta).fillna(0)
    data["OBV"] = (obv_direction * volume).cumsum()

    # 8. Return metrics
    data["Return_1d"] = close.pct_change(1)
    data["Return_5d"] = close.pct_change(5)
    data["Return_20d"] = close.pct_change(20)

    return data


def detect_candlestick_patterns(df: pd.DataFrame) -> list[dict]:
    """
    Identifies classic candlestick price action patterns in the latest candles.
    """
    patterns = []
    if len(df) < 5:
        return patterns

    recent = df.tail(5).copy()
    c = recent["Close"].values
    o = recent["Open"].values
    h = recent["High"].values
    l = recent["Low"].values

    curr_idx = -1
    prev_idx = -2

    curr_body = abs(c[curr_idx] - o[curr_idx])
    curr_range = h[curr_idx] - l[curr_idx] + 1e-9
    curr_upper_wick = h[curr_idx] - max(c[curr_idx], o[curr_idx])
    curr_lower_wick = min(c[curr_idx], o[curr_idx]) - l[curr_idx]

    prev_body = abs(c[prev_idx] - o[prev_idx])

    # 1. Bullish Engulfing
    if (c[prev_idx] < o[prev_idx]) and (c[curr_idx] > o[curr_idx]) and (c[curr_idx] >= o[prev_idx]) and (o[curr_idx] <= c[prev_idx]):
        patterns.append({
            "name": "Bullish Engulfing",
            "type": "BULLISH",
            "reliability": "HIGH",
            "desc": "Buyers overwhelmed previous sellers, strong reversal signal.",
        })

    # 2. Bearish Engulfing
    if (c[prev_idx] > o[prev_idx]) and (c[curr_idx] < o[curr_idx]) and (c[curr_idx] <= o[prev_idx]) and (o[curr_idx] >= c[prev_idx]):
        patterns.append({
            "name": "Bearish Engulfing",
            "type": "BEARISH",
            "reliability": "HIGH",
            "desc": "Sellers aggressively engulfed previous green candle.",
        })

    # 3. Hammer (Bullish Pin Bar)
    if (curr_lower_wick >= 2 * curr_body) and (curr_upper_wick <= 0.2 * curr_range) and (curr_lower_wick > 0.5 * curr_range):
        patterns.append({
            "name": "Hammer / Bullish Pinbar",
            "type": "BULLISH",
            "reliability": "MEDIUM-HIGH",
            "desc": "Price rejected lower levels sharply, buyers defending support.",
        })

    # 4. Shooting Star (Bearish Rejection)
    if (curr_upper_wick >= 2 * curr_body) and (curr_lower_wick <= 0.2 * curr_range) and (curr_upper_wick > 0.5 * curr_range):
        patterns.append({
            "name": "Shooting Star / Bearish Wick",
            "type": "BEARISH",
            "reliability": "MEDIUM-HIGH",
            "desc": "Intraday high was heavily rejected, sellers taking control.",
        })

    # 5. Doji (Indecision)
    if curr_body <= (0.1 * curr_range):
        patterns.append({
            "name": "Doji (Indecision)",
            "type": "NEUTRAL",
            "reliability": "MEDIUM",
            "desc": "Equilibrium between buyers and sellers, impending volatility breakout.",
        })

    # 6. Morning Star (3 candle bullish reversal)
    if len(recent) >= 3:
        p2_c, p2_o = c[-3], o[-3]
        if (p2_c < p2_o) and (abs(c[-2] - o[-2]) < curr_range * 0.4) and (c[-1] > o[-1]) and (c[-1] > (p2_o + p2_c) / 2):
            patterns.append({
                "name": "Morning Star",
                "type": "BULLISH",
                "reliability": "HIGH",
                "desc": "Triple-candle bottom reversal formation confirmed.",
            })

    return patterns


def calculate_key_levels(df: pd.DataFrame) -> dict:
    """
    Computes Support, Resistance, Pivot Points, and Fibonacci Retracements.
    """
    if len(df) < 10:
        last = float(df["Close"].iloc[-1]) if not df.empty else 100.0
        return {
            "pivot": last, "r1": last * 1.02, "r2": last * 1.05, "s1": last * 0.98, "s2": last * 0.95,
            "fib_levels": {}, "support_levels": [last * 0.98], "resistance_levels": [last * 1.02]
        }

    # Recent High, Low, Close for Pivots
    recent_window = min(60, len(df))
    window_df = df.tail(recent_window)
    period_high = float(window_df["High"].max())
    period_low = float(window_df["Low"].min())
    last_close = float(df["Close"].iloc[-1])

    # Classic Floor Trader Pivot Points
    pivot = (period_high + period_low + last_close) / 3.0
    r1 = (2 * pivot) - period_low
    s1 = (2 * pivot) - period_high
    r2 = pivot + (period_high - period_low)
    s2 = pivot - (period_high - period_low)
    r3 = period_high + 2 * (pivot - period_low)
    s3 = period_low - 2 * (period_high - pivot)

    # Fibonacci Retracement Levels
    diff = period_high - period_low
    fib_levels = {
        "0.0% (High)": round(period_high, 2),
        "23.6%": round(period_high - (0.236 * diff), 2),
        "38.2%": round(period_high - (0.382 * diff), 2),
        "50.0% (Equilibrium)": round(period_high - (0.500 * diff), 2),
        "61.8% (Golden Pocket)": round(period_high - (0.618 * diff), 2),
        "78.6%": round(period_high - (0.786 * diff), 2),
        "100.0% (Low)": round(period_low, 2),
    }

    # Clustering Swing Highs and Lows for Support / Resistance
    swing_highs = []
    swing_lows = []
    for i in range(2, len(df) - 2):
        if df["High"].iloc[i] > df["High"].iloc[i-1] and df["High"].iloc[i] > df["High"].iloc[i-2] and \
           df["High"].iloc[i] > df["High"].iloc[i+1] and df["High"].iloc[i] > df["High"].iloc[i+2]:
            swing_highs.append(float(df["High"].iloc[i]))
        if df["Low"].iloc[i] < df["Low"].iloc[i-1] and df["Low"].iloc[i] < df["Low"].iloc[i-2] and \
           df["Low"].iloc[i] < df["Low"].iloc[i+1] and df["Low"].iloc[i] < df["Low"].iloc[i+2]:
            swing_lows.append(float(df["Low"].iloc[i]))

    # Pick top nearest resistance (> last_close) and support (< last_close)
    res_candidates = sorted([h for h in swing_highs if h > last_close])
    sup_candidates = sorted([l for l in swing_lows if l < last_close], reverse=True)

    nearest_res = res_candidates[:3] if res_candidates else [round(r1, 2), round(r2, 2)]
    nearest_sup = sup_candidates[:3] if sup_candidates else [round(s1, 2), round(s2, 2)]

    return {
        "pivot": round(pivot, 2),
        "r1": round(r1, 2),
        "r2": round(r2, 2),
        "r3": round(r3, 2),
        "s1": round(s1, 2),
        "s2": round(s2, 2),
        "s3": round(s3, 2),
        "fib_levels": fib_levels,
        "support_levels": nearest_sup,
        "resistance_levels": nearest_res,
        "period_high": round(period_high, 2),
        "period_low": round(period_low, 2),
    }


def evaluate_technical_score(df: pd.DataFrame) -> dict:
    """
    Generates a quantitative composite score (-100 to +100) and structured indicators summary.
    """
    if len(df) < 5:
        return {"score": 0, "rating": "NEUTRAL", "signals": []}

    latest = df.iloc[-1]
    signals = []
    bull_points = 0
    bear_points = 0
    total_weight = 0

    close = float(latest["Close"])

    # 1. EMA 9 vs EMA 21
    if "EMA_9" in latest and "EMA_21" in latest and pd.notna(latest["EMA_9"]):
        weight = 15
        total_weight += weight
        if latest["EMA_9"] > latest["EMA_21"]:
            bull_points += weight
            signals.append("EMA 9 > EMA 21 (Short-term Bullish Momentum)")
        else:
            bear_points += weight
            signals.append("EMA 9 < EMA 21 (Short-term Bearish Momentum)")

    # 2. SMA 50 vs SMA 200 (Macro Trend)
    if "SMA_50" in latest and "SMA_200" in latest and pd.notna(latest["SMA_50"]) and pd.notna(latest["SMA_200"]):
        weight = 20
        total_weight += weight
        if latest["SMA_50"] > latest["SMA_200"]:
            bull_points += weight
            signals.append("Golden Cross regime (SMA 50 > SMA 200)")
        else:
            bear_points += weight
            signals.append("Death Cross regime (SMA 50 < SMA 200)")

    # Price vs SMA 50
    if "SMA_50" in latest and pd.notna(latest["SMA_50"]):
        weight = 10
        total_weight += weight
        if close > latest["SMA_50"]:
            bull_points += weight
            signals.append("Price trading above 50-day moving average")
        else:
            bear_points += weight
            signals.append("Price trading below 50-day moving average")

    # 3. RSI 14
    if "RSI_14" in latest and pd.notna(latest["RSI_14"]):
        weight = 20
        total_weight += weight
        rsi = float(latest["RSI_14"])
        if rsi < 30:
            bull_points += weight * 0.8
            signals.append(f"RSI is Oversold ({rsi:.1f}) - Potential Rebound Zone")
        elif rsi > 70:
            bear_points += weight * 0.8
            signals.append(f"RSI is Overbought ({rsi:.1f}) - High Consolidation / Pullback Risk")
        elif 50 <= rsi <= 65:
            bull_points += weight * 0.6
            signals.append(f"RSI Bullish Momentum ({rsi:.1f})")
        elif 35 <= rsi < 50:
            bear_points += weight * 0.5
            signals.append(f"RSI Bearish Pressure ({rsi:.1f})")

    # 4. MACD Histogram
    if "MACD_Hist" in latest and pd.notna(latest["MACD_Hist"]):
        weight = 15
        total_weight += weight
        hist = float(latest["MACD_Hist"])
        if hist > 0:
            bull_points += weight
            signals.append("MACD Histogram Positive (Buyer acceleration)")
        else:
            bear_points += weight
            signals.append("MACD Histogram Negative (Seller dominance)")

    # 5. Bollinger Band Position
    if "BB_Pct" in latest and pd.notna(latest["BB_Pct"]):
        weight = 10
        total_weight += weight
        bb_pct = float(latest["BB_Pct"])
        if bb_pct < 0.1:
            bull_points += weight * 0.7
            signals.append("Price touching lower Bollinger Band (Mean-reversion support)")
        elif bb_pct > 0.9:
            bear_points += weight * 0.7
            signals.append("Price touching upper Bollinger Band (Overextended)")
        elif 0.5 <= bb_pct <= 0.8:
            bull_points += weight * 0.5
            signals.append("Healthy upper-band channel expansion")

    # 6. Volume Surge
    if "Vol_Ratio" in latest and pd.notna(latest["Vol_Ratio"]):
        vol_r = float(latest["Vol_Ratio"])
        if vol_r > 1.5:
            signals.append(f"High Volume Surge ({vol_r:.1f}x 20-day average volume)")

    # Compute Final Score (-100 to +100)
    raw_net = (bull_points - bear_points) / max(total_weight, 1)
    score = int(round(raw_net * 100))

    if score >= 45:
        rating = "STRONG BUY"
    elif score >= 15:
        rating = "BUY"
    elif score <= -45:
        rating = "STRONG SELL"
    elif score <= -15:
        rating = "SELL"
    else:
        rating = "NEUTRAL / HOLD"

    return {
        "score": score,
        "rating": rating,
        "signals": signals,
        "rsi": round(float(latest.get("RSI_14", 50)), 1),
        "macd": round(float(latest.get("MACD", 0)), 3),
        "macd_signal": round(float(latest.get("MACD_Signal", 0)), 3),
        "atr": round(float(latest.get("ATR_14", 0)), 2),
        "atr_pct": round(float(latest.get("ATR_Pct", 0)), 2),
        "vol_ratio": round(float(latest.get("Vol_Ratio", 1.0)), 2),
    }
