"""
Multi-Horizon AI Prediction & Monte Carlo Simulation Engine
Trains local ML ensemble models (RandomForest + GradientBoosting + Ridge) with recency weighting
and walk-forward validation on historical chart features, plus 1,000-path stochastic Monte Carlo
simulations to forecast Day 1 to Day 5 High-to-End values, upside potential, and trade setups.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


def prepare_ml_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extracts normalized multi-factor quantitative features from price action, momentum,
    volatility regime, volume dynamics, and calendar patterns.
    """
    feat = pd.DataFrame(index=df.index)
    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    open_p = df["Open"].astype(float)
    vol = df["Volume"].astype(float) if "Volume" in df else pd.Series(1.0, index=df.index)

    # 1. Multi-horizon Price Momentum & Acceleration
    feat["ret_1"] = close.pct_change(1)
    feat["ret_2"] = close.pct_change(2)
    feat["ret_3"] = close.pct_change(3)
    feat["ret_5"] = close.pct_change(5)
    feat["ret_10"] = close.pct_change(10)
    feat["ret_20"] = close.pct_change(20)
    feat["mom_accel"] = feat["ret_1"] - (feat["ret_5"] / 5.0)

    # 2. Moving Average Distances & Crossovers
    if "EMA_9" in df:
        feat["dist_ema9"] = (close - df["EMA_9"]) / (df["EMA_9"] + 1e-9)
    if "EMA_21" in df:
        feat["dist_ema21"] = (close - df["EMA_21"]) / (df["EMA_21"] + 1e-9)
    if "EMA_9" in df and "EMA_21" in df:
        feat["ema_spread"] = (df["EMA_9"] - df["EMA_21"]) / (df["EMA_21"] + 1e-9)
    if "SMA_50" in df:
        feat["dist_sma50"] = (close - df["SMA_50"]) / (df["SMA_50"] + 1e-9)
    if "SMA_200" in df:
        feat["dist_sma200"] = (close - df["SMA_200"]) / (df["SMA_200"] + 1e-9)

    # 3. Mean-Reversion Z-Score & Kaufman Efficiency Ratio (trend vs chop)
    ma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    feat["zscore_20"] = (close - ma20) / (std20 + 1e-9)

    net_chg_10 = (close - close.shift(10)).abs()
    sum_abs_chg_10 = close.diff().abs().rolling(10).sum()
    feat["efficiency_10"] = net_chg_10 / (sum_abs_chg_10 + 1e-9)

    # 4. Oscillators & Volatility Regime
    if "RSI_14" in df:
        feat["rsi_norm"] = (df["RSI_14"] - 50.0) / 50.0
    if "MACD_Hist" in df:
        feat["macd_hist_norm"] = df["MACD_Hist"] / (close + 1e-9)
    if "BB_Pct" in df:
        feat["bb_pos"] = df["BB_Pct"] - 0.5
    if "ATR_Pct" in df:
        feat["atr_pct"] = df["ATR_Pct"]
    if "ATR_14" in df:
        atr_ma20 = df["ATR_14"].rolling(20).mean()
        feat["atr_regime"] = df["ATR_14"] / (atr_ma20 + 1e-9)

    # 5. Volume & Buying Pressure
    if "Vol_Ratio" in df:
        feat["vol_ratio"] = df["Vol_Ratio"]
        feat["pv_momentum"] = feat["ret_1"] * np.clip(df["Vol_Ratio"], 0.2, 4.0)
    feat["vol_mom_3"] = vol.pct_change(3).clip(-2.0, 5.0)

    # 6. Candlestick Anatomy & Overnight Gap
    rng = (high - low) + 1e-9
    feat["body_range_ratio"] = (close - open_p).abs() / rng
    feat["close_loc"] = (close - low) / rng
    feat["high_close_ratio"] = (high - close) / rng
    feat["gap_pct"] = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)

    # 7. Calendar Day-of-Week Signal (captures Friday close / Monday gap dynamics)
    if isinstance(df.index, pd.DatetimeIndex):
        feat["dow_norm"] = df.index.dayofweek / 4.0

    feat = feat.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    return feat


def train_and_predict_horizons(
    df: pd.DataFrame,
    horizons=(1, 2, 3, 4, 5),
    anchor_price: float | None = None,
    sentiment_score: float = 0.0,
) -> dict:
    """
    Trains recency-weighted, walk-forward validated local ML ensemble models
    (RandomForest + GradientBoosting + Ridge) to project Day 1 through Day 5:
    - Expected End/Close Target
    - Expected Peak High ("How much can go higher")
    - Expected Low Floor
    - Directional Win Probability (%) & Out-of-Sample Validation Error (MAE %)
    """
    last_close = float(df["Close"].iloc[-1])
    current_price = float(anchor_price) if (anchor_price and anchor_price > 0) else last_close

    if len(df) < 30:
        return {
            "day_wise": [
                {
                    "day": i,
                    "target": round(current_price, 2),
                    "high": round(current_price * 1.01, 2),
                    "low": round(current_price * 0.99, 2),
                    "return_pct": 0.0,
                    "high_potential_pct": 1.0,
                    "low_risk_pct": -1.0,
                    "prob_up": 50.0,
                }
                for i in horizons
            ],
            "max_upside_pct": 1.0,
            "max_upside_price": round(current_price * 1.01, 2),
            "win_probability": 50.0,
            "model_confidence": "MODERATE",
            "val_mae_pct": 0.0,
            "val_dir_acc": 50.0,
        }

    features = prepare_ml_features(df)
    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)

    # Base daily volatility bound so linear Ridge predictions stay realistic
    atr_pct_latest = float(df["ATR_Pct"].iloc[-1]) / 100.0 if ("ATR_Pct" in df and pd.notna(df["ATR_Pct"].iloc[-1])) else 0.02
    atr_pct_latest = float(np.clip(atr_pct_latest, 0.005, 0.12))

    # Current state vector for live inference (latest candle)
    X_live = features.iloc[-1:].values

    # Gentle sentiment adjustment bounded to avoid dominating technicals
    sent_norm = float(np.clip(sentiment_score, -100.0, 100.0)) / 100.0

    predictions = []
    max_upper_target = current_price
    win_probs = []
    val_maes = []
    val_accs = []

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

        # Winsorize extreme outlier target spikes at 1st/99th percentile for cleaner fitting
        if len(y_c_train) >= 30:
            c_lo, c_hi = np.percentile(y_c_train, [1, 99])
            y_c_fit = np.clip(y_c_train, c_lo, c_hi)
            h_lo, h_hi = np.percentile(y_h_train, [1, 99])
            y_h_fit = np.clip(y_h_train, h_lo, h_hi)
            l_lo, l_hi = np.percentile(y_low_ret.loc[valid_idx].iloc[:-h].values, [1, 99])
            y_l_fit = np.clip(y_l_train, l_lo, l_hi)
        else:
            y_c_fit, y_h_fit, y_l_fit = y_c_train, y_h_train, y_l_train

        if len(X_train) < 25:
            recent_ret = float(close.pct_change(h).iloc[-1]) * 0.5
            pred_close = current_price * (1 + recent_ret)
            pred_high = current_price * (1 + max(recent_ret * 1.5, 0.01 * h))
            pred_low = current_price * (1 + min(recent_ret * 0.5, -0.01 * h))
            p_up = 52.0 if recent_ret > 0 else 48.0
        else:
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_live_scaled = scaler.transform(X_live)

            # Exponential recency sample weights (~3.3x weight on latest regime vs oldest)
            n_samples = len(X_train_scaled)
            sample_w = np.exp(np.linspace(-1.2, 0.0, n_samples))

            # Walk-forward validation on the most recent 18 samples (if enough history)
            w_rf, w_gb, w_rd = 0.40, 0.40, 0.20
            if n_samples >= 65:
                val_k = 18
                X_tr_v, X_va_v = X_train_scaled[:-val_k], X_train_scaled[-val_k:]
                y_tr_v, y_va_v = y_c_fit[:-val_k], y_c_train[-val_k:]
                sw_v = np.exp(np.linspace(-1.2, 0.0, len(X_tr_v)))

                m1 = RandomForestRegressor(n_estimators=90, max_depth=6, min_samples_leaf=3, random_state=42)
                m2 = GradientBoostingRegressor(n_estimators=75, max_depth=3, learning_rate=0.06, subsample=0.85, random_state=42)
                m3 = Ridge(alpha=15.0)

                m1.fit(X_tr_v, y_tr_v, sample_weight=sw_v)
                m2.fit(X_tr_v, y_tr_v, sample_weight=sw_v)
                m3.fit(X_tr_v, y_tr_v, sample_weight=sw_v)

                p1 = m1.predict(X_va_v)
                p2 = m2.predict(X_va_v)
                max_h_ret = atr_pct_latest * np.sqrt(h) * 3.0
                p3 = np.clip(m3.predict(X_va_v), -max_h_ret, max_h_ret)

                mae1 = float(np.mean(np.abs(y_va_v - p1))) + 1e-5
                mae2 = float(np.mean(np.abs(y_va_v - p2))) + 1e-5
                mae3 = float(np.mean(np.abs(y_va_v - p3))) + 1e-5

                inv1, inv2, inv3 = 1.0 / (mae1 ** 1.5), 1.0 / (mae2 ** 1.5), 1.0 / (mae3 ** 1.5)
                tot_inv = inv1 + inv2 + inv3
                w_rf, w_gb, w_rd = inv1 / tot_inv, inv2 / tot_inv, inv3 / tot_inv

                ens_val = w_rf * p1 + w_gb * p2 + w_rd * p3
                val_mae = float(np.mean(np.abs(y_va_v - ens_val))) * 100.0
                dir_acc = float(np.mean((ens_val > 0) == (y_va_v > 0))) * 100.0
                val_maes.append(val_mae)
                val_accs.append(dir_acc)

            # Final Refit on 100% of available data with recency weights
            rf_close = RandomForestRegressor(n_estimators=100, max_depth=6, min_samples_leaf=3, random_state=42)
            gb_close = GradientBoostingRegressor(n_estimators=80, max_depth=3, learning_rate=0.06, subsample=0.85, random_state=42)
            rd_close = Ridge(alpha=15.0)

            rf_close.fit(X_train_scaled, y_c_fit, sample_weight=sample_w)
            gb_close.fit(X_train_scaled, y_c_fit, sample_weight=sample_w)
            rd_close.fit(X_train_scaled, y_c_fit, sample_weight=sample_w)

            max_ret_cap = atr_pct_latest * np.sqrt(h) * 3.0
            p_rf = float(rf_close.predict(X_live_scaled)[0])
            p_gb = float(gb_close.predict(X_live_scaled)[0])
            p_rd = float(np.clip(rd_close.predict(X_live_scaled)[0], -max_ret_cap, max_ret_cap))

            pred_ret = (w_rf * p_rf) + (w_gb * p_gb) + (w_rd * p_rd)
            # Blend subtle sentiment tilt (max ~0.25% * sqrt(h))
            pred_ret += sent_norm * 0.0025 * np.sqrt(h)
            pred_ret = float(np.clip(pred_ret, -max_ret_cap, max_ret_cap))

            # Expected Peak High (GradientBoosting + RandomForest blend)
            gb_high = GradientBoostingRegressor(n_estimators=70, max_depth=3, learning_rate=0.06, random_state=42)
            rf_high = RandomForestRegressor(n_estimators=80, max_depth=5, min_samples_leaf=3, random_state=42)
            gb_high.fit(X_train_scaled, y_h_fit, sample_weight=sample_w)
            rf_high.fit(X_train_scaled, y_h_fit, sample_weight=sample_w)
            pred_high_ret = 0.55 * float(gb_high.predict(X_live_scaled)[0]) + 0.45 * float(rf_high.predict(X_live_scaled)[0])
            pred_high_ret = max(pred_high_ret, pred_ret, atr_pct_latest * 0.35 * np.sqrt(h))

            # Expected Low Floor
            rf_low = RandomForestRegressor(n_estimators=60, max_depth=5, min_samples_leaf=3, random_state=42)
            rf_low.fit(X_train_scaled, y_l_fit, sample_weight=sample_w)
            pred_low_ret = min(float(rf_low.predict(X_live_scaled)[0]), pred_ret, -atr_pct_latest * 0.30 * np.sqrt(h))

            # Directional Probability Classifier Ensemble
            if len(np.unique(y_d_train)) >= 2:
                clf_rf = RandomForestClassifier(n_estimators=80, max_depth=5, min_samples_leaf=3, random_state=42)
                clf_gb = GradientBoostingClassifier(n_estimators=60, max_depth=3, learning_rate=0.06, random_state=42)
                clf_rf.fit(X_train_scaled, y_d_train, sample_weight=sample_w)
                clf_gb.fit(X_train_scaled, y_d_train, sample_weight=sample_w)
                prob_rf = float(clf_rf.predict_proba(X_live_scaled)[0][1]) * 100.0
                prob_gb = float(clf_gb.predict_proba(X_live_scaled)[0][1]) * 100.0
                prob_up = 0.5 * prob_rf + 0.5 * prob_gb + (sent_norm * 3.5)
                prob_up = float(np.clip(prob_up, 5.0, 95.0))
            else:
                prob_up = 55.0 if pred_ret >= 0 else 45.0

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
    avg_mae = round(float(np.mean(val_maes)), 2) if val_maes else 1.5
    avg_dir_acc = round(float(np.mean(val_accs)), 1) if val_accs else 55.0

    return {
        "day_wise": predictions,
        "max_upside_price": round(max_upper_target, 2),
        "max_upside_pct": max_upside_pct,
        "win_probability": avg_win_prob,
        "model_confidence": "HIGH" if len(df) > 90 else "MODERATE",
        "val_mae_pct": avg_mae,
        "val_dir_acc": avg_dir_acc,
    }


def run_monte_carlo_simulation(df: pd.DataFrame, days_ahead: int = 15, num_simulations: int = 1000) -> dict:
    """
    Runs 1,000 stochastic Monte Carlo simulation trajectories blending recent 60-day drift/volatility
    with full-window parameters to establish statistical price cones (10th, 50th, 90th percentiles).
    """
    if len(df) < 15:
        return {"dates": [], "p10": [], "p50": [], "p90": [], "prob_profit": 50.0}

    close = df["Close"].astype(float)
    log_returns = np.log(close / close.shift(1)).dropna()
    recent_lr = log_returns.tail(60)
    mu = 0.6 * float(recent_lr.mean()) + 0.4 * float(log_returns.mean())
    sigma = 0.6 * float(recent_lr.std()) + 0.4 * float(log_returns.std())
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

    day5_prices = simulated_paths[min(5, days_ahead), :]
    prob_profit_day5 = float(np.mean(day5_prices > current_price) * 100.0)

    final_prices = simulated_paths[-1, :]
    prob_profit_final = float(np.mean(final_prices > current_price) * 100.0)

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
    bullish = ml_forecast.get("win_probability", 50.0) >= 50.0

    nearest_res = key_levels.get("resistance_levels", [current_price * 1.05])
    nearest_sup = key_levels.get("support_levels", [current_price * 0.95])

    r1 = nearest_res[0] if nearest_res else current_price * 1.04
    s1 = nearest_sup[0] if nearest_sup else current_price * 0.96

    atr_val = atr if atr > 0 else (current_price * 0.02)

    if bullish:
        direction = "LONG / BUY"
        entry_low = round(current_price * 0.995, 2)
        entry_high = round(current_price * 1.005, 2)

        tp1 = round(min(r1, current_price + (1.5 * atr_val)), 2)
        if tp1 <= current_price:
            tp1 = round(current_price + (1.5 * atr_val), 2)

        tp2_candidate = max(ml_forecast.get("max_upside_price", current_price * 1.06), mc_forecast.get("sim_max_high", current_price * 1.06))
        tp2 = round(max(tp2_candidate, tp1 * 1.02), 2)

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
