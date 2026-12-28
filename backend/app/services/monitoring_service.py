"""Engine 5: Continuous Monitoring Cycle, Deduplicated Alerts & Daily Briefings."""
from __future__ import annotations

from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.models import (
    AlertItem,
    DailyBriefing,
    GeopoliticalEvent,
    MacroIndicator,
    NewsItem,
    Recommendation,
    RecommendationEvent,
    Sector,
    Stock,
)
from app.services.manual_stocks_service import evaluate_manual_holding, get_manual_portfolio_summary


def _create_alert_if_new(
    db: Session,
    dedup_key: str,
    category: str,
    severity: str,
    title: str,
    message: str,
    symbol: str = "",
    sector_name: str = "",
) -> bool:
    existing = db.query(AlertItem).filter(AlertItem.dedup_key == dedup_key).first()
    if existing:
        return False
    db.add(AlertItem(
        dedup_key=dedup_key,
        category=category,
        severity=severity,
        title=title,
        message=message,
        symbol=symbol,
        sector_name=sector_name,
    ))
    return True


def run_monitoring_cycle(db: Session) -> dict:
    """Execute one market-hours monitoring sweep across recommendations, manual stocks, and sectors."""
    checked = 0
    events_added = 0
    alerts_added = 0
    today_str = date.today().isoformat()

    recs = db.query(Recommendation).filter(Recommendation.status == "ACTIVE").all()
    for r in recs:
        checked += 1
        stock = db.query(Stock).filter(Stock.id == r.stock_id).first()
        if not stock:
            continue
        r.current_price = stock.current_price
        ret = round(((stock.current_price - r.price_at_recommendation) / max(r.price_at_recommendation, 1.0)) * 100.0, 2)
        r.return_pct = ret
        r.peak_return_pct = max(r.peak_return_pct, ret)
        r.trough_return_pct = min(r.trough_return_pct, ret)

        if stock.current_price >= r.target_2:
            prev_s = r.status
            r.status = "TARGET_2_HIT"
            r.closed_at = datetime.now(timezone.utc)
            db.add(RecommendationEvent(
                recommendation_id=r.id, event_type="TARGET_HIT",
                previous_classification=r.classification, new_classification=r.classification,
                previous_status=prev_s, new_status=r.status, market_price=stock.current_price,
                reasoning=f"Target 2 (₹{r.target_2:,.1f}) achieved with {ret:+.2f}% return.",
            ))
            events_added += 1
            if _create_alert_if_new(db, f"t2-{r.id}-{today_str}", "TARGET", "HIGH", f"{r.symbol} hit Target 2", f"{r.horizon} recommendation reached ₹{r.target_2:,.1f} ({ret:+.2f}%).", symbol=r.symbol, sector_name=r.sector_name):
                alerts_added += 1
        elif stock.current_price >= r.target_1 and r.status == "ACTIVE":
            prev_s = r.status
            r.status = "TARGET_1_HIT"
            db.add(RecommendationEvent(
                recommendation_id=r.id, event_type="TARGET_HIT",
                previous_classification=r.classification, new_classification=r.classification,
                previous_status=prev_s, new_status=r.status, market_price=stock.current_price,
                reasoning=f"Target 1 (₹{r.target_1:,.1f}) achieved ({ret:+.2f}%). Trailing SL active at ₹{r.trailing_stop_loss:,.1f}.",
            ))
            events_added += 1
        elif stock.current_price <= r.stop_loss:
            prev_s = r.status
            r.status = "SL_HIT"
            r.closed_at = datetime.now(timezone.utc)
            db.add(RecommendationEvent(
                recommendation_id=r.id, event_type="SL_HIT",
                previous_classification=r.classification, new_classification=r.classification,
                previous_status=prev_s, new_status=r.status, market_price=stock.current_price,
                reasoning=f"Stop-loss ₹{r.stop_loss:,.1f} breached ({ret:+.2f}%). Thesis invalidated.",
            ))
            events_added += 1
            if _create_alert_if_new(db, f"sl-{r.id}-{today_str}", "STOP_LOSS", "HIGH", f"{r.symbol} stop-loss triggered", f"{r.horizon} thesis breached ₹{r.stop_loss:,.1f}. Review immediately.", symbol=r.symbol, sector_name=r.sector_name):
                alerts_added += 1
        elif r.entry_low <= stock.current_price <= r.entry_high and r.classification in ("STRONG BUY", "BUY"):
            if _create_alert_if_new(db, f"entry-{r.id}-{today_str}", "ENTRY", "MEDIUM", f"{r.symbol} in {r.horizon} buying zone", f"CMP ₹{stock.current_price:,.1f} sits inside entry range ₹{r.entry_low:,.1f}–₹{r.entry_high:,.1f}.", symbol=r.symbol, sector_name=r.sector_name):
                alerts_added += 1

    # Re-evaluate all manually entered MY STOCKS
    manual = get_manual_portfolio_summary(db)
    for h in manual["holdings"]:
        if h["remaining_quantity"] > 0:
            ev = evaluate_manual_holding(db, h["symbol"])
            if ev and ev.ai_action in ("SELL", "REASSESS", "PARTIAL PROFIT BOOKING"):
                if _create_alert_if_new(db, f"my-{h['symbol']}-{ev.ai_action}-{today_str}", "MY_STOCKS", "HIGH", f"MY STOCKS: {h['symbol']} → {ev.ai_action}", ev.rationale, symbol=h["symbol"], sector_name=h["sector_name"]):
                    alerts_added += 1

    db.commit()
    return {
        "checked_recommendations": checked,
        "events_recorded": events_added,
        "new_alerts": alerts_added,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


def generate_daily_briefing(db: Session, briefing_type: str = "MORNING") -> DailyBriefing:
    b_type = briefing_type.upper() if briefing_type.upper() in ("MORNING", "INTRADAY", "EVENING") else "MORNING"
    sectors = db.query(Sector).order_by(Sector.composite_score.desc()).all()
    macros = db.query(MacroIndicator).all()
    geo = db.query(GeopoliticalEvent).order_by(GeopoliticalEvent.event_date.desc()).limit(3).all()
    recs = db.query(Recommendation).filter(Recommendation.status == "ACTIVE", Recommendation.is_paper.is_(False)).order_by(Recommendation.confidence_score.desc()).all()
    manual = get_manual_portfolio_summary(db)
    news = db.query(NewsItem).order_by(NewsItem.published_at.desc()).limit(5).all()

    top_sectors = [{"name": s.name, "score": s.composite_score, "rating": s.sector_rating, "phase": s.rotation_phase, "perf_1m": s.perf_1m_pct} for s in sectors[:5]]
    caution_sectors = [{"name": s.name, "score": s.composite_score, "rating": s.sector_rating, "perf_1m": s.perf_1m_pct} for s in sectors[-3:]]
    buy_zone = [
        {"symbol": r.symbol, "horizon": r.horizon, "classification": r.classification, "cmp": r.current_price, "entry": f"₹{r.entry_low:,.1f}–₹{r.entry_high:,.1f}", "rr": r.risk_reward_ratio}
        for r in recs if r.classification in ("STRONG BUY", "BUY")
    ][:5]
    attention_holdings = [
        {"symbol": h["symbol"], "pnl_pct": h["unrealised_pnl_pct"], "action": h["ai_evaluation"]["ai_action"] if h["ai_evaluation"] else "REVIEW"}
        for h in manual["holdings"] if h["remaining_quantity"] > 0
    ]

    rbi = next((m for m in macros if m.code == "RBI_REPO"), None)
    brent = next((m for m in macros if m.code == "BRENT"), None)
    fii = next((m for m in macros if m.code == "FII_FLOW"), None)
    dii = next((m for m in macros if m.code == "DII_FLOW"), None)

    headline_map = {
        "MORNING": f"Pre-Market Brief: Constructive India Macro ({top_sectors[0]['name']} Leads Sector Matrix)",
        "INTRADAY": f"Intraday Pulse: {len(buy_zone)} High-Conviction Ideas Near Entry Zones",
        "EVENING": f"Post-Close Review: Institutional Breadth & Next-Session Watchlist",
    }

    sections = {
        "global_macro_summary": f"RBI Repo {rbi.value if rbi else '-'}% | Brent ${brent.value if brent else '-'}/bbl | FII MTD ₹{fii.value if fii else 0:,.0f} Cr | DII MTD ₹{dii.value if dii else 0:,.0f} Cr.",
        "geopolitical_highlights": [{"title": g.title, "status": g.epistemic_status, "bias": g.net_india_bias} for g in geo],
        "top_sectors": top_sectors,
        "caution_sectors": caution_sectors,
        "actionable_watchlist": buy_zone,
        "my_stocks_attention": attention_holdings,
        "upcoming_events": [{"title": n.title, "category": n.category, "sentiment": n.sentiment} for n in news],
    }

    briefing = DailyBriefing(
        briefing_type=b_type,
        briefing_date=date.today(),
        headline=headline_map[b_type],
        sections=sections,
        data_status="DEMO_BASELINE",
    )
    db.add(briefing)
    db.commit()
    db.refresh(briefing)
    return briefing
