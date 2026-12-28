"""Risk management, position sizing, and portfolio concentration guard."""
from __future__ import annotations


def calculate_position_size(
    capital_inr: float,
    max_risk_per_trade_pct: float,
    entry_price: float,
    stop_loss: float,
    max_allocation_pct: float = 15.0,
) -> dict:
    """Calculate disciplined advisory position sizing.

    Never returns a share count without explicit capital, entry price, and stop-loss.
    """
    if capital_inr <= 0 or entry_price <= 0 or stop_loss <= 0 or stop_loss >= entry_price:
        return {
            "valid": False,
            "recommended_qty": 0,
            "position_value_inr": 0.0,
            "risk_amount_inr": 0.0,
            "allocation_pct": 0.0,
            "note": "Position size requires valid positive capital, entry price, and stop-loss below entry.",
        }

    risk_budget = capital_inr * (max_risk_per_trade_pct / 100.0)
    risk_per_share = entry_price - stop_loss
    qty_by_risk = int(risk_budget // risk_per_share)

    max_value = capital_inr * (max_allocation_pct / 100.0)
    qty_by_cap = int(max_value // entry_price)

    recommended_qty = max(0, min(qty_by_risk, qty_by_cap))
    pos_value = round(recommended_qty * entry_price, 2)
    actual_risk = round(recommended_qty * risk_per_share, 2)
    alloc_pct = round((pos_value / capital_inr) * 100.0, 2)

    return {
        "valid": True,
        "recommended_qty": recommended_qty,
        "position_value_inr": pos_value,
        "risk_amount_inr": actual_risk,
        "risk_pct_of_capital": round((actual_risk / capital_inr) * 100.0, 2),
        "allocation_pct": alloc_pct,
        "risk_per_share": round(risk_per_share, 2),
        "binding_constraint": "MAX_ALLOCATION" if qty_by_cap < qty_by_risk else "STOP_LOSS_RISK",
        "note": "Advisory sizing guideline only. User decides whether to invest.",
    }


def evaluate_sector_concentration(
    target_sector: str,
    user_sector_weights: dict[str, float],
    max_sector_exposure_pct: float = 25.0,
) -> dict:
    current_pct = round(user_sector_weights.get(target_sector, 0.0), 1)
    if current_pct >= max_sector_exposure_pct:
        return {
            "level": "HIGH",
            "current_sector_pct": current_pct,
            "message": f"Concentration alert: Manual MY STOCKS already hold {current_pct:.1f}% in {target_sector} (limit {max_sector_exposure_pct:.0f}%). Evaluate diversification before adding.",
            "suggested_priority": "LOW_PRIORITY_DUE_TO_OVERLAP",
        }
    if current_pct >= max_sector_exposure_pct * 0.7:
        return {
            "level": "MODERATE",
            "current_sector_pct": current_pct,
            "message": f"Moderate overlap: {current_pct:.1f}% manual exposure in {target_sector}. Consider smaller incremental sizing.",
            "suggested_priority": "MODERATE_PRIORITY",
        }
    return {
        "level": "LOW",
        "current_sector_pct": current_pct,
        "message": f"Low sector overlap ({current_pct:.1f}% current manual exposure in {target_sector}). Good diversification fit.",
        "suggested_priority": "NORMAL_PRIORITY",
    }


def classify_risk(atr_pct: float, beta: float, debt_to_equity: float, valuation_label: str) -> str:
    score = 0
    if atr_pct >= 2.8:
        score += 2
    elif atr_pct >= 2.0:
        score += 1
    if beta >= 1.25:
        score += 1
    if debt_to_equity >= 1.0:
        score += 1
    if valuation_label == "EXPENSIVE":
        score += 2
    elif valuation_label == "STRETCHED":
        score += 1

    if score >= 4:
        return "HIGH"
    if score >= 2:
        return "MODERATE"
    return "LOW"
