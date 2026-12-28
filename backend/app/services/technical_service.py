"""Engine 3: Comprehensive Technical Analysis Engine (pure pandas/numpy)."""
from __future__ import annotations

from datetime import date
import numpy as np
import pandas as pd


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def _sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=1).mean()


def _rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    prev_close = df["close"].shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev_close).abs(),
        (df["low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False, min_periods=1).mean()


def _adx(df: pd.DataFrame, period: int = 14) -> tuple[float, float, float]:
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    atr_s = _atr(df, period).replace(0, np.nan)
    plus_di = 100.0 * pd.Series(plus_dm, index=df.index).ewm(alpha=1.0 / period, adjust=False).mean() / atr_s
    minus_di = 100.0 * pd.Series(minus_dm, index=df.index).ewm(alpha=1.0 / period, adjust=False).mean() / atr_s
    dx = (100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)).fillna(20.0)
    adx_s = dx.ewm(alpha=1.0 / period, adjust=False).mean()
    return float(adx_s.iloc[-1]), float(plus_di.fillna(0).iloc[-1]), float(minus_di.fillna(0).iloc[-1])


def _supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> tuple[float, str]:
    atr_s = _atr(df, period)
    hl2 = (df["high"] + df["low"]) / 2.0
    upper = (hl2 + multiplier * atr_s).to_numpy()
    lower = (hl2 - multiplier * atr_s).to_numpy()
    close = df["close"].to_numpy()
    n = len(close)
    final_upper = upper.copy()
    final_lower = lower.copy()
    direction = np.ones(n, dtype=int)
    for i in range(1, n):
        if upper[i] < final_upper[i - 1] or close[i - 1] > final_upper[i - 1]:
            final_upper[i] = upper[i]
        else:
            final_upper[i] = final_upper[i - 1]
        if lower[i] > final_lower[i - 1] or close[i - 1] < final_lower[i - 1]:
            final_lower[i] = lower[i]
        else:
            final_lower[i] = final_lower[i - 1]
        if direction[i - 1] == 1 and close[i] < final_lower[i]:
            direction[i] = -1
        elif direction[i - 1] == -1 and close[i] > final_upper[i]:
            direction[i] = 1
        else:
            direction[i] = direction[i - 1]
    level = float(final_lower[-1] if direction[-1] == 1 else final_upper[-1])
    label = "BULLISH" if direction[-1] == 1 else "BEARISH"
    return round(level, 2), label


def compute_technical_snapshot(bars: list[dict], horizon_group: str = "MEDIUM") -> dict:
    """Compute complete technical indicator suite & horizon-adjusted score (0-100)."""
    if not bars or len(bars) < 25:
        return {
            "as_of_date": date.today(),
            "indicators": {},
            "signals": ["Insufficient price history"],
            "patterns": [],
            "support_levels": [],
            "resistance_levels": [],
            "trend_direction": "NEUTRAL",
            "setup_type": "CONSOLIDATION",
            "technical_score": 50.0,
        }

    df = pd.DataFrame(bars).sort_values("bar_date").reset_index(drop=True)
    close = df["close"].astype(float)
    vol = df["volume"].astype(float)
    price = float(close.iloc[-1])

    ema20 = float(_ema(close, 20).iloc[-1])
    ema50 = float(_ema(close, 50).iloc[-1])
    ema100 = float(_ema(close, 100).iloc[-1])
    ema200 = float(_ema(close, 200).iloc[-1])
    sma20 = float(_sma(close, 20).iloc[-1])
    sma50 = float(_sma(close, 50).iloc[-1])
    sma100 = float(_sma(close, 100).iloc[-1])
    sma200 = float(_sma(close, 200).iloc[-1])

    rsi_period = 10 if horizon_group == "SHORT" else 14
    rsi_s = _rsi(close, rsi_period)
    rsi_val = float(rsi_s.iloc[-1])

    # Stochastic RSI (14)
    rsi_min = rsi_s.rolling(14, min_periods=1).min()
    rsi_max = rsi_s.rolling(14, min_periods=1).max()
    stoch_rsi = ((rsi_s - rsi_min) / (rsi_max - rsi_min).replace(0, np.nan)).fillna(0.5) * 100.0
    stoch_rsi_val = float(stoch_rsi.iloc[-1])

    # MACD
    macd_line = _ema(close, 12) - _ema(close, 26)
    signal_line = _ema(macd_line, 9)
    macd_hist = macd_line - signal_line
    macd_val = float(macd_line.iloc[-1])
    macd_sig = float(signal_line.iloc[-1])
    macd_h = float(macd_hist.iloc[-1])

    # Bollinger Bands (20, 2)
    bb_mid = _sma(close, 20)
    bb_std = close.rolling(20, min_periods=1).std().fillna(0.0)
    bb_upper = float((bb_mid + 2 * bb_std).iloc[-1])
    bb_lower = float((bb_mid - 2 * bb_std).iloc[-1])
    bb_pos = (price - bb_lower) / max(bb_upper - bb_lower, 0.01)

    # Rolling 20-day VWAP proxy
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    vwap_20 = float((tp.tail(20) * vol.tail(20)).sum() / max(vol.tail(20).sum(), 1.0))

    # Supertrend, ADX, ATR
    st_mult = 2.5 if horizon_group == "SHORT" else 3.0
    st_level, st_dir = _supertrend(df, period=10, multiplier=st_mult)
    adx_val, plus_di, minus_di = _adx(df, 14)
    atr_val = float(_atr(df, 14).iloc[-1])
    atr_pct = (atr_val / max(price, 1.0)) * 100.0

    # Fibonacci retracement (last 90 bars)
    lookback = df.tail(90)
    hi_90 = float(lookback["high"].max())
    lo_90 = float(lookback["low"].min())
    diff_90 = max(hi_90 - lo_90, 0.01)
    fib_levels = {
        "fib_0": round(hi_90, 2),
        "fib_236": round(hi_90 - 0.236 * diff_90, 2),
        "fib_382": round(hi_90 - 0.382 * diff_90, 2),
        "fib_500": round(hi_90 - 0.500 * diff_90, 2),
        "fib_618": round(hi_90 - 0.618 * diff_90, 2),
        "fib_100": round(lo_90, 2),
    }

    # Relative strength vs Nifty (60-day ratio)
    rs_ratio = 1.0
    if "benchmark_close" in df.columns and len(df) >= 60:
        stock_ret = close.iloc[-1] / max(close.iloc[-60], 0.01)
        bench_ret = float(df["benchmark_close"].iloc[-1]) / max(float(df["benchmark_close"].iloc[-60]), 0.01)
        rs_ratio = stock_ret / max(bench_ret, 0.01)

    avg_vol_20 = float(vol.tail(20).mean())
    vol_ratio = float(vol.iloc[-1]) / max(avg_vol_20, 1.0)
    avg_deliv_10 = float(df["delivery_pct"].tail(10).mean()) if "delivery_pct" in df.columns else 50.0

    # Support & Resistance
    low_20 = float(df["low"].tail(20).min())
    high_20 = float(df["high"].tail(20).max())
    support_levels = sorted({round(min(low_20, ema50), 2), round(fib_levels["fib_618"], 2), round(ema200, 2)})
    resistance_levels = sorted({round(max(high_20, bb_upper), 2), round(hi_90, 2)})

    # Candlestick & price-action pattern detection (simple, deterministic)
    patterns: list[str] = []
    last = df.iloc[-1]
    prev = df.iloc[-2]
    body = abs(last["close"] - last["open"])
    rng = max(last["high"] - last["low"], 0.01)
    if (last["close"] > last["open"]) and (prev["close"] < prev["open"]) and (last["close"] >= prev["open"]) and (last["open"] <= prev["close"]):
        patterns.append("Bullish Engulfing")
    elif (last["close"] < last["open"]) and (prev["close"] > prev["open"]) and (last["open"] >= prev["close"]) and (last["close"] <= prev["open"]):
        patterns.append("Bearish Engulfing")
    elif body / rng < 0.18:
        patterns.append("Doji Indecision")
    elif (min(last["open"], last["close"]) - last["low"]) > 1.9 * body and (last["high"] - max(last["open"], last["close"])) < body * 0.8:
        patterns.append("Hammer / Demand Rejection")

    if price >= high_20 * 0.992 and vol_ratio >= 1.15:
        patterns.append("20-Day High Breakout Attempt")
    if ema50 > ema200 and float(_ema(close, 50).iloc[-5]) <= float(_ema(close, 200).iloc[-5]):
        patterns.append("Fresh Golden Cross (50/200 EMA)")
    elif ema50 > ema200 and price > ema20:
        patterns.append("Golden Trend Alignment (Price > 20 > 50 > 200)")
    if not patterns:
        patterns.append("Orderly Range Consolidation")

    # Scoring (0-100) tailored by horizon group
    trend_score = 50.0
    if price > ema20:
        trend_score += 10
    else:
        trend_score -= 8
    if price > ema50:
        trend_score += 14
    else:
        trend_score -= 10
    if price > ema200:
        trend_score += 16
    else:
        trend_score -= 14
    if ema20 > ema50:
        trend_score += 8
    if ema50 > ema200:
        trend_score += 10
    if st_dir == "BULLISH":
        trend_score += 8
    else:
        trend_score -= 8
    trend_score = float(np.clip(trend_score, 10, 98))

    mom_score = 50.0
    if 50 <= rsi_val <= 68:
        mom_score += 20
    elif 42 <= rsi_val < 50:
        mom_score += 4
    elif 68 < rsi_val <= 78:
        mom_score += 8
    elif rsi_val > 78:
        mom_score -= 8  # Overbought caution
    elif 30 <= rsi_val < 42:
        mom_score -= 12
    else:
        mom_score -= 4  # Oversold bounce candidate

    if macd_val > macd_sig:
        mom_score += 14
    else:
        mom_score -= 10
    if macd_h > float(macd_hist.iloc[-2]):
        mom_score += 6
    if adx_val >= 22 and plus_di > minus_di:
        mom_score += 12
    elif adx_val >= 22 and minus_di > plus_di:
        mom_score -= 10
    mom_score = float(np.clip(mom_score, 10, 98))

    vol_rs_score = 50.0
    if price > vwap_20:
        vol_rs_score += 10
    else:
        vol_rs_score -= 6
    if rs_ratio >= 1.05:
        vol_rs_score += 22
    elif rs_ratio >= 1.0:
        vol_rs_score += 10
    else:
        vol_rs_score -= 12
    if avg_deliv_10 >= 52:
        vol_rs_score += 12
    if vol_ratio >= 1.2 and price >= prev["close"]:
        vol_rs_score += 10
    vol_rs_score = float(np.clip(vol_rs_score, 10, 98))

    if horizon_group == "SHORT":
        total = 0.30 * trend_score + 0.45 * mom_score + 0.25 * vol_rs_score
    elif horizon_group == "LONG":
        total = 0.50 * trend_score + 0.20 * mom_score + 0.30 * vol_rs_score
    else:
        total = 0.40 * trend_score + 0.32 * mom_score + 0.28 * vol_rs_score

    total = round(float(np.clip(total, 15, 96)), 1)

    signals: list[str] = []
    if price > ema200 and ema50 > ema200:
        signals.append("Primary structural uptrend intact above 200 EMA")
    elif price < ema200:
        signals.append("Trading below 200 EMA — caution on structural weakness")
    if st_dir == "BULLISH":
        signals.append(f"Supertrend bullish (trail support ₹{st_level:,.1f})")
    else:
        signals.append(f"Supertrend bearish (resistance ₹{st_level:,.1f})")
    if macd_val > macd_sig:
        signals.append("MACD positive crossover supporting momentum")
    else:
        signals.append("MACD below signal line — momentum cooling")
    if rsi_val > 72:
        signals.append(f"RSI overbought ({rsi_val:.1f}) — watch for pullback entries")
    elif rsi_val < 35:
        signals.append(f"RSI oversold ({rsi_val:.1f}) — monitor reversal confirmation")
    else:
        signals.append(f"RSI balanced ({rsi_val:.1f}) with ADX {adx_val:.1f}")
    if rs_ratio >= 1.04:
        signals.append(f"Outperforming Nifty 50 (RS ratio {rs_ratio:.2f}x)")

    trend_dir = "BULLISH" if (price > ema50 and st_dir == "BULLISH") else ("BEARISH" if (price < ema50 and st_dir == "BEARISH") else "SIDEWAYS")
    if price >= high_20 * 0.985 and vol_ratio >= 1.1:
        setup = "BREAKOUT"
    elif trend_dir == "BULLISH" and abs(price - ema20) / max(ema20, 1) < 0.025:
        setup = "PULLBACK_TO_EMA20"
    elif trend_dir == "BULLISH":
        setup = "UPTREND_MOMENTUM"
    elif rsi_val < 38:
        setup = "OVERSOLD_REVERSAL_WATCH"
    elif trend_dir == "BEARISH":
        setup = "DOWNTREND_AVOID"
    else:
        setup = "CONSOLIDATION"

    return {
        "as_of_date": df["bar_date"].iloc[-1],
        "indicators": {
            "price": round(price, 2),
            "rsi": round(rsi_val, 1),
            "stoch_rsi": round(stoch_rsi_val, 1),
            "macd": round(macd_val, 2),
            "macd_signal": round(macd_sig, 2),
            "macd_hist": round(macd_h, 2),
            "ema_20": round(ema20, 2),
            "ema_50": round(ema50, 2),
            "ema_100": round(ema100, 2),
            "ema_200": round(ema200, 2),
            "sma_20": round(sma20, 2),
            "sma_50": round(sma50, 2),
            "sma_100": round(sma100, 2),
            "sma_200": round(sma200, 2),
            "bb_upper": round(bb_upper, 2),
            "bb_mid": round(float(bb_mid.iloc[-1]), 2),
            "bb_lower": round(bb_lower, 2),
            "bb_position": round(bb_pos, 2),
            "vwap_20": round(vwap_20, 2),
            "supertrend_level": st_level,
            "supertrend_dir": st_dir,
            "adx": round(adx_val, 1),
            "plus_di": round(plus_di, 1),
            "minus_di": round(minus_di, 1),
            "atr": round(atr_val, 2),
            "atr_pct": round(atr_pct, 2),
            "relative_strength_60d": round(rs_ratio, 3),
            "volume_ratio_20d": round(vol_ratio, 2),
            "avg_delivery_pct_10d": round(avg_deliv_10, 1),
            "fibonacci": fib_levels,
        },
        "signals": signals,
        "patterns": patterns,
        "support_levels": support_levels,
        "resistance_levels": resistance_levels,
        "trend_direction": trend_dir,
        "setup_type": setup,
        "technical_score": total,
    }
