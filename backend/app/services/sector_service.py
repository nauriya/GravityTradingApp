"""Engine 2: Sector Intelligence Scoring, Classification & Rotation Engine."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Sector, SectorWeightProfile

DEFAULT_WEIGHTS = {
    "macro_outlook": 15.0,
    "gov_policy": 15.0,
    "global_geo": 15.0,
    "industry_growth": 15.0,
    "tech_innovation": 10.0,
    "sustainability": 10.0,
    "financial_strength": 10.0,
    "momentum_valuation": 10.0,
}

HORIZON_WEIGHT_PRESETS = {
    "DEFAULT": DEFAULT_WEIGHTS,
    "SHORT_TERM": {
        "macro_outlook": 15.0,
        "gov_policy": 10.0,
        "global_geo": 15.0,
        "industry_growth": 10.0,
        "tech_innovation": 5.0,
        "sustainability": 5.0,
        "financial_strength": 10.0,
        "momentum_valuation": 30.0,
    },
    "MEDIUM_TERM": {
        "macro_outlook": 18.0,
        "gov_policy": 15.0,
        "global_geo": 15.0,
        "industry_growth": 17.0,
        "tech_innovation": 8.0,
        "sustainability": 7.0,
        "financial_strength": 10.0,
        "momentum_valuation": 10.0,
    },
    "LONG_TERM": {
        "macro_outlook": 12.0,
        "gov_policy": 15.0,
        "global_geo": 12.0,
        "industry_growth": 18.0,
        "tech_innovation": 15.0,
        "sustainability": 13.0,
        "financial_strength": 10.0,
        "momentum_valuation": 5.0,
    },
}


def compute_weighted_sector_score(sector: Sector, weights: dict[str, float]) -> float:
    total_w = sum(max(0.0, float(v)) for v in weights.values()) or 100.0
    raw = (
        sector.macro_score * max(0.0, float(weights.get("macro_outlook", 15.0)))
        + sector.gov_policy_score * max(0.0, float(weights.get("gov_policy", 15.0)))
        + sector.global_geo_score * max(0.0, float(weights.get("global_geo", 15.0)))
        + sector.industry_growth_score * max(0.0, float(weights.get("industry_growth", 15.0)))
        + sector.tech_innovation_score * max(0.0, float(weights.get("tech_innovation", 10.0)))
        + sector.sustainability_score * max(0.0, float(weights.get("sustainability", 10.0)))
        + sector.financial_strength_score * max(0.0, float(weights.get("financial_strength", 10.0)))
        + sector.momentum_valuation_score * max(0.0, float(weights.get("momentum_valuation", 10.0)))
    ) / total_w
    return round(max(0.0, min(100.0, raw)), 1)


def classify_sector(score: float, valuation_assessment: str) -> tuple[str, str]:
    """Classify attractiveness and recommendation rating. Guards against over-rating expensive sectors."""
    effective = score
    if valuation_assessment == "EXPENSIVE":
        effective -= 3.5
    elif valuation_assessment == "UNDERVALUED":
        effective += 2.0

    if effective >= 78.5:
        return "Highly Attractive", "STRONG OVERWEIGHT"
    if effective >= 71.0:
        return "Attractive", "OVERWEIGHT"
    if effective >= 64.0:
        return "Neutral", "NEUTRAL"
    if effective >= 56.0:
        return "Weak", "UNDERWEIGHT"
    return "Highly Risky", "AVOID"


def build_sector_reasoning(sector: Sector, score: float, rating: str) -> str:
    val_note = (
        f"Valuation is {sector.valuation_assessment.lower()} ({sector.valuation_pe:.1f}x vs {sector.valuation_hist_avg_pe:.1f}x 5Y avg)."
    )
    return (
        f"Weighted score {score:.1f}/100 ({rating}). Macro {sector.macro_score:.0f}, Policy {sector.gov_policy_score:.0f}, "
        f"Geopolitics {sector.global_geo_score:.0f}, Growth {sector.industry_growth_score:.0f}, "
        f"Tech {sector.tech_innovation_score:.0f}, ESG {sector.sustainability_score:.0f}. "
        f"Rotation phase: {sector.rotation_phase} (RS {sector.relative_strength_vs_nifty:.2f}x, FII {sector.fii_flow_bias.lower()}). {val_note}"
    )


def get_weight_dict(db: Session, horizon: str = "DEFAULT") -> dict[str, float]:
    h = horizon.upper() if horizon else "DEFAULT"
    profile = db.query(SectorWeightProfile).filter(SectorWeightProfile.horizon == h).first()
    if profile:
        return {
            "macro_outlook": profile.macro_outlook,
            "gov_policy": profile.gov_policy,
            "global_geo": profile.global_geo,
            "industry_growth": profile.industry_growth,
            "tech_innovation": profile.tech_innovation,
            "sustainability": profile.sustainability,
            "financial_strength": profile.financial_strength,
            "momentum_valuation": profile.momentum_valuation,
        }
    return dict(HORIZON_WEIGHT_PRESETS.get(h, DEFAULT_WEIGHTS))


def recompute_all_sectors(db: Session, horizon: str = "DEFAULT") -> list[Sector]:
    weights = get_weight_dict(db, horizon)
    sectors = db.query(Sector).all()
    for sec in sectors:
        score = compute_weighted_sector_score(sec, weights)
        cls_label, rating = classify_sector(score, sec.valuation_assessment)
        sec.composite_score = score
        sec.attractiveness_class = cls_label
        sec.sector_rating = rating
        sec.reasoning = build_sector_reasoning(sec, score, rating)
    db.commit()
    return sorted(sectors, key=lambda s: s.composite_score, reverse=True)


def get_rotation_insights(sectors: list[Sector]) -> list[dict]:
    """Identify capital movement patterns between leading, improving, weakening, and lagging sectors."""
    leading = [s for s in sectors if s.rotation_phase == "LEADING"]
    improving = [s for s in sectors if s.rotation_phase == "IMPROVING"]
    weakening = [s for s in sectors if s.rotation_phase == "WEAKENING"]
    lagging = [s for s in sectors if s.rotation_phase == "LAGGING"]

    insights = []
    if leading:
        top_names = ", ".join(s.name for s in sorted(leading, key=lambda x: x.relative_strength_vs_nifty, reverse=True)[:3])
        insights.append({
            "theme": "Structural Leaders Absorbing Institutional Flows",
            "direction": "INFLOW",
            "sectors": [s.name for s in leading[:5]],
            "summary": f"Strongest relative strength & volume confirmation concentrated in {top_names}.",
        })
    if improving:
        imp_names = ", ".join(s.name for s in sorted(improving, key=lambda x: x.perf_1m_pct, reverse=True)[:3])
        insights.append({
            "theme": "Early Momentum Rotation (Pre-Leadership Watch)",
            "direction": "ROTATING_IN",
            "sectors": [s.name for s in improving[:5]],
            "summary": f"Capital gradually rotating into {imp_names} with improving 1M momentum and DII support.",
        })
    if lagging or weakening:
        out_names = ", ".join(s.name for s in sorted(lagging + weakening, key=lambda x: x.perf_1m_pct)[:3])
        insights.append({
            "theme": "Capital Outflow / Defensive Trim Zones",
            "direction": "OUTFLOW",
            "sectors": [s.name for s in (lagging + weakening)[:5]],
            "summary": f"Relative underperformance and distribution pressure observed in {out_names}.",
        })

    # Specific cyclical vs defensive tilt
    cyc_avg = sum(s.perf_1m_pct for s in sectors if s.is_cyclical) / max(sum(1 for s in sectors if s.is_cyclical), 1)
    def_avg = sum(s.perf_1m_pct for s in sectors if s.is_defensive) / max(sum(1 for s in sectors if s.is_defensive), 1)
    insights.append({
        "theme": "Cyclical vs Defensive Breadth",
        "direction": "CYCLICAL_TILT" if cyc_avg >= def_avg else "DEFENSIVE_TILT",
        "sectors": ["Cyclicals", "Defensives"],
        "summary": f"1M avg return: Cyclicals {cyc_avg:+.2f}% vs Defensives {def_avg:+.2f}%. Market currently exhibits {'risk-on cyclical preference' if cyc_avg >= def_avg else 'cautious defensive rotation'}.",
    })
    return insights
