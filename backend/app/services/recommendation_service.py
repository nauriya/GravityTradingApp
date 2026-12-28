"""Engine 4: AI Stock Recommendation Engine (9 horizons, 24 required fields, immutable event ledger)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models import (
    FundamentalRecord,
    NewsItem,
    Recommendation,
    RecommendationEvent,
    Sector,
    Stock,
    TechnicalSnapshot,
)
from app.services.risk_service import classify_risk


HORIZON_CONFIG = {
    "5D": {"group": "SHORT", "days": 5, "dur": "3–5 trading days", "w_sec": 0.12, "w_fund": 0.10, "w_tech": 0.62, "w_sent": 0.16, "t1_atr": 1.8, "t2_atr": 3.0, "sl_atr": 1.2},
    "15D": {"group": "SHORT", "days": 15, "dur": "10–15 trading days", "w_sec": 0.15, "w_fund": 0.15, "w_tech": 0.54, "w_sent": 0.16, "t1_atr": 2.8, "t2_atr": 4.4, "sl_atr": 1.6},
    "30D": {"group": "SHORT", "days": 30, "dur": "3–5 weeks", "w_sec": 0.18, "w_fund": 0.22, "w_tech": 0.44, "w_sent": 0.16, "t1_atr": 4.0, "t2_atr": 6.2, "sl_atr": 2.1},
    "45D": {"group": "MEDIUM", "days": 45, "dur": "5–7 weeks", "w_sec": 0.20, "w_fund": 0.28, "w_tech": 0.37, "w_sent": 0.15, "t1_atr": 5.0, "t2_atr": 7.6, "sl_atr": 2.5},
    "60D": {"group": "MEDIUM", "days": 60, "dur": "2 months", "w_sec": 0.22, "w_fund": 0.32, "w_tech": 0.32, "w_sent": 0.14, "t1_atr": 6.0, "t2_atr": 9.2, "sl_atr": 2.8},
    "90D": {"group": "MEDIUM", "days": 90, "dur": "1 quarter (3 months)", "w_sec": 0.24, "w_fund": 0.36, "w_tech": 0.27, "w_sent": 0.13, "t1_atr": 7.5, "t2_atr": 11.5, "sl_atr": 3.3},
    "180D": {"group": "MEDIUM", "days": 180, "dur": "6 months", "w_sec": 0.25, "w_fund": 0.40, "w_tech": 0.22, "w_sent": 0.13, "t1_atr": 10.5, "t2_atr": 16.0, "sl_atr": 4.2},
    "1Y": {"group": "LONG", "days": 365, "dur": "12 months", "w_sec": 0.27, "w_fund": 0.46, "w_tech": 0.15, "w_sent": 0.12, "t1_atr": 14.0, "t2_atr": 22.0, "sl_atr": 5.5},
    "LONG_TERM": {"group": "LONG", "days": 1095, "dur": "1–5+ years (Core Compounding)", "w_sec": 0.30, "w_fund": 0.50, "w_tech": 0.10, "w_sent": 0.10, "t1_atr": 22.0, "t2_atr": 36.0, "sl_atr": 7.5},
}


def compute_sentiment_for_stock(db: Session, symbol: str, sector_name: str) -> tuple[float, str, list[str]]:
    items = db.query(NewsItem).order_by(NewsItem.published_at.desc()).all()
    relevant = [
        n for n in items
        if symbol in (n.affected_symbols or []) or sector_name in (n.affected_sectors or [])
    ]
    if not relevant:
        return 55.0, "Neutral — no material recent announcements", []

    weighted = 0.0
    total_w = 0.0
    notes: list[str] = []
    for n in relevant[:6]:
        w = 1.0 if n.is_confirmed else 0.45  # Downweight unconfirmed speculation
        if n.impact_level == "HIGH":
            w *= 1.4
        weighted += n.sentiment_score * w
        total_w += w
        tag = "Confirmed" if n.is_confirmed else "Speculative"
        notes.append(f"[{tag}] {n.title} ({n.source})")
    avg = weighted / max(total_w, 1.0)
    score = round(max(10.0, min(95.0, 55.0 + avg * 38.0)), 1)
    if score >= 68:
        label = "Constructive / Positive"
    elif score >= 45:
        label = "Balanced / Neutral"
    else:
        label = "Cautious / Negative"
    return score, label, notes


def _classify_rating(blended: float, val_label: str, tech_trend: str, horizon_group: str) -> str:
    adj = blended
    if val_label == "EXPENSIVE" and horizon_group == "LONG":
        adj -= 6.5
    if tech_trend == "BEARISH" and horizon_group == "SHORT":
        adj -= 7.0

    if adj >= 78.5:
        return "STRONG BUY"
    if adj >= 70.5:
        return "BUY"
    if adj >= 62.5:
        return "WATCHLIST"
    if adj >= 55.0:
        return "HOLD"
    if adj >= 47.0:
        return "PARTIAL PROFIT BOOKING"
    if adj >= 38.0:
        return "SELL"
    return "AVOID"


def _calibrate_confidence(blended: float, sec_s: float, fund_s: float, tech_s: float, is_paper: bool = False) -> float:
    """Calibrate confidence conservatively using pillar agreement. Never implies profit guarantee."""
    spread = max(sec_s, fund_s, tech_s) - min(sec_s, fund_s, tech_s)
    agreement_penalty = max(0.0, (spread - 18.0) * 0.25)
    raw = min(86.0, max(32.0, blended * 0.92 - agreement_penalty))
    if is_paper:
        raw -= 3.0
    return round(raw, 1)


def generate_recommendation_for_stock(
    db: Session,
    stock: Stock,
    horizon: str = "90D",
    is_paper: bool = False,
    record_db: bool = True,
) -> Recommendation | dict:
    h_key = horizon.upper() if horizon.upper() in HORIZON_CONFIG else "90D"
    cfg = HORIZON_CONFIG[h_key]
    sector: Sector = db.query(Sector).filter(Sector.id == stock.sector_id).first()
    fund: FundamentalRecord | None = (
        db.query(FundamentalRecord)
        .filter(FundamentalRecord.stock_id == stock.id, FundamentalRecord.is_latest.is_(True))
        .first()
    )
    tech: TechnicalSnapshot | None = (
        db.query(TechnicalSnapshot)
        .filter(TechnicalSnapshot.stock_id == stock.id, TechnicalSnapshot.horizon_group == cfg["group"])
        .first()
    )

    sec_s = sector.composite_score if sector else 55.0
    fund_s = fund.fundamental_score if fund else stock.fundamental_score
    tech_s = tech.technical_score if tech else stock.technical_score
    sent_s, sent_label, sent_notes = compute_sentiment_for_stock(db, stock.symbol, sector.name if sector else "")

    blended = (
        cfg["w_sec"] * sec_s
        + cfg["w_fund"] * fund_s
        + cfg["w_tech"] * tech_s
        + cfg["w_sent"] * sent_s
    )
    val_label = fund.valuation_label if fund else "FAIR"
    tech_trend = tech.trend_direction if tech else "SIDEWAYS"
    classification = _classify_rating(blended, val_label, tech_trend, cfg["group"])

    price = stock.current_price
    ind = tech.indicators if tech else {}
    atr = float(ind.get("atr", price * 0.02))
    atr_pct = float(ind.get("atr_pct", 2.0))
    d_e = float(fund.debt_to_equity) if fund else 0.3

    # Cap percentage moves for realistic NSE equity horizons
    entry_low = round(price * (0.975 if cfg["group"] == "LONG" else 0.985), 2)
    entry_high = round(price * 1.008, 2)
    sl_dist = min(price * (0.045 if h_key in ("5D", "15D") else 0.08 if cfg["group"] == "SHORT" else 0.14 if cfg["group"] == "MEDIUM" else 0.20), atr * cfg["sl_atr"])
    t1_dist = min(price * (0.08 if h_key == "5D" else 0.14 if h_key in ("15D", "30D") else 0.26 if cfg["group"] == "MEDIUM" else 0.48), atr * cfg["t1_atr"])
    t2_dist = min(price * (0.14 if h_key == "5D" else 0.22 if h_key in ("15D", "30D") else 0.40 if cfg["group"] == "MEDIUM" else 0.78), atr * cfg["t2_atr"])

    stop_loss = round(max(1.0, price - sl_dist), 2)
    trailing_sl = round(max(stop_loss, price - sl_dist * 0.78), 2)
    target_1 = round(price + t1_dist, 2)
    target_2 = round(price + t2_dist, 2)
    upside = round(((target_1 - price) / max(price, 1.0)) * 100.0, 2)
    downside = round(((price - stop_loss) / max(price, 1.0)) * 100.0, 2)
    rr = round(upside / max(downside, 0.25), 2)
    confidence = _calibrate_confidence(blended, sec_s, fund_s, tech_s, is_paper=is_paper)
    risk_cls = classify_risk(atr_pct, stock.beta, d_e, val_label)

    rationale = (
        f"[{h_key} Horizon | {cfg['group']} Methodology] {stock.name} ({stock.symbol}) scores {blended:.1f}/100 blended: "
        f"Sector {sec_s:.1f} ({sector.sector_rating if sector else 'NEUTRAL'}), Fundamentals {fund_s:.1f} ({val_label}), "
        f"Technicals {tech_s:.1f} ({tech.setup_type if tech else 'RANGE'}), Sentiment {sent_s:.1f} ({sent_label}). "
        f"Methodology weights: Tech {int(cfg['w_tech']*100)}% / Fund {int(cfg['w_fund']*100)}% / Sector {int(cfg['w_sec']*100)}% / News {int(cfg['w_sent']*100)}%. "
        f"Confidence ({confidence:.1f}/100) reflects cross-pillar agreement, NOT a profit guarantee."
    )

    events_to_monitor = [
        "Next quarterly earnings & margin commentary",
        f"{sector.name if sector else 'Sector'} FII/DII institutional flow trend",
        f"Price reaction around ₹{entry_low:,.1f} support and ₹{target_1:,.1f} resistance",
        "RBI policy, USD/INR, and geopolitical developments",
    ]
    invalidation = [
        f"Decisive daily close below stop-loss ₹{stop_loss:,.1f}",
        f"Sector rating downgraded to UNDERWEIGHT/AVOID",
        "Material governance flag, promoter pledging spike, or earnings miss >15%",
    ]
    evidence = [
        f"Sector: {sector.name if sector else 'N/A'} — {sector.composite_score:.1f}/100 ({sector.rotation_phase if sector else 'N/A'})",
        f"Valuation: P/E {fund.pe_ratio:.1f}x vs 5Y avg {fund.hist_5y_avg_pe:.1f}x ({val_label})" if fund else "Valuation reference loaded",
        f"Technicals: RSI {ind.get('rsi', '-')}, ADX {ind.get('adx', '-')}, Supertrend {ind.get('supertrend_dir', '-')}, RS {ind.get('relative_strength_60d', '-')}",
        *sent_notes[:2],
    ]

    next_review = date.today() + timedelta(days=min(cfg["days"], 14 if cfg["group"] == "SHORT" else 30))

    payload = {
        "stock_id": stock.id,
        "symbol": stock.symbol,
        "company_name": stock.name,
        "sector_name": sector.name if sector else "Unclassified",
        "sub_sector": stock.sub_sector,
        "classification": classification,
        "horizon": h_key,
        "is_paper": is_paper,
        "price_at_recommendation": price,
        "current_price": price,
        "entry_low": entry_low,
        "entry_high": entry_high,
        "target_1": target_1,
        "target_2": target_2,
        "stop_loss": stop_loss,
        "trailing_stop_loss": trailing_sl,
        "expected_holding_duration": cfg["dur"],
        "potential_upside_pct": upside,
        "potential_downside_pct": downside,
        "risk_reward_ratio": rr,
        "risk_classification": risk_cls,
        "confidence_score": confidence,
        "sector_score": round(sec_s, 1),
        "fundamental_score": round(fund_s, 1),
        "technical_score": round(tech_s, 1),
        "sentiment_assessment": sent_label,
        "rationale": rationale,
        "key_risks": list(stock.key_risks or []) + ([f"High valuation risk ({val_label})"] if val_label == "EXPENSIVE" else []),
        "events_to_monitor": events_to_monitor,
        "invalidation_conditions": invalidation,
        "evidence": evidence,
        "status": "ACTIVE",
        "return_pct": 0.0,
        "peak_return_pct": 0.0,
        "trough_return_pct": 0.0,
        "next_review_date": next_review,
        "source": stock.source,
        "data_status": stock.data_status,
    }

    if not record_db:
        return payload

    rec = Recommendation(**payload)
    db.add(rec)
    db.flush()

    event = RecommendationEvent(
        recommendation_id=rec.id,
        event_type="CREATED",
        previous_classification="",
        new_classification=rec.classification,
        previous_status="",
        new_status="ACTIVE",
        market_price=price,
        reasoning=f"Initial {h_key} recommendation generated with calibrated confidence {confidence:.1f}/100 (R:R {rr:.2f}x).",
    )
    db.add(event)
    db.commit()
    db.refresh(rec)
    return rec
