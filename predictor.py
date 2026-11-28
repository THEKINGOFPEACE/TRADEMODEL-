"""
Multi-Horizon AI Prediction & Monte Carlo Simulation Engine
Trains local ML models on historical chart features and runs 1,000 stochastic Monte Carlo simulations
to forecast Day 1 to Day 5 performance, maximum profit potential, probability of upside, and trade setups.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, RandomForestClassifier
from sklearn.preprocessing import StandardScaler


def prepare_ml_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Extracts normalized quantitative features from price action and indicators.
    """
    feat = pd.DataFrame(index=df.index)
    close = df["Close"]

    # 1. Price Momentum & Lag Returns
    feat["ret_1"] = close.pct_change(1)
    feat["ret_2"] = close.pct_change(2)
    feat["ret_3"] = close.pct_change(3)
    feat["ret_5"] = close.pct_change(5)
    feat["ret_10"] = close.pct_change(10)

    # 2. Moving Average Ratios
    if "EMA_9" in df:
        feat["dist_ema9"] = (close - df["EMA_9"]) / (df["EMA_9"] + 1e-9)
    if "EMA_21" in df:
        feat["dist_ema21"] = (close - df["EMA_21"]) / (df["EMA_21"] + 1e-9)
    if "SMA_50" in df:
        feat["dist_sma50"] = (close - df["SMA_50"]) / (df["SMA_50"] + 1e-9)

    # 3. Oscillators & Volatility
    if "RSI_14" in df:
        feat["rsi_norm"] = (df["RSI_14"] - 50.0) / 50.0
    if "MACD_Hist" in df:
        feat["macd_hist_norm"] = df["MACD_Hist"] / (close + 1e-9)
    if "BB_Pct" in df:
        feat["bb_pos"] = df["BB_Pct"] - 0.5
    if "ATR_Pct" in df:
        feat["atr_pct"] = df["ATR_Pct"]
    if "Vol_Ratio" in df:
        feat["vol_ratio"] = df["Vol_Ratio"]

    # Candlestick Anatomy
    body = (close - df["Open"]).abs()
    rng = (df["High"] - df["Low"]) + 1e-9
    feat["body_range_ratio"] = body / rng
    feat["high_close_ratio"] = (df["High"] - close) / rng
    feat["low_close_ratio"] = (close - df["Low"]) / rng

    feat = feat.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return feat


def train_and_predict_horizons(df: pd.DataFrame, horizons=(1, 2, 3, 4, 5)) -> dict:
    """
    Trains local Machine Learning ensemble models to project:
    - Expected Close for Day 1 through Day 5
    - Expected High ("How much can go higher")
    - Expected Low
    - Directional Probability (% Bullish vs Bearish)
    """
    if len(df) < 30:
        last = float(df["Close"].iloc[-1])
        return {
            "day_wise": [{"day": i, "target": last, "high": last * 1.01, "low": last * 0.99, "return_pct": 0.0, "prob_up": 50.0} for i in horizons],
            "max_upside_pct": 1.0,
            "max_upside_price": last * 1.01,
            "win_probability": 50.0,
            "model_confidence": "MODERATE",
        }

    features = prepare_ml_features(df)
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    current_price = float(close.iloc[-1])

    # Current state vector for live inference (latest candle)
    X_live = features.iloc[-1:].values

    predictions = []
    max_upper_target = current_price
    win_probs = []

    for h in horizons:
        # Target 1: Close return over horizon h
        y_close_ret = close.pct_change(h).shift(-h)
        # Target 2: Max High return over horizon h (how much it can go higher)
        y_high_ret = (high.rolling(window=h).max().shift(-h) - close) / close
        # Target 3: Max Low return over horizon h
        y_low_ret = (low.rolling(window=h).min().shift(-h) - close) / close
        # Target 4: Binary direction (1 if positive return, 0 if negative)
        y_direction = (y_close_ret > 0).astype(int)

        valid_idx = ~(y_close_ret.isna() | y_high_ret.isna() | y_low_ret.isna())
        X_train = features.loc[valid_idx].iloc[:-h].values
        y_c_train = y_close_ret.loc[valid_idx].iloc[:-h].values
        y_h_train = y_high_ret.loc[valid_idx].iloc[:-h].values
        y_l_train = y_low_ret.loc[valid_idx].iloc[:-h].values
        y_d_train = y_direction.loc[valid_idx].iloc[:-h].values

        if len(X_train) < 20:
            # Fallback heuristic using recent drift
            recent_ret = float(close.pct_change(h).iloc[-1]) * 0.5
            pred_close = current_price * (1 + recent_ret)
            pred_high = current_price * (1 + max(recent_ret * 1.5, 0.01 * h))
            pred_low = current_price * (1 + min(recent_ret * 0.5, -0.01 * h))
            p_up = 52.0 if recent_ret > 0 else 48.0
        else:
            # Scaler
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_live_scaled = scaler.transform(X_live)

            # Fit Regressors for expected return and potential high
            rf_close = RandomForestRegressor(n_estimators=60, max_depth=5, random_state=42)
            rf_close.fit(X_train_scaled, y_c_train)
            pred_ret = float(rf_close.predict(X_live_scaled)[0])

            rf_high = GradientBoostingRegressor(n_estimators=50, max_depth=4, random_state=42)
            rf_high.fit(X_train_scaled, y_h_train)
            pred_high_ret = max(float(rf_high.predict(X_live_scaled)[0]), pred_ret)

            rf_low = RandomForestRegressor(n_estimators=40, max_depth=4, random_state=42)
            rf_low.fit(X_train_scaled, y_l_train)
            pred_low_ret = min(float(rf_low.predict(X_live_scaled)[0]), pred_ret)

            # Fit Classifier for Direction Probability
            clf = RandomForestClassifier(n_estimators=50, max_depth=4, random_state=42)
            clf.fit(X_train_scaled, y_d_train)
            prob_up = float(clf.predict_proba(X_live_scaled)[0][1]) * 100.0

            pred_close = current_price * (1 + pred_ret)
            pred_high = current_price * (1 + pred_high_ret)
            pred_low = current_price * (1 + pred_low_ret)
            p_up = prob_up

        if pred_high > max_upper_target:
            max_upper_target = pred_high

        win_probs.append(p_up)
        ret_pct = ((pred_close - current_price) / current_price) * 100.0
        high_pct = ((pred_high - current_price) / current_price) * 100.0
        low_pct = ((pred_low - current_price) / current_price) * 100.0

        predictions.append({
            "day": h,
            "target": round(pred_close, 2),
            "high": round(pred_high, 2),
            "low": round(pred_low, 2),
            "return_pct": round(ret_pct, 2),
            "high_potential_pct": round(high_pct, 2),
            "low_risk_pct": round(low_pct, 2),
            "prob_up": round(p_up, 1),
        })

    max_upside_pct = round(((max_upper_target - current_price) / current_price) * 100.0, 2)
    avg_win_prob = round(float(np.mean(win_probs)), 1)

    return {
        "day_wise": predictions,
        "max_upside_price": round(max_upper_target, 2),
        "max_upside_pct": max_upside_pct,
        "win_probability": avg_win_prob,
        "model_confidence": "HIGH" if len(df) > 90 else "MODERATE",
    }


def run_monte_carlo_simulation(df: pd.DataFrame, days_ahead: int = 15, num_simulations: int = 1000) -> dict:
    """
    Runs 1,000 stochastic Monte Carlo simulation trajectories based on historical daily log returns
    and volatility to establish statistical price cones (10th, 50th, 90th percentiles).
    """
    if len(df) < 15:
        return {"dates": [], "p10": [], "p50": [], "p90": [], "prob_profit": 50.0}

    close = df["Close"]
    log_returns = np.log(close / close.shift(1)).dropna()
    mu = log_returns.mean()
    sigma = log_returns.std()
    current_price = float(close.iloc[-1])

    # Simulation matrix: [days_ahead, num_simulations]
    simulated_paths = np.zeros((days_ahead + 1, num_simulations))
    simulated_paths[0, :] = current_price

    np.random.seed(42)
    daily_shocks = np.random.normal(mu, sigma, size=(days_ahead, num_simulations))

    for t in range(1, days_ahead + 1):
        simulated_paths[t, :] = simulated_paths[t - 1, :] * np.exp(daily_shocks[t - 1, :])

    # Extract percentile cones
    p10 = np.percentile(simulated_paths, 10, axis=1)
    p25 = np.percentile(simulated_paths, 25, axis=1)
    p50 = np.percentile(simulated_paths, 50, axis=1)
    p75 = np.percentile(simulated_paths, 75, axis=1)
    p90 = np.percentile(simulated_paths, 90, axis=1)

    # Probability of ending above current price at day 5 and day 15
    day5_prices = simulated_paths[min(5, days_ahead), :]
    prob_profit_day5 = float(np.mean(day5_prices > current_price) * 100.0)

    final_prices = simulated_paths[-1, :]
    prob_profit_final = float(np.mean(final_prices > current_price) * 100.0)

    # 90th percentile highest target (Max Profitable Horizon)
    max_sim_high = float(np.max(p90))
    max_sim_pct = ((max_sim_high - current_price) / current_price) * 100.0

    return {
        "days": list(range(days_ahead + 1)),
        "current_price": round(current_price, 2),
        "p10": [round(float(x), 2) for x in p10],
        "p25": [round(float(x), 2) for x in p25],
        "p50": [round(float(x), 2) for x in p50],
        "p75": [round(float(x), 2) for x in p75],
        "p90": [round(float(x), 2) for x in p90],
        "prob_profit_5d": round(prob_profit_day5, 1),
        "prob_profit_final": round(prob_profit_final, 1),
        "sim_max_high": round(max_sim_high, 2),
        "sim_max_pct": round(max_sim_pct, 2),
    }


def generate_trade_setup(current_price: float, atr: float, key_levels: dict, ml_forecast: dict, mc_forecast: dict) -> dict:
    """
    Computes professional trade execution parameters:
    - Entry Zone
    - Take Profit 1 (Conservative Target)
    - Take Profit 2 (Aggressive Upside Target / "How much can go higher")
    - Stop-Loss (Dynamic ATR-based protection)
    - Risk/Reward Ratio
    """
    day5 = ml_forecast["day_wise"][-1] if ml_forecast.get("day_wise") else None
    bullish = ml_forecast.get("win_probability", 50.0) >= 50.0

    nearest_res = key_levels.get("resistance_levels", [current_price * 1.05])
    nearest_sup = key_levels.get("support_levels", [current_price * 0.95])

    r1 = nearest_res[0] if nearest_res else current_price * 1.04
    s1 = nearest_sup[0] if nearest_sup else current_price * 0.96

    # ATR multiplier
    atr_val = atr if atr > 0 else (current_price * 0.02)

    if bullish:
        direction = "LONG / BUY"
        entry_low = round(current_price * 0.995, 2)
        entry_high = round(current_price * 1.005, 2)
        
        # Take Profit 1: Conservative target (near R1 or Day 3 target)
        tp1 = round(min(r1, current_price + (1.5 * atr_val)), 2)
        if tp1 <= current_price:
            tp1 = round(current_price + (1.5 * atr_val), 2)

        # Take Profit 2: Aggressive target (Day 5 High or Monte Carlo 90th percentile)
        tp2_candidate = max(ml_forecast.get("max_upside_price", current_price * 1.06), mc_forecast.get("sim_max_high", current_price * 1.06))
        tp2 = round(max(tp2_candidate, tp1 * 1.02), 2)

        # Stop Loss: Below support S1 or 1.8x ATR below entry
        sl = round(max(s1 - (0.5 * atr_val), current_price - (1.8 * atr_val)), 2)
        if sl >= current_price:
            sl = round(current_price - (1.8 * atr_val), 2)

        potential_reward = tp1 - current_price
        potential_risk = current_price - sl
    else:
        direction = "SHORT / SELL"
        entry_low = round(current_price * 0.995, 2)
        entry_high = round(current_price * 1.005, 2)

        tp1 = round(max(s1, current_price - (1.5 * atr_val)), 2)
        if tp1 >= current_price:
            tp1 = round(current_price - (1.5 * atr_val), 2)

        tp2 = round(current_price - (2.5 * atr_val), 2)
        sl = round(min(r1 + (0.5 * atr_val), current_price + (1.8 * atr_val)), 2)
        if sl <= current_price:
            sl = round(current_price + (1.8 * atr_val), 2)

        potential_reward = current_price - tp1
        potential_risk = sl - current_price

    rr_ratio = round(float(potential_reward / max(potential_risk, 1e-4)), 2)
    
    if bullish:
        profit_pct = round(float(((tp2 - current_price) / current_price) * 100.0), 2)
        risk_pct = round(float(((current_price - sl) / current_price) * 100.0), 2)
        tp1_pct = round(float(((tp1 - current_price) / current_price) * 100.0), 2)
        gain_label = f"+{profit_pct}%"
    else:
        # For short positions, profit is positive when price drops
        profit_pct = round(float(((current_price - tp2) / current_price) * 100.0), 2)
        risk_pct = round(float(((sl - current_price) / current_price) * 100.0), 2)
        tp1_pct = round(float(((current_price - tp1) / current_price) * 100.0), 2)
        gain_label = f"+{profit_pct}% (Short)"

    return {
        "direction": direction,
        "entry_range": f"{entry_low} - {entry_high}",
        "entry_price": round(float(current_price), 2),
        "take_profit_1": float(tp1),
        "take_profit_1_pct": tp1_pct,
        "take_profit_2": float(tp2),
        "take_profit_2_pct": profit_pct,
        "stop_loss": float(sl),
        "stop_loss_pct": risk_pct,
        "risk_reward_ratio": f"1 : {rr_ratio}",
        "max_profitable_target": float(tp2),
        "max_gain_potential": gain_label,
    }
