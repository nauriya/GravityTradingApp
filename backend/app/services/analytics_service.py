"""Engine 6: Analytics & Performance Engine (separates AI recommendations from MY STOCKS)."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models import NewsItem, Recommendation, Sector, Stock
from app.services.manual_stocks_service import get_manual_portfolio_summary


def _compute_metrics(recs: list[Recommendation], closed_only: bool = False) -> dict:
    pool = [
        r for r in recs
        if (r.status in {"TARGET_1_HIT", "TARGET_2_HIT", "SL_HIT", "EXPIRED", "INVALIDATED", "CLOSED"} or r.return_pct != 0.0)
    ] if closed_only else recs
    if not pool:
        return {
            "count": 0,
            "win_rate_pct": 0.0,
            "avg_return_pct": 0.0,
            "avg_win_pct": 0.0,
            "avg_loss_pct": 0.0,
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "avg_rr_planned": 0.0,
            "avg_holding_days": 0.0,
        }
    returns = [r.return_pct for r in pool]
    wins = [x for x in returns if x > 0]
    losses = [x for x in returns if x < 0]
    decided = len(wins) + len(losses)
    win_rate = round((len(wins) / decided) * 100.0, 1) if decided > 0 else 0.0
    avg_ret = round(sum(returns) / len(returns), 2)
    avg_win = round(sum(wins) / len(wins), 2) if wins else 0.0
    avg_loss = round(sum(losses) / len(losses), 2) if losses else 0.0
    gross_win = sum(wins)
    gross_loss = abs(sum(losses))
    pf = round(gross_win / gross_loss, 2) if gross_loss > 0 else (9.99 if gross_win > 0 else 0.0)
    max_dd = round(min(r.trough_return_pct for r in pool), 2)
    avg_rr = round(sum(r.risk_reward_ratio for r in pool) / len(pool), 2)

    now = datetime.now(timezone.utc)
    hold_days = []
    for r in pool:
        created = r.created_at.replace(tzinfo=timezone.utc) if r.created_at.tzinfo is None else r.created_at
        end = r.closed_at.replace(tzinfo=timezone.utc) if (r.closed_at and r.closed_at.tzinfo is None) else (r.closed_at or now)
        hold_days.append(max(1, (end - created).days))
    avg_hold = round(sum(hold_days) / len(hold_days), 1)

    return {
        "count": len(pool),
        "win_rate_pct": win_rate,
        "avg_return_pct": avg_ret,
        "avg_win_pct": avg_win,
        "avg_loss_pct": avg_loss,
        "profit_factor": pf,
        "max_drawdown_pct": max_dd,
        "avg_rr_planned": avg_rr,
        "avg_holding_days": avg_hold,
    }


def get_full_analytics(db: Session) -> dict:
    recs = db.query(Recommendation).all()
    live_recs = [r for r in recs if not r.is_paper]
    paper_recs = [r for r in recs if r.is_paper]

    completed_statuses = {"TARGET_1_HIT", "TARGET_2_HIT", "SL_HIT", "EXPIRED", "INVALIDATED", "CLOSED"}
    by_class: dict[str, int] = defaultdict(int)
    by_status: dict[str, int] = defaultdict(int)
    by_horizon: dict[str, list[Recommendation]] = defaultdict(list)
    by_sector: dict[str, list[Recommendation]] = defaultdict(list)

    for r in live_recs:
        by_class[r.classification] += 1
        by_status[r.status] += 1
        by_horizon[r.horizon].append(r)
        by_sector[r.sector_name].append(r)

    overall = _compute_metrics(live_recs, closed_only=True)
    paper_metrics = _compute_metrics(paper_recs, closed_only=False)
    horizon_breakdown = [
        {"horizon": h, "active_count": sum(1 for x in lst if x.status == "ACTIVE"), **_compute_metrics(lst, closed_only=True)}
        for h, lst in sorted(by_horizon.items())
    ]
    sector_breakdown = [
        {"sector_name": sec, "active_count": sum(1 for x in lst if x.status == "ACTIVE"), **_compute_metrics(lst, closed_only=True)}
        for sec, lst in sorted(by_sector.items(), key=lambda x: _compute_metrics(x[1], closed_only=True)["avg_return_pct"], reverse=True)
    ]

    # Calibration diagnostics (Self-Evaluation Engine 6)
    best_sector = sector_breakdown[0]["sector_name"] if sector_breakdown else "N/A"
    best_horizon = max(horizon_breakdown, key=lambda x: x["win_rate_pct"])["horizon"] if horizon_breakdown else "N/A"
    calibration_notes = [
        f"Best historical recommendation sector: {best_sector}.",
        f"Highest hit-rate horizon: {best_horizon}.",
        "Strategy updates require out-of-sample validation & paper trading before adjusting production weights — no auto-tuning on short-term noise.",
    ]

    # Strictly separate user-entered portfolio analytics
    manual = get_manual_portfolio_summary(db)

    # Upcoming actions
    approaching_buy = []
    approaching_target = []
    approaching_sl = []
    for r in live_recs:
        if r.status != "ACTIVE":
            continue
        dist_entry = abs(r.current_price - r.entry_high) / max(r.current_price, 1) * 100
        dist_t1 = (r.target_1 - r.current_price) / max(r.current_price, 1) * 100
        dist_sl = (r.current_price - r.stop_loss) / max(r.current_price, 1) * 100
        if dist_entry <= 2.5 and r.classification in ("STRONG BUY", "BUY", "WATCHLIST"):
            approaching_buy.append({"symbol": r.symbol, "horizon": r.horizon, "current": r.current_price, "entry_range": f"₹{r.entry_low:,.1f}–₹{r.entry_high:,.1f}", "classification": r.classification})
        if 0 <= dist_t1 <= 4.0:
            approaching_target.append({"symbol": r.symbol, "horizon": r.horizon, "current": r.current_price, "target_1": r.target_1, "gap_pct": round(dist_t1, 1)})
        if 0 <= dist_sl <= 4.0:
            approaching_sl.append({"symbol": r.symbol, "horizon": r.horizon, "current": r.current_price, "stop_loss": r.stop_loss, "gap_pct": round(dist_sl, 1)})

    sectors = db.query(Sector).all()
    gaining = [{"name": s.name, "score": s.composite_score, "perf_1m": s.perf_1m_pct, "phase": s.rotation_phase} for s in sorted(sectors, key=lambda x: x.perf_1m_pct, reverse=True)[:5]]
    losing = [{"name": s.name, "score": s.composite_score, "perf_1m": s.perf_1m_pct, "phase": s.rotation_phase} for s in sorted(sectors, key=lambda x: x.perf_1m_pct)[:5]]

    upcoming_events = [
        {"title": n.title, "category": n.category, "impact": n.impact_level, "date": n.published_at.isoformat(), "symbols": n.affected_symbols}
        for n in db.query(NewsItem).order_by(NewsItem.published_at.desc()).limit(6).all()
    ]

    return {
        "ai_recommendation_analytics": {
            "total": len(live_recs),
            "active": sum(1 for r in live_recs if r.status == "ACTIVE"),
            "completed": sum(1 for r in live_recs if r.status in completed_statuses),
            "target_achievements": by_status.get("TARGET_1_HIT", 0) + by_status.get("TARGET_2_HIT", 0),
            "stop_loss_hits": by_status.get("SL_HIT", 0),
            "expired": by_status.get("EXPIRED", 0),
            "invalidated": by_status.get("INVALIDATED", 0),
            "by_classification": dict(by_class),
            "by_status": dict(by_status),
            "metrics": overall,
            "paper_metrics": paper_metrics,
            "horizon_breakdown": horizon_breakdown,
            "sector_breakdown": sector_breakdown,
        },
        "user_manual_portfolio_analytics": {
            "note": "Strictly segregated from AI independent recommendation metrics.",
            "active_stock_count": manual["active_stock_count"],
            "total_invested_inr": manual["total_invested_inr"],
            "total_current_value_inr": manual["total_current_value_inr"],
            "total_unrealised_pnl_inr": manual["total_unrealised_pnl_inr"],
            "total_unrealised_pnl_pct": manual["total_unrealised_pnl_pct"],
            "total_realised_pnl_inr": manual["total_realised_pnl_inr"],
            "sector_exposure": manual["sector_exposure"],
        },
        "self_evaluation": {
            "calibration_notes": calibration_notes,
            "bias_guards": [
                "Append-only immutable recommendation history prevents retroactive editing.",
                "Backtests enforce next-bar execution to prevent look-ahead bias.",
                "Paper recommendations explicitly flagged separate from tracked recommendations.",
            ],
        },
        "upcoming_actions": {
            "approaching_buy_zone": approaching_buy[:6],
            "approaching_target": approaching_target[:6],
            "approaching_stop_loss": approaching_sl[:6],
            "sectors_gaining": gaining,
            "sectors_losing": losing,
            "recent_corporate_events": upcoming_events,
        },
    }
