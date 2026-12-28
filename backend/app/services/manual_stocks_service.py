"""Engine 5: MY STOCKS — Strictly Manual Entry Tracking & Independent AI Reassessment."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.models import (
    FundamentalRecord,
    NewsItem,
    Sector,
    Stock,
    TechnicalSnapshot,
    UserHoldingEvaluation,
    UserHoldingExit,
    UserHoldingLot,
    UserSettings,
)
from app.services.risk_service import evaluate_sector_concentration


def get_manual_portfolio_summary(db: Session) -> dict:
    """Aggregate strictly user-entered purchase lots & manual partial exits."""
    lots = db.query(UserHoldingLot).order_by(UserHoldingLot.purchase_date.asc()).all()
    settings = db.query(UserSettings).first()
    max_sec_pct = settings.max_sector_exposure_pct if settings else 25.0

    grouped: dict[str, list[UserHoldingLot]] = defaultdict(list)
    for lot in lots:
        grouped[lot.symbol.upper()].append(lot)

    holdings: list[dict] = []
    total_invested = 0.0
    total_current_val = 0.0
    total_realised_pnl = 0.0
    sector_value_map: dict[str, float] = defaultdict(float)

    for sym, sym_lots in grouped.items():
        stock = db.query(Stock).filter(Stock.symbol == sym).first()
        sector = db.query(Sector).filter(Sector.id == stock.sector_id).first() if stock else None
        sec_name = sector.name if sector else "Other / Unlisted"

        active_qty = sum(l.remaining_quantity for l in sym_lots)
        cost_basis_active = sum(l.remaining_quantity * l.purchase_price for l in sym_lots)
        weighted_avg = (cost_basis_active / active_qty) if active_qty > 0 else 0.0
        total_orig_qty = sum(l.quantity for l in sym_lots)

        realised_pnl = 0.0
        exit_records = []
        for l in sym_lots:
            for ex in l.exits:
                realised_pnl += ex.realised_pnl
                exit_records.append({
                    "id": ex.id,
                    "lot_id": l.id,
                    "exit_date": ex.exit_date.isoformat(),
                    "exit_price": ex.exit_price,
                    "quantity": ex.quantity,
                    "realised_pnl": round(ex.realised_pnl, 2),
                    "notes": ex.notes,
                })

        total_realised_pnl += realised_pnl
        current_price = stock.current_price if stock else weighted_avg
        market_value = round(active_qty * current_price, 2)
        unrealised_pnl = round(market_value - cost_basis_active, 2)
        unrealised_pct = round((unrealised_pnl / cost_basis_active) * 100.0, 2) if cost_basis_active > 0 else 0.0

        earliest_date = min(l.purchase_date for l in sym_lots)
        holding_days = (date.today() - earliest_date).days

        if active_qty > 0:
            total_invested += cost_basis_active
            total_current_val += market_value
            sector_value_map[sec_name] += market_value

        latest_eval = (
            db.query(UserHoldingEvaluation)
            .filter(UserHoldingEvaluation.symbol == sym)
            .order_by(UserHoldingEvaluation.evaluated_at.desc())
            .first()
        )

        holdings.append({
            "symbol": sym,
            "stock_name": sym_lots[0].stock_name,
            "sector_name": sec_name,
            "investment_horizon": sym_lots[-1].investment_horizon,
            "total_original_qty": round(total_orig_qty, 4),
            "remaining_quantity": round(active_qty, 4),
            "weighted_avg_price": round(weighted_avg, 2),
            "current_price": round(current_price, 2),
            "invested_value": round(cost_basis_active, 2),
            "current_value": market_value,
            "unrealised_pnl": unrealised_pnl,
            "unrealised_pnl_pct": unrealised_pct,
            "realised_pnl": round(realised_pnl, 2),
            "holding_days": holding_days,
            "data_status": stock.data_status if stock else "MANUAL_PRICE_ONLY",
            "ai_evaluation": {
                "ai_action": latest_eval.ai_action,
                "suggested_stop_loss": latest_eval.suggested_stop_loss,
                "thesis_status": latest_eval.thesis_status,
                "concentration_warning": latest_eval.concentration_warning,
                "rationale": latest_eval.rationale,
                "evaluated_at": latest_eval.evaluated_at.isoformat(),
            } if latest_eval else None,
            "lots": [
                {
                    "id": l.id,
                    "purchase_date": l.purchase_date.isoformat(),
                    "purchase_price": l.purchase_price,
                    "quantity": l.quantity,
                    "remaining_quantity": l.remaining_quantity,
                    "investment_horizon": l.investment_horizon,
                    "notes": l.notes,
                }
                for l in sym_lots
            ],
            "exits": exit_records,
        })

    sector_exposure = {}
    if total_current_val > 0:
        for sec, val in sorted(sector_value_map.items(), key=lambda x: x[1], reverse=True):
            pct = round((val / total_current_val) * 100.0, 2)
            sector_exposure[sec] = {
                "value": round(val, 2),
                "weight_pct": pct,
                "over_limit": pct >= max_sec_pct,
            }

    total_unrealised = round(total_current_val - total_invested, 2)
    return {
        "strictly_manual": True,
        "broker_connected": False,
        "active_stock_count": sum(1 for h in holdings if h["remaining_quantity"] > 0),
        "total_invested_inr": round(total_invested, 2),
        "total_current_value_inr": round(total_current_val, 2),
        "total_unrealised_pnl_inr": total_unrealised,
        "total_unrealised_pnl_pct": round((total_unrealised / total_invested) * 100.0, 2) if total_invested > 0 else 0.0,
        "total_realised_pnl_inr": round(total_realised_pnl, 2),
        "sector_exposure": sector_exposure,
        "sector_weights_pct": {k: v["weight_pct"] for k, v in sector_exposure.items()},
        "holdings": holdings,
    }


def evaluate_manual_holding(db: Session, symbol: str) -> UserHoldingEvaluation | None:
    """Independently reassess a manually entered holding. Never rubber-stamps HOLD."""
    sym = symbol.upper()
    summary = get_manual_portfolio_summary(db)
    holding = next((h for h in summary["holdings"] if h["symbol"] == sym and h["remaining_quantity"] > 0), None)
    if not holding:
        return None

    stock = db.query(Stock).filter(Stock.symbol == sym).first()
    sector = db.query(Sector).filter(Sector.id == stock.sector_id).first() if stock else None
    fund = (
        db.query(FundamentalRecord)
        .filter(FundamentalRecord.stock_id == stock.id, FundamentalRecord.is_latest.is_(True))
        .first()
    ) if stock else None
    tech = (
        db.query(TechnicalSnapshot)
        .filter(TechnicalSnapshot.stock_id == stock.id, TechnicalSnapshot.horizon_group == "MEDIUM")
        .first()
    ) if stock else None
    settings = db.query(UserSettings).first()
    max_sec_pct = settings.max_sector_exposure_pct if settings else 25.0

    current_price = holding["current_price"]
    avg_price = holding["weighted_avg_price"]
    pnl_pct = holding["unrealised_pnl_pct"]
    sec_name = sector.name if sector else holding["sector_name"]

    sec_s = sector.composite_score if sector else 55.0
    fund_s = fund.fundamental_score if fund else (stock.fundamental_score if stock else 55.0)
    tech_s = tech.technical_score if tech else (stock.technical_score if stock else 55.0)
    val_label = fund.valuation_label if fund else "FAIR"
    ind = tech.indicators if tech else {}
    atr = float(ind.get("atr", current_price * 0.02))
    st_level = float(ind.get("supertrend_level", current_price * 0.92))

    # Independent action matrix
    conc = evaluate_sector_concentration(sec_name, summary["sector_weights_pct"], max_sec_pct)
    conc_warning = conc["message"] if conc["level"] in ("HIGH", "MODERATE") else ""

    if fund_s < 48 and tech_s < 48:
        ai_action = "SELL"
        thesis_status = "BROKEN"
        sl = round(current_price * 0.96, 2)
        reason = f"Independent check flags dual deterioration: Fundamentals ({fund_s:.1f}/100) and Technicals ({tech_s:.1f}/100) both weak in {sec_name}."
    elif pnl_pct >= 28.0 and (val_label == "EXPENSIVE" or float(ind.get("rsi", 55)) >= 68):
        ai_action = "PARTIAL PROFIT BOOKING"
        thesis_status = "INTACT"
        sl = round(max(avg_price * 1.12, st_level), 2)
        reason = f"Strong unrealised gain ({pnl_pct:+.1f}%) paired with {val_label.lower()} valuation / elevated RSI ({ind.get('rsi', '-')}). Lock in 25–35% gains and trail remainder."
    elif conc["level"] == "HIGH" and sec_s < 75:
        ai_action = "AVOID ADDITIONAL PURCHASES"
        thesis_status = "WATCH"
        sl = round(max(avg_price * 0.92, current_price - atr * 2.5), 2)
        reason = f"Existing sector exposure ({conc['current_sector_pct']:.1f}%) exceeds {max_sec_pct:.0f}% threshold while sector score is {sec_s:.1f}/100. Hold existing cautiously, do not average up."
    elif pnl_pct <= -10.0 and sec_s < 65:
        ai_action = "REASSESS"
        thesis_status = "WEAKENING"
        sl = round(current_price - atr * 1.8, 2)
        reason = f"Position down {pnl_pct:.1f}% versus weighted entry ₹{avg_price:,.1f} with soft sector outlook ({sec_s:.1f}/100). Re-validate original investment thesis immediately."
    elif pnl_pct >= 8.0 and tech_s >= 60:
        ai_action = "HOLD WITH REVISED STOP-LOSS"
        thesis_status = "STRENGTHENING"
        sl = round(max(avg_price * 1.01, min(current_price - atr * 2.4, st_level)), 2)
        reason = f"Position in profit ({pnl_pct:+.1f}%) with intact fundamentals ({fund_s:.1f}) and constructive trend ({tech_s:.1f}). Raise trailing stop-loss to protect capital."
    else:
        ai_action = "HOLD"
        thesis_status = "INTACT"
        sl = round(max(1.0, min(avg_price * 0.92, current_price - atr * 2.6)), 2)
        reason = f"Thesis remains intact: Sector {sec_s:.1f}, Fundamentals {fund_s:.1f} ({val_label}), Technicals {tech_s:.1f}. Continue monitoring quarterly earnings and support near ₹{sl:,.1f}."

    # Check recent confirmed news
    news = [
        n for n in db.query(NewsItem).order_by(NewsItem.published_at.desc()).limit(20).all()
        if sym in (n.affected_symbols or [])
    ]
    if news:
        reason += f" Latest catalyst: '{news[0].title}' ({news[0].sentiment})."

    ev = UserHoldingEvaluation(
        symbol=sym,
        current_price=current_price,
        weighted_avg_price=avg_price,
        unrealised_pnl_pct=pnl_pct,
        ai_action=ai_action,
        suggested_stop_loss=sl,
        thesis_status=thesis_status,
        concentration_warning=conc_warning,
        rationale=reason,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


def add_manual_exit(db: Session, lot_id: int, exit_date: date, exit_price: float, quantity: float, notes: str = "") -> UserHoldingExit:
    lot = db.query(UserHoldingLot).filter(UserHoldingLot.id == lot_id).first()
    if not lot:
        raise ValueError("Holding lot not found")
    if quantity <= 0 or quantity > lot.remaining_quantity:
        raise ValueError(f"Exit quantity must be between 0 and remaining quantity ({lot.remaining_quantity})")

    realised = round((exit_price - lot.purchase_price) * quantity, 2)
    ex = UserHoldingExit(
        lot_id=lot.id,
        exit_date=exit_date,
        exit_price=exit_price,
        quantity=quantity,
        realised_pnl=realised,
        notes=notes,
    )
    lot.remaining_quantity = round(lot.remaining_quantity - quantity, 4)
    db.add(ex)
    db.commit()
    db.refresh(ex)
    return ex
