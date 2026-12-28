"""Engine 6: Realistic Backtesting & Paper Strategy Evaluation Engine.

Includes Indian equity delivery transaction costs (brokerage, STT, GST, stamp duty,
exchange charges) and slippage, with next-bar execution to eliminate look-ahead bias.
Strictly paper/hypothetical — never places orders.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.models import BacktestRun, PriceBar, Sector, Stock


def _india_roundtrip_cost_pct(slippage_bps: float = 10.0) -> float:
    """Realistic Indian equity delivery cost estimate (STT 0.1% each side, exchange/SEBI/stamp/GST + slippage)."""
    stt = 0.0020          # 0.1% buy + 0.1% sell delivery
    brokerage = 0.0005    # discount / low-cost research assumption
    stamp_gst_exch = 0.0004
    slippage = (slippage_bps * 2.0) / 10000.0
    return stt + brokerage + stamp_gst_exch + slippage


def run_backtest(
    db: Session,
    name: str,
    strategy: str = "EMA_CROSSOVER",
    horizon: str = "30D",
    sector_filter: str = "ALL",
    initial_capital: float = 1_000_000.0,
    stop_loss_pct: float = 6.0,
    target_pct: float = 14.0,
    slippage_bps: float = 10.0,
) -> BacktestRun:
    query = db.query(Stock)
    if sector_filter and sector_filter != "ALL":
        sec = db.query(Sector).filter(Sector.name == sector_filter).first()
        if sec:
            query = query.filter(Stock.sector_id == sec.id)
    stocks = query.limit(12).all()

    cost_rate = _india_roundtrip_cost_pct(slippage_bps)
    trades: list[dict] = []
    capital = initial_capital
    total_costs = 0.0

    for stock in stocks:
        bars = (
            db.query(PriceBar)
            .filter(PriceBar.stock_id == stock.id)
            .order_by(PriceBar.bar_date.asc())
            .all()
        )
        if len(bars) < 80:
            continue
        df = pd.DataFrame([{
            "date": b.bar_date, "open": b.open, "high": b.high, "low": b.low, "close": b.close, "vol": b.volume
        } for b in bars])
        close = df["close"]
        df["ema20"] = close.ewm(span=20, adjust=False).mean()
        df["ema50"] = close.ewm(span=50, adjust=False).mean()
        delta = close.diff()
        gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
        loss = (-delta).clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
        df["rsi"] = (100 - 100 / (1 + gain / loss.replace(0, np.nan))).fillna(50)
        df["high20"] = df["high"].rolling(20).max().shift(1)

        in_pos = False
        entry_price = 0.0
        entry_date = None
        entry_idx = 0
        max_hold = 15 if horizon in ("5D", "15D") else (35 if horizon in ("30D", "45D") else 60)

        # Signal on bar i-1, execute on bar i open (NO look-ahead bias)
        for i in range(52, len(df)):
            prev = df.iloc[i - 1]
            cur = df.iloc[i]
            if not in_pos:
                trigger = False
                if strategy == "EMA_CROSSOVER":
                    trigger = prev["ema20"] > prev["ema50"] and df.iloc[i - 2]["ema20"] <= df.iloc[i - 2]["ema50"]
                elif strategy == "RSI_MEAN_REVERSION":
                    trigger = prev["rsi"] < 36 and prev["close"] > df.iloc[i - 2]["close"]
                elif strategy == "BREAKOUT_MOMENTUM":
                    trigger = pd.notna(prev["high20"]) and prev["close"] > prev["high20"]
                else:  # SUPERTREND_TREND / trend-pullback proxy
                    trigger = prev["close"] > prev["ema20"] > prev["ema50"] and 45 <= prev["rsi"] <= 64

                if trigger:
                    in_pos = True
                    entry_price = float(cur["open"])
                    entry_date = cur["date"]
                    entry_idx = i
            else:
                stop_p = entry_price * (1 - stop_loss_pct / 100.0)
                targ_p = entry_price * (1 + target_pct / 100.0)
                exit_p = None
                exit_reason = ""
                if float(cur["low"]) <= stop_p:
                    exit_p = stop_p
                    exit_reason = "STOP_LOSS"
                elif float(cur["high"]) >= targ_p:
                    exit_p = targ_p
                    exit_reason = "TARGET"
                elif (i - entry_idx) >= max_hold or i == len(df) - 1:
                    exit_p = float(cur["close"])
                    exit_reason = "HORIZON_EXIT"

                if exit_p is not None:
                    gross_ret = (exit_p - entry_price) / entry_price
                    net_ret = gross_ret - cost_rate
                    alloc = capital * 0.15
                    pnl = alloc * net_ret
                    cost_inr = alloc * cost_rate
                    total_costs += cost_inr
                    trades.append({
                        "symbol": stock.symbol,
                        "entry_date": str(entry_date),
                        "exit_date": str(cur["date"]),
                        "entry_price": round(entry_price, 2),
                        "exit_price": round(exit_p, 2),
                        "hold_days": int((cur["date"] - entry_date).days),
                        "gross_return_pct": round(gross_ret * 100.0, 2),
                        "net_return_pct": round(net_ret * 100.0, 2),
                        "cost_inr": round(cost_inr, 2),
                        "pnl_inr": round(pnl, 2),
                        "reason": exit_reason,
                    })
                    in_pos = False

    trades.sort(key=lambda t: t["exit_date"])
    equity = initial_capital
    peak = equity
    max_dd = 0.0
    curve = [{"point": 0, "date": "START", "equity": round(equity, 2)}]
    for idx, t in enumerate(trades, start=1):
        equity += t["pnl_inr"]
        peak = max(peak, equity)
        dd = ((equity - peak) / peak) * 100.0
        max_dd = min(max_dd, dd)
        curve.append({"point": idx, "date": t["exit_date"], "equity": round(equity, 2)})

    net_rets = [t["net_return_pct"] for t in trades]
    wins = [r for r in net_rets if r > 0]
    losses = [r for r in net_rets if r < 0]
    win_rate = round((len(wins) / len(net_rets)) * 100.0, 1) if net_rets else 0.0
    pf = round(sum(wins) / abs(sum(losses)), 2) if losses and sum(losses) != 0 else (9.99 if wins else 0.0)
    avg_hold = round(sum(t["hold_days"] for t in trades) / len(trades), 1) if trades else 0.0
    total_ret = round(((equity - initial_capital) / initial_capital) * 100.0, 2)
    std = float(np.std(net_rets)) if len(net_rets) > 1 else 0.0
    sharpe = round((float(np.mean(net_rets)) / std) * math.sqrt(min(len(net_rets), 12)), 2) if std > 0 else 0.0

    run = BacktestRun(
        name=name or f"{strategy} ({sector_filter} / {horizon})",
        strategy=strategy,
        horizon=horizon,
        sector_filter=sector_filter,
        initial_capital=initial_capital,
        final_capital=round(equity, 2),
        total_return_pct=total_ret,
        win_rate_pct=win_rate,
        profit_factor=pf,
        max_drawdown_pct=round(max_dd, 2),
        avg_holding_days=avg_hold,
        sharpe_estimate=sharpe,
        total_trades=len(trades),
        total_costs_inr=round(total_costs, 2),
        params={"stop_loss_pct": stop_loss_pct, "target_pct": target_pct, "slippage_bps": slippage_bps, "roundtrip_cost_pct": round(cost_rate * 100, 3)},
        equity_curve=curve[:80],
        trades_sample=trades[-20:],
        is_paper=True,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run
