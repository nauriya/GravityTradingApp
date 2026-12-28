"""REST API routes for all 12 modules of the Gravity Investment Intelligence Platform.

STRICT OPERATIONAL BOUNDARY: No broker integration, no credential endpoints, no order execution.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import (
    AlertItem,
    BacktestRun,
    ChatMessage,
    DailyBriefing,
    DataSource,
    FundamentalRecord,
    GeopoliticalEvent,
    MacroIndicator,
    NewsItem,
    PriceBar,
    Recommendation,
    RecommendationEvent,
    Sector,
    SectorScoreHistory,
    SectorWeightProfile,
    Stock,
    TechnicalSnapshot,
    UserHoldingLot,
    UserSettings,
    WatchlistItem,
)
from app.services.analytics_service import get_full_analytics
from app.services.backtest_service import run_backtest
from app.services.chat_service import answer_chat_query
from app.services.manual_stocks_service import (
    add_manual_exit,
    evaluate_manual_holding,
    get_manual_portfolio_summary,
)
from app.services.monitoring_service import generate_daily_briefing, run_monitoring_cycle
from app.services.recommendation_service import HORIZON_CONFIG, generate_recommendation_for_stock
from app.services.risk_service import calculate_position_size, evaluate_sector_concentration
from app.services.sector_service import (
    classify_sector,
    compute_weighted_sector_score,
    get_rotation_insights,
    get_weight_dict,
    recompute_all_sectors,
)

router = APIRouter(prefix="/api")


# ---------------------------------------------------------------------------
# Pydantic Request Models
# ---------------------------------------------------------------------------

class SectorWeightUpdate(BaseModel):
    horizon: str = "DEFAULT"
    macro_outlook: float = Field(ge=0, le=100)
    gov_policy: float = Field(ge=0, le=100)
    global_geo: float = Field(ge=0, le=100)
    industry_growth: float = Field(ge=0, le=100)
    tech_innovation: float = Field(ge=0, le=100)
    sustainability: float = Field(ge=0, le=100)
    financial_strength: float = Field(ge=0, le=100)
    momentum_valuation: float = Field(ge=0, le=100)


class GenerateRecRequest(BaseModel):
    symbol: str
    horizon: str = "90D"
    is_paper: bool = False


class ManualLotCreate(BaseModel):
    stock_name: str = Field(min_length=1, max_length=160)
    symbol: str = Field(min_length=1, max_length=24)
    purchase_date: date
    purchase_price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    investment_horizon: str = "LONG_TERM"
    notes: str = ""


class ManualExitCreate(BaseModel):
    exit_date: date
    exit_price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    notes: str = ""


class WatchlistCreate(BaseModel):
    symbol: str
    target_entry_price: Optional[float] = None
    horizon: str = "30D"
    notes: str = ""


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    session_id: str = "default"


class BacktestRequest(BaseModel):
    name: str = ""
    strategy: str = "EMA_CROSSOVER"
    horizon: str = "30D"
    sector_filter: str = "ALL"
    initial_capital: float = Field(default=1_000_000.0, gt=0)
    stop_loss_pct: float = Field(default=6.0, gt=0.5, lt=50)
    target_pct: float = Field(default=14.0, gt=1.0, lt=200)
    slippage_bps: float = Field(default=10.0, ge=0, le=100)


class UserSettingsUpdate(BaseModel):
    capital_inr: Optional[float] = Field(default=None, gt=0)
    max_risk_per_trade_pct: Optional[float] = Field(default=None, gt=0.1, le=10.0)
    max_sector_exposure_pct: Optional[float] = Field(default=None, gt=5.0, le=100.0)
    default_horizon: Optional[str] = None
    risk_profile: Optional[str] = None
    theme_mode: Optional[str] = None
    alert_min_severity: Optional[str] = None


class PositionSizeRequest(BaseModel):
    entry_price: float = Field(gt=0)
    stop_loss: float = Field(gt=0)
    max_allocation_pct: float = Field(default=15.0, gt=1, le=100)


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def _serialize_sector(s: Sector, score_override: float | None = None, rating_override: str | None = None, cls_override: str | None = None) -> dict:
    return {
        "id": s.id,
        "slug": s.slug,
        "name": s.name,
        "parent_group": s.parent_group,
        "benchmark_index": s.benchmark_index,
        "is_emerging": s.is_emerging,
        "is_cyclical": s.is_cyclical,
        "is_defensive": s.is_defensive,
        "market_size_note": s.market_size_note,
        "description": s.description,
        "pillar_scores": {
            "macro_outlook": s.macro_score,
            "gov_policy": s.gov_policy_score,
            "global_geo": s.global_geo_score,
            "industry_growth": s.industry_growth_score,
            "tech_innovation": s.tech_innovation_score,
            "sustainability": s.sustainability_score,
            "financial_strength": s.financial_strength_score,
            "momentum_valuation": s.momentum_valuation_score,
        },
        "perf_1w_pct": s.perf_1w_pct,
        "perf_1m_pct": s.perf_1m_pct,
        "perf_3m_pct": s.perf_3m_pct,
        "perf_1y_pct": s.perf_1y_pct,
        "relative_strength_vs_nifty": s.relative_strength_vs_nifty,
        "fii_flow_bias": s.fii_flow_bias,
        "dii_flow_bias": s.dii_flow_bias,
        "volume_ratio_20d": s.volume_ratio_20d,
        "rotation_phase": s.rotation_phase,
        "valuation_pe": s.valuation_pe,
        "valuation_hist_avg_pe": s.valuation_hist_avg_pe,
        "valuation_assessment": s.valuation_assessment,
        "esg_risk_level": s.esg_risk_level,
        "recommended_horizon": s.recommended_horizon,
        "short_term_outlook": s.short_term_outlook,
        "medium_term_outlook": s.medium_term_outlook,
        "long_term_outlook": s.long_term_outlook,
        "key_drivers": s.key_drivers,
        "major_risks": s.major_risks,
        "geopolitical_impact": s.geopolitical_impact,
        "policy_impact": s.policy_impact,
        "sustainability_outlook": s.sustainability_outlook,
        "upgrade_conditions": s.upgrade_conditions,
        "invalidation_conditions": s.invalidation_conditions,
        "composite_score": score_override if score_override is not None else s.composite_score,
        "attractiveness_class": cls_override if cls_override is not None else s.attractiveness_class,
        "sector_rating": rating_override if rating_override is not None else s.sector_rating,
        "reasoning": s.reasoning,
        "top_companies": [st.symbol for st in s.stocks[:5]],
        "source": s.source,
        "data_status": s.data_status,
        "updated_at": s.updated_at.isoformat() if s.updated_at else "",
    }


def _serialize_rec(r: Recommendation, concentration: dict | None = None, sizing: dict | None = None) -> dict:
    return {
        "id": r.id,
        "stock_id": r.stock_id,
        "symbol": r.symbol,
        "company_name": r.company_name,
        "sector_name": r.sector_name,
        "sub_sector": r.sub_sector,
        "classification": r.classification,
        "horizon": r.horizon,
        "is_paper": r.is_paper,
        "price_at_recommendation": r.price_at_recommendation,
        "current_price": r.current_price,
        "entry_low": r.entry_low,
        "entry_high": r.entry_high,
        "target_1": r.target_1,
        "target_2": r.target_2,
        "stop_loss": r.stop_loss,
        "trailing_stop_loss": r.trailing_stop_loss,
        "expected_holding_duration": r.expected_holding_duration,
        "potential_upside_pct": r.potential_upside_pct,
        "potential_downside_pct": r.potential_downside_pct,
        "risk_reward_ratio": r.risk_reward_ratio,
        "risk_classification": r.risk_classification,
        "confidence_score": r.confidence_score,
        "sector_score": r.sector_score,
        "fundamental_score": r.fundamental_score,
        "technical_score": r.technical_score,
        "sentiment_assessment": r.sentiment_assessment,
        "rationale": r.rationale,
        "key_risks": r.key_risks,
        "events_to_monitor": r.events_to_monitor,
        "invalidation_conditions": r.invalidation_conditions,
        "evidence": r.evidence,
        "status": r.status,
        "return_pct": r.return_pct,
        "peak_return_pct": r.peak_return_pct,
        "trough_return_pct": r.trough_return_pct,
        "next_review_date": r.next_review_date.isoformat() if r.next_review_date else "",
        "concentration_overlay": concentration,
        "position_sizing": sizing,
        "source": r.source,
        "data_status": r.data_status,
        "created_at": r.created_at.isoformat() if r.created_at else "",
        "updated_at": r.updated_at.isoformat() if r.updated_at else "",
    }


# ---------------------------------------------------------------------------
# Health & Executive Dashboard
# ---------------------------------------------------------------------------

@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "market": settings.default_market,
        "data_mode": settings.data_mode,
        "advisory_only": True,
        "broker_integration_enabled": False,
        "trade_execution_enabled": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/dashboard")
def get_executive_dashboard(db: Session = Depends(get_db)):
    sectors = db.query(Sector).order_by(Sector.composite_score.desc()).all()
    top_sectors = [_serialize_sector(s) for s in sectors[:6]]
    avoid_sectors = [_serialize_sector(s) for s in sorted(sectors, key=lambda x: x.composite_score)[:5]]

    active_recs = (
        db.query(Recommendation)
        .filter(Recommendation.status == "ACTIVE", Recommendation.is_paper.is_(False))
        .order_by(Recommendation.confidence_score.desc())
        .all()
    )
    top_opportunities = [
        _serialize_rec(r) for r in active_recs if r.classification in ("STRONG BUY", "BUY")
    ][:8]

    manual = get_manual_portfolio_summary(db)
    macros = db.query(MacroIndicator).all()
    key_codes = ["INDIA_GDP", "RBI_REPO", "INDIA_CPI", "USDINR", "BRENT", "FED_RATE", "FII_FLOW", "DII_FLOW"]
    key_macros = [
        {
            "code": m.code, "name": m.name, "region": m.region, "value": m.value,
            "previous_value": m.previous_value, "unit": m.unit, "trend": m.trend,
            "equity_impact": m.equity_impact, "source": m.source, "data_status": m.data_status,
        }
        for m in macros if m.code in key_codes
    ]

    morning_brief = (
        db.query(DailyBriefing)
        .filter(DailyBriefing.briefing_type == "MORNING")
        .order_by(DailyBriefing.generated_at.desc())
        .first()
    )
    unread_alerts = db.query(AlertItem).filter(AlertItem.is_read.is_(False)).count()
    recent_news = db.query(NewsItem).order_by(NewsItem.published_at.desc()).limit(5).all()
    analytics = get_full_analytics(db)

    # Latest stocks movers
    stocks = db.query(Stock).order_by(Stock.day_change_pct.desc()).all()
    movers = [{"symbol": s.symbol, "name": s.name, "price": s.current_price, "chg": s.day_change_pct, "overall": s.overall_quality_score} for s in stocks[:4]]
    laggards = [{"symbol": s.symbol, "name": s.name, "price": s.current_price, "chg": s.day_change_pct, "overall": s.overall_quality_score} for s in stocks[-4:]]

    return {
        "provenance": {
            "market": "INDIA (NSE/BSE)",
            "data_status": "DEMO_BASELINE",
            "advisory_only": True,
            "broker_connected": False,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "notice": "Reference baseline dataset active for full quantitative analysis. Swap adapters in backend/app/providers/ for licensed real-time exchange feeds.",
        },
        "market_pulse": {
            "total_sectors_tracked": len(sectors),
            "attractive_sector_count": sum(1 for s in sectors if s.sector_rating in ("STRONG OVERWEIGHT", "OVERWEIGHT")),
            "caution_sector_count": sum(1 for s in sectors if s.sector_rating in ("UNDERWEIGHT", "AVOID")),
            "active_recommendations": len(active_recs),
            "unread_alerts": unread_alerts,
            "win_rate_pct": analytics["ai_recommendation_analytics"]["metrics"]["win_rate_pct"],
            "avg_return_pct": analytics["ai_recommendation_analytics"]["metrics"]["avg_return_pct"],
        },
        "key_macros": key_macros,
        "top_sectors": top_sectors,
        "avoid_sectors": avoid_sectors,
        "sector_heatmap": [
            {
                "slug": s.slug, "name": s.name, "group": s.parent_group,
                "score": s.composite_score, "perf_1m": s.perf_1m_pct, "rating": s.sector_rating,
                "phase": s.rotation_phase, "is_emerging": s.is_emerging,
            }
            for s in sectors
        ],
        "top_opportunities": top_opportunities,
        "my_stocks_summary": {
            "active_stock_count": manual["active_stock_count"],
            "total_invested_inr": manual["total_invested_inr"],
            "total_current_value_inr": manual["total_current_value_inr"],
            "total_unrealised_pnl_inr": manual["total_unrealised_pnl_inr"],
            "total_unrealised_pnl_pct": manual["total_unrealised_pnl_pct"],
            "needs_attention": [
                h for h in manual["holdings"]
                if h["ai_evaluation"] and h["ai_evaluation"]["ai_action"] != "HOLD"
            ][:4],
        },
        "upcoming_actions": analytics["upcoming_actions"],
        "recent_news": [
            {
                "id": n.id, "title": n.title, "category": n.category, "sentiment": n.sentiment,
                "impact_level": n.impact_level, "is_confirmed": n.is_confirmed, "source": n.source,
                "published_at": n.published_at.isoformat(), "affected_symbols": n.affected_symbols,
            }
            for n in recent_news
        ],
        "morning_brief": {
            "headline": morning_brief.headline,
            "sections": morning_brief.sections,
            "generated_at": morning_brief.generated_at.isoformat(),
        } if morning_brief else None,
        "movers": movers,
        "laggards": laggards,
    }


# ---------------------------------------------------------------------------
# Engine 1: Market, Macro, Geopolitical & News Intelligence
# ---------------------------------------------------------------------------

@router.get("/market-intelligence")
def get_market_intelligence(db: Session = Depends(get_db)):
    macros = db.query(MacroIndicator).all()
    geo = db.query(GeopoliticalEvent).order_by(GeopoliticalEvent.event_date.desc()).all()
    news = db.query(NewsItem).order_by(NewsItem.published_at.desc()).all()
    return {
        "global_macro": [
            {
                "code": m.code, "name": m.name, "category": m.category, "value": m.value,
                "previous_value": m.previous_value, "unit": m.unit, "trend": m.trend,
                "equity_impact": m.equity_impact, "commentary": m.commentary,
                "source": m.source, "data_status": m.data_status, "observed_at": m.observed_at.isoformat(),
            }
            for m in macros if m.region == "GLOBAL"
        ],
        "india_macro": [
            {
                "code": m.code, "name": m.name, "category": m.category, "value": m.value,
                "previous_value": m.previous_value, "unit": m.unit, "trend": m.trend,
                "equity_impact": m.equity_impact, "commentary": m.commentary,
                "source": m.source, "data_status": m.data_status, "observed_at": m.observed_at.isoformat(),
            }
            for m in macros if m.region == "INDIA"
        ],
        "geopolitical_events": [
            {
                "id": g.id, "slug": g.slug, "title": g.title, "epistemic_status": g.epistemic_status,
                "severity": g.severity, "what_happened": g.what_happened,
                "affected_regions": g.affected_regions, "affected_industries": g.affected_industries,
                "beneficiary_sectors": g.beneficiary_sectors, "at_risk_sectors": g.at_risk_sectors,
                "short_term_impact": g.short_term_impact, "long_term_impact": g.long_term_impact,
                "affected_companies": g.affected_companies, "economic_assessment": g.economic_assessment,
                "net_india_bias": g.net_india_bias, "source": g.source,
                "data_status": g.data_status, "event_date": g.event_date.isoformat(),
            }
            for g in geo
        ],
        "news_feed": [
            {
                "id": n.id, "title": n.title, "summary": n.summary, "category": n.category,
                "sentiment": n.sentiment, "sentiment_score": n.sentiment_score,
                "impact_level": n.impact_level, "is_confirmed": n.is_confirmed,
                "source": n.source, "affected_sectors": n.affected_sectors,
                "affected_symbols": n.affected_symbols, "published_at": n.published_at.isoformat(),
                "data_status": n.data_status,
            }
            for n in news
        ],
    }


# ---------------------------------------------------------------------------
# Engine 2: Sector Intelligence, Scoring Weights & Rotation
# ---------------------------------------------------------------------------

@router.get("/sectors")
def list_sectors(
    horizon: str = Query(default="DEFAULT"),
    group: Optional[str] = Query(default=None),
    emerging_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    weights = get_weight_dict(db, horizon)
    query = db.query(Sector)
    if group and group != "ALL":
        query = query.filter(Sector.parent_group == group)
    if emerging_only:
        query = query.filter(Sector.is_emerging.is_(True))
    sectors = query.all()

    items = []
    for s in sectors:
        w_score = compute_weighted_sector_score(s, weights)
        cls_l, rating = classify_sector(w_score, s.valuation_assessment)
        items.append(_serialize_sector(s, score_override=w_score, rating_override=rating, cls_override=cls_l))
    items.sort(key=lambda x: x["composite_score"], reverse=True)

    return {
        "horizon": horizon.upper(),
        "weights": weights,
        "groups": sorted({s.parent_group for s in db.query(Sector).all()}),
        "rotation_insights": get_rotation_insights(sectors),
        "sectors": items,
    }


@router.get("/sectors/{slug}")
def get_sector_detail(slug: str, db: Session = Depends(get_db)):
    sec = db.query(Sector).filter(Sector.slug == slug).first()
    if not sec:
        raise HTTPException(status_code=404, detail="Sector not found")
    history = (
        db.query(SectorScoreHistory)
        .filter(SectorScoreHistory.sector_id == sec.id)
        .order_by(SectorScoreHistory.recorded_date.asc())
        .all()
    )
    ranked_stocks = sorted(sec.stocks, key=lambda s: s.overall_quality_score, reverse=True)
    return {
        "sector": _serialize_sector(sec),
        "score_history": [
            {"date": h.recorded_date.isoformat(), "score": h.composite_score, "rating": h.sector_rating, "rs": h.relative_strength}
            for h in history
        ],
        "ranked_stocks": [
            {
                "symbol": st.symbol, "name": st.name, "sub_sector": st.sub_sector,
                "current_price": st.current_price, "day_change_pct": st.day_change_pct,
                "market_cap_cr": st.market_cap_cr, "market_cap_tier": st.market_cap_tier,
                "discovery_tags": st.discovery_tags, "fundamental_score": st.fundamental_score,
                "technical_score": st.technical_score, "sentiment_score": st.sentiment_score,
                "overall_quality_score": st.overall_quality_score,
            }
            for st in ranked_stocks
        ],
    }


@router.get("/sector-weights")
def list_sector_weights(db: Session = Depends(get_db)):
    profiles = db.query(SectorWeightProfile).all()
    return [
        {
            "horizon": p.horizon,
            "macro_outlook": p.macro_outlook,
            "gov_policy": p.gov_policy,
            "global_geo": p.global_geo,
            "industry_growth": p.industry_growth,
            "tech_innovation": p.tech_innovation,
            "sustainability": p.sustainability,
            "financial_strength": p.financial_strength,
            "momentum_valuation": p.momentum_valuation,
        }
        for p in profiles
    ]


@router.put("/sector-weights")
def update_sector_weights(payload: SectorWeightUpdate, db: Session = Depends(get_db)):
    h = payload.horizon.upper()
    total = (
        payload.macro_outlook + payload.gov_policy + payload.global_geo + payload.industry_growth
        + payload.tech_innovation + payload.sustainability + payload.financial_strength + payload.momentum_valuation
    )
    if total <= 0:
        raise HTTPException(status_code=400, detail="Weights must sum to a positive number")

    prof = db.query(SectorWeightProfile).filter(SectorWeightProfile.horizon == h).first()
    if not prof:
        prof = SectorWeightProfile(horizon=h)
        db.add(prof)
    prof.macro_outlook = payload.macro_outlook
    prof.gov_policy = payload.gov_policy
    prof.global_geo = payload.global_geo
    prof.industry_growth = payload.industry_growth
    prof.tech_innovation = payload.tech_innovation
    prof.sustainability = payload.sustainability
    prof.financial_strength = payload.financial_strength
    prof.momentum_valuation = payload.momentum_valuation
    db.commit()

    if h == "DEFAULT":
        recompute_all_sectors(db, "DEFAULT")
    return {"status": "updated", "horizon": h, "raw_sum": round(total, 1)}


# ---------------------------------------------------------------------------
# Engine 3: Stock Screening & Deep-Dive Research
# ---------------------------------------------------------------------------

@router.get("/stocks")
def list_stocks(
    sector_slug: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Stock)
    if sector_slug and sector_slug != "ALL":
        sec = db.query(Sector).filter(Sector.slug == sector_slug).first()
        if sec:
            query = query.filter(Stock.sector_id == sec.id)
    stocks = query.all()
    if tag and tag != "ALL":
        stocks = [s for s in stocks if tag in (s.discovery_tags or [])]
    if search:
        q = search.lower()
        stocks = [s for s in stocks if q in s.symbol.lower() or q in s.name.lower() or q in s.sub_sector.lower()]
    stocks.sort(key=lambda s: s.overall_quality_score, reverse=True)

    sec_names = {s.id: (s.name, s.slug, s.sector_rating) for s in db.query(Sector).all()}
    return [
        {
            "symbol": st.symbol,
            "name": st.name,
            "sector_name": sec_names.get(st.sector_id, ("", "", ""))[0],
            "sector_slug": sec_names.get(st.sector_id, ("", "", ""))[1],
            "sector_rating": sec_names.get(st.sector_id, ("", "", ""))[2],
            "sub_sector": st.sub_sector,
            "market_cap_cr": st.market_cap_cr,
            "market_cap_tier": st.market_cap_tier,
            "sector_template": st.sector_template,
            "discovery_tags": st.discovery_tags,
            "current_price": st.current_price,
            "day_change_pct": st.day_change_pct,
            "fundamental_score": st.fundamental_score,
            "technical_score": st.technical_score,
            "sentiment_score": st.sentiment_score,
            "overall_quality_score": st.overall_quality_score,
            "data_status": st.data_status,
        }
        for st in stocks
    ]


@router.get("/stocks/{symbol}")
def get_stock_research(symbol: str, horizon_group: str = Query(default="MEDIUM"), db: Session = Depends(get_db)):
    st = db.query(Stock).filter(Stock.symbol == symbol.upper()).first()
    if not st:
        raise HTTPException(status_code=404, detail="Stock not found")
    sec = db.query(Sector).filter(Sector.id == st.sector_id).first()
    bars = (
        db.query(PriceBar)
        .filter(PriceBar.stock_id == st.id)
        .order_by(PriceBar.bar_date.asc())
        .all()
    )
    fundamentals = (
        db.query(FundamentalRecord)
        .filter(FundamentalRecord.stock_id == st.id)
        .order_by(FundamentalRecord.id.asc())
        .all()
    )
    h_grp = horizon_group.upper() if horizon_group.upper() in ("SHORT", "MEDIUM", "LONG") else "MEDIUM"
    tech = (
        db.query(TechnicalSnapshot)
        .filter(TechnicalSnapshot.stock_id == st.id, TechnicalSnapshot.horizon_group == h_grp)
        .first()
    )
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.stock_id == st.id, Recommendation.is_paper.is_(False))
        .order_by(Recommendation.created_at.desc())
        .all()
    )
    peers = (
        db.query(Stock)
        .filter(Stock.sector_id == st.sector_id, Stock.id != st.id)
        .order_by(Stock.overall_quality_score.desc())
        .all()
    )
    news = [
        n for n in db.query(NewsItem).order_by(NewsItem.published_at.desc()).all()
        if st.symbol in (n.affected_symbols or []) or (sec and sec.name in (n.affected_sectors or []))
    ][:8]

    return {
        "stock": {
            "id": st.id, "symbol": st.symbol, "exchange": st.exchange, "isin": st.isin,
            "name": st.name, "sub_sector": st.sub_sector,
            "sector_name": sec.name if sec else "", "sector_slug": sec.slug if sec else "",
            "sector_score": sec.composite_score if sec else 50.0,
            "sector_rating": sec.sector_rating if sec else "NEUTRAL",
            "market_cap_cr": st.market_cap_cr, "market_cap_tier": st.market_cap_tier,
            "sector_template": st.sector_template, "discovery_tags": st.discovery_tags,
            "current_price": st.current_price, "prev_close": st.prev_close,
            "day_change_pct": st.day_change_pct, "week_52_high": st.week_52_high,
            "week_52_low": st.week_52_low, "volume": st.volume, "avg_volume_20d": st.avg_volume_20d,
            "delivery_pct": st.delivery_pct, "beta": st.beta,
            "business_summary": st.business_summary, "competitive_moat": st.competitive_moat,
            "management_quality_score": st.management_quality_score,
            "governance_score": st.governance_score, "sustainability_score": st.sustainability_score,
            "key_catalysts": st.key_catalysts, "key_risks": st.key_risks,
            "fundamental_score": st.fundamental_score, "technical_score": st.technical_score,
            "sentiment_score": st.sentiment_score, "overall_quality_score": st.overall_quality_score,
            "source": st.source, "data_status": st.data_status, "quality_status": st.quality_status,
            "updated_at": st.updated_at.isoformat(),
        },
        "price_bars": [
            {
                "date": b.bar_date.isoformat(), "open": b.open, "high": b.high,
                "low": b.low, "close": b.close, "volume": b.volume, "delivery_pct": b.delivery_pct,
                "benchmark_close": b.benchmark_close,
            }
            for b in bars[-140:]
        ],
        "fundamentals_history": [
            {
                "period": f.period, "is_latest": f.is_latest, "sector_template": f.sector_template,
                "revenue_cr": f.revenue_cr, "revenue_growth_yoy": f.revenue_growth_yoy,
                "ebitda_cr": f.ebitda_cr, "ebitda_margin_pct": f.ebitda_margin_pct,
                "operating_margin_pct": f.operating_margin_pct, "net_profit_cr": f.net_profit_cr,
                "eps": f.eps, "eps_growth_yoy": f.eps_growth_yoy,
                "roe_pct": f.roe_pct, "roce_pct": f.roce_pct,
                "debt_to_equity": f.debt_to_equity, "interest_coverage": f.interest_coverage,
                "ocf_cr": f.ocf_cr, "fcf_cr": f.fcf_cr,
                "working_capital_days": f.working_capital_days, "current_ratio": f.current_ratio,
                "sector_specific_metrics": f.sector_specific_metrics,
                "promoter_holding_pct": f.promoter_holding_pct, "promoter_pledge_pct": f.promoter_pledge_pct,
                "fii_holding_pct": f.fii_holding_pct, "dii_holding_pct": f.dii_holding_pct,
                "pe_ratio": f.pe_ratio, "forward_pe": f.forward_pe, "pb_ratio": f.pb_ratio,
                "peg_ratio": f.peg_ratio, "ev_ebitda": f.ev_ebitda,
                "dividend_yield_pct": f.dividend_yield_pct, "price_to_sales": f.price_to_sales,
                "peer_median_pe": f.peer_median_pe, "hist_5y_avg_pe": f.hist_5y_avg_pe,
                "quality_flags": f.quality_flags, "fundamental_score": f.fundamental_score,
                "valuation_label": f.valuation_label,
            }
            for f in fundamentals
        ],
        "technicals": {
            "horizon_group": tech.horizon_group,
            "as_of_date": tech.as_of_date.isoformat(),
            "indicators": tech.indicators,
            "signals": tech.signals,
            "patterns": tech.patterns,
            "support_levels": tech.support_levels,
            "resistance_levels": tech.resistance_levels,
            "trend_direction": tech.trend_direction,
            "setup_type": tech.setup_type,
            "technical_score": tech.technical_score,
        } if tech else None,
        "recommendations": [_serialize_rec(r) for r in recs],
        "peers": [
            {
                "symbol": p.symbol, "name": p.name, "current_price": p.current_price,
                "fundamental_score": p.fundamental_score, "technical_score": p.technical_score,
                "overall_quality_score": p.overall_quality_score, "market_cap_cr": p.market_cap_cr,
            }
            for p in peers
        ],
        "news": [
            {
                "id": n.id, "title": n.title, "summary": n.summary, "category": n.category,
                "sentiment": n.sentiment, "impact_level": n.impact_level, "is_confirmed": n.is_confirmed,
                "source": n.source, "published_at": n.published_at.isoformat(),
            }
            for n in news
        ],
    }


# ---------------------------------------------------------------------------
# Engine 4: Stock Recommendations & Immutable Event History
# ---------------------------------------------------------------------------

@router.get("/recommendations")
def list_recommendations(
    horizon: Optional[str] = Query(default=None),
    classification: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    include_paper: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(Recommendation)
    if not include_paper:
        query = query.filter(Recommendation.is_paper.is_(False))
    if horizon and horizon != "ALL":
        query = query.filter(Recommendation.horizon == horizon.upper())
    if classification and classification != "ALL":
        query = query.filter(Recommendation.classification == classification.upper())
    if status and status != "ALL":
        query = query.filter(Recommendation.status == status.upper())
    recs = query.order_by(Recommendation.created_at.desc()).all()

    manual = get_manual_portfolio_summary(db)
    us = db.query(UserSettings).first()
    cap = us.capital_inr if us else 1_000_000.0
    max_risk = us.max_risk_per_trade_pct if us else 1.5
    max_sec = us.max_sector_exposure_pct if us else 25.0

    results = []
    for r in recs:
        conc = evaluate_sector_concentration(r.sector_name, manual["sector_weights_pct"], max_sec)
        sizing = calculate_position_size(cap, max_risk, r.current_price, r.stop_loss)
        results.append(_serialize_rec(r, concentration=conc, sizing=sizing))
    return {"horizons": list(HORIZON_CONFIG.keys()), "recommendations": results}


@router.post("/recommendations/generate")
def create_recommendation(payload: GenerateRecRequest, db: Session = Depends(get_db)):
    st = db.query(Stock).filter(Stock.symbol == payload.symbol.upper()).first()
    if not st:
        raise HTTPException(status_code=404, detail=f"Stock '{payload.symbol}' not found in NSE universe")
    rec = generate_recommendation_for_stock(db, st, horizon=payload.horizon, is_paper=payload.is_paper, record_db=True)
    return _serialize_rec(rec)


@router.get("/recommendations/{rec_id}/events")
def get_recommendation_events(rec_id: int, db: Session = Depends(get_db)):
    events = (
        db.query(RecommendationEvent)
        .filter(RecommendationEvent.recommendation_id == rec_id)
        .order_by(RecommendationEvent.created_at.desc())
        .all()
    )
    return [
        {
            "id": e.id, "event_type": e.event_type,
            "previous_classification": e.previous_classification,
            "new_classification": e.new_classification,
            "previous_status": e.previous_status, "new_status": e.new_status,
            "market_price": e.market_price, "reasoning": e.reasoning,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]


@router.post("/risk/position-size")
def compute_sizing(payload: PositionSizeRequest, db: Session = Depends(get_db)):
    us = db.query(UserSettings).first()
    cap = us.capital_inr if us else 1_000_000.0
    max_risk = us.max_risk_per_trade_pct if us else 1.5
    return calculate_position_size(cap, max_risk, payload.entry_price, payload.stop_loss, payload.max_allocation_pct)


# ---------------------------------------------------------------------------
# Engine 5: MY STOCKS (Strictly Manual User Entry — NO Broker Integration)
# ---------------------------------------------------------------------------

@router.get("/my-stocks")
def get_my_stocks(db: Session = Depends(get_db)):
    return get_manual_portfolio_summary(db)


@router.post("/my-stocks/lots")
def add_manual_lot(payload: ManualLotCreate, db: Session = Depends(get_db)):
    sym = payload.symbol.upper().strip()
    stock = db.query(Stock).filter(Stock.symbol == sym).first()
    lot = UserHoldingLot(
        stock_id=stock.id if stock else None,
        stock_name=payload.stock_name.strip() or (stock.name if stock else sym),
        symbol=sym,
        purchase_date=payload.purchase_date,
        purchase_price=payload.purchase_price,
        quantity=payload.quantity,
        remaining_quantity=payload.quantity,
        investment_horizon=payload.investment_horizon,
        notes=payload.notes,
        is_manual_entry=True,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    evaluate_manual_holding(db, sym)
    return {"id": lot.id, "symbol": sym, "status": "MANUALLY_RECORDED", "summary": get_manual_portfolio_summary(db)}


@router.post("/my-stocks/lots/{lot_id}/exits")
def record_manual_exit(lot_id: int, payload: ManualExitCreate, db: Session = Depends(get_db)):
    try:
        ex = add_manual_exit(db, lot_id, payload.exit_date, payload.exit_price, payload.quantity, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"exit_id": ex.id, "realised_pnl": ex.realised_pnl, "summary": get_manual_portfolio_summary(db)}


@router.delete("/my-stocks/lots/{lot_id}")
def delete_manual_lot(lot_id: int, db: Session = Depends(get_db)):
    lot = db.query(UserHoldingLot).filter(UserHoldingLot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Lot not found")
    db.delete(lot)
    db.commit()
    return {"deleted": True, "summary": get_manual_portfolio_summary(db)}


@router.post("/my-stocks/evaluate")
def evaluate_all_my_stocks(db: Session = Depends(get_db)):
    summary = get_manual_portfolio_summary(db)
    evaluated = []
    for h in summary["holdings"]:
        if h["remaining_quantity"] > 0:
            ev = evaluate_manual_holding(db, h["symbol"])
            if ev:
                evaluated.append(ev.symbol)
    return {"evaluated": evaluated, "summary": get_manual_portfolio_summary(db)}


# ---------------------------------------------------------------------------
# Watchlist, Alerts, Briefings & Monitoring Sweep
# ---------------------------------------------------------------------------

@router.get("/watchlist")
def get_watchlist(db: Session = Depends(get_db)):
    items = db.query(WatchlistItem).order_by(WatchlistItem.added_at.desc()).all()
    out = []
    for w in items:
        st = db.query(Stock).filter(Stock.symbol == w.symbol).first()
        sec = db.query(Sector).filter(Sector.id == st.sector_id).first() if st else None
        gap = None
        if st and w.target_entry_price:
            gap = round(((st.current_price - w.target_entry_price) / st.current_price) * 100.0, 2)
        out.append({
            "id": w.id, "symbol": w.symbol,
            "name": st.name if st else w.symbol,
            "sector_name": sec.name if sec else "",
            "current_price": st.current_price if st else 0.0,
            "day_change_pct": st.day_change_pct if st else 0.0,
            "target_entry_price": w.target_entry_price,
            "distance_to_entry_pct": gap,
            "horizon": w.horizon,
            "notes": w.notes,
            "fundamental_score": st.fundamental_score if st else None,
            "technical_score": st.technical_score if st else None,
            "added_at": w.added_at.isoformat(),
        })
    return out


@router.post("/watchlist")
def add_watchlist_item(payload: WatchlistCreate, db: Session = Depends(get_db)):
    sym = payload.symbol.upper().strip()
    existing = db.query(WatchlistItem).filter(WatchlistItem.symbol == sym).first()
    if existing:
        existing.target_entry_price = payload.target_entry_price
        existing.horizon = payload.horizon
        existing.notes = payload.notes
        db.commit()
        return {"id": existing.id, "symbol": sym, "updated": True}
    st = db.query(Stock).filter(Stock.symbol == sym).first()
    w = WatchlistItem(symbol=sym, stock_id=st.id if st else None, target_entry_price=payload.target_entry_price, horizon=payload.horizon, notes=payload.notes)
    db.add(w)
    db.commit()
    db.refresh(w)
    return {"id": w.id, "symbol": sym, "created": True}


@router.delete("/watchlist/{item_id}")
def delete_watchlist_item(item_id: int, db: Session = Depends(get_db)):
    w = db.query(WatchlistItem).filter(WatchlistItem.id == item_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(w)
    db.commit()
    return {"deleted": True}


@router.get("/alerts")
def list_alerts(db: Session = Depends(get_db)):
    alerts = db.query(AlertItem).order_by(AlertItem.created_at.desc()).all()
    briefings = db.query(DailyBriefing).order_by(DailyBriefing.generated_at.desc()).limit(6).all()
    return {
        "alerts": [
            {
                "id": a.id, "category": a.category, "severity": a.severity,
                "title": a.title, "message": a.message, "symbol": a.symbol,
                "sector_name": a.sector_name, "is_read": a.is_read,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ],
        "briefings": [
            {
                "id": b.id, "briefing_type": b.briefing_type,
                "briefing_date": b.briefing_date.isoformat(),
                "headline": b.headline, "sections": b.sections,
                "generated_at": b.generated_at.isoformat(),
            }
            for b in briefings
        ],
    }


@router.post("/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    a = db.query(AlertItem).filter(AlertItem.id == alert_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found")
    a.is_read = True
    db.commit()
    return {"id": alert_id, "is_read": True}


@router.post("/alerts/mark-all-read")
def mark_all_alerts_read(db: Session = Depends(get_db)):
    db.query(AlertItem).update({AlertItem.is_read: True})
    db.commit()
    return {"status": "ok"}


@router.post("/monitoring/run")
def trigger_monitoring_sweep(db: Session = Depends(get_db)):
    return run_monitoring_cycle(db)


@router.post("/briefings/{briefing_type}")
def regenerate_briefing(briefing_type: str, db: Session = Depends(get_db)):
    b = generate_daily_briefing(db, briefing_type)
    return {
        "id": b.id, "briefing_type": b.briefing_type,
        "briefing_date": b.briefing_date.isoformat(),
        "headline": b.headline, "sections": b.sections,
        "generated_at": b.generated_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# Engine 6: Analytics, Backtesting & AI Chat
# ---------------------------------------------------------------------------

@router.get("/analytics")
def get_analytics(db: Session = Depends(get_db)):
    return get_full_analytics(db)


@router.get("/backtests")
def list_backtests(db: Session = Depends(get_db)):
    runs = db.query(BacktestRun).order_by(BacktestRun.created_at.desc()).all()
    return [
        {
            "id": b.id, "name": b.name, "strategy": b.strategy, "horizon": b.horizon,
            "sector_filter": b.sector_filter, "initial_capital": b.initial_capital,
            "final_capital": b.final_capital, "total_return_pct": b.total_return_pct,
            "win_rate_pct": b.win_rate_pct, "profit_factor": b.profit_factor,
            "max_drawdown_pct": b.max_drawdown_pct, "avg_holding_days": b.avg_holding_days,
            "sharpe_estimate": b.sharpe_estimate, "total_trades": b.total_trades,
            "total_costs_inr": b.total_costs_inr, "params": b.params,
            "equity_curve": b.equity_curve, "trades_sample": b.trades_sample,
            "is_paper": b.is_paper, "created_at": b.created_at.isoformat(),
        }
        for b in runs
    ]


@router.post("/backtests/run")
def execute_backtest(payload: BacktestRequest, db: Session = Depends(get_db)):
    b = run_backtest(
        db,
        name=payload.name,
        strategy=payload.strategy,
        horizon=payload.horizon,
        sector_filter=payload.sector_filter,
        initial_capital=payload.initial_capital,
        stop_loss_pct=payload.stop_loss_pct,
        target_pct=payload.target_pct,
        slippage_bps=payload.slippage_bps,
    )
    return {
        "id": b.id, "name": b.name, "strategy": b.strategy, "horizon": b.horizon,
        "sector_filter": b.sector_filter, "initial_capital": b.initial_capital,
        "final_capital": b.final_capital, "total_return_pct": b.total_return_pct,
        "win_rate_pct": b.win_rate_pct, "profit_factor": b.profit_factor,
        "max_drawdown_pct": b.max_drawdown_pct, "avg_holding_days": b.avg_holding_days,
        "sharpe_estimate": b.sharpe_estimate, "total_trades": b.total_trades,
        "total_costs_inr": b.total_costs_inr, "params": b.params,
        "equity_curve": b.equity_curve, "trades_sample": b.trades_sample,
        "is_paper": b.is_paper, "created_at": b.created_at.isoformat(),
    }


@router.get("/chat/history")
def get_chat_history(session_id: str = "default", db: Session = Depends(get_db)):
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return [
        {"id": m.id, "role": m.role, "content": m.content, "citations": m.citations, "created_at": m.created_at.isoformat()}
        for m in msgs
    ]


@router.post("/chat")
async def post_chat(payload: ChatRequest, db: Session = Depends(get_db)):
    return await answer_chat_query(db, payload.query, session_id=payload.session_id)


# ---------------------------------------------------------------------------
# Settings, Data Sources & Security Boundary Audit
# ---------------------------------------------------------------------------

@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    us = db.query(UserSettings).first()
    sources = db.query(DataSource).all()
    return {
        "preferences": {
            "capital_inr": us.capital_inr if us else 1_000_000.0,
            "max_risk_per_trade_pct": us.max_risk_per_trade_pct if us else 1.5,
            "max_sector_exposure_pct": us.max_sector_exposure_pct if us else 25.0,
            "default_horizon": us.default_horizon if us else "90D",
            "risk_profile": us.risk_profile if us else "MODERATE",
            "theme_mode": us.theme_mode if us else "dark",
            "alert_min_severity": us.alert_min_severity if us else "MEDIUM",
        },
        "data_sources": [
            {
                "code": s.code, "name": s.name, "domain": s.domain, "provider_type": s.provider_type,
                "status": s.status, "data_freshness": s.data_freshness, "quality_score": s.quality_score,
                "last_synced_at": s.last_synced_at.isoformat(), "notes": s.notes,
                "is_broker_execution": False,
            }
            for s in sources
        ],
        "security_boundary": {
            "advisory_only": True,
            "broker_integration_enabled": False,
            "trade_execution_enabled": False,
            "broker_credentials_stored": False,
            "automatic_purchase_assumptions": False,
            "llm_configured": bool(settings.llm_api_key),
            "database_engine": "SQLite (PostgreSQL/TimescaleDB-ready schema)" if settings.database_url.startswith("sqlite") else "PostgreSQL",
            "compliance_note": "For personal investment research only. Review applicable SEBI regulations and exchange data licensing before commercial or public deployment.",
        },
    }


@router.put("/settings")
def update_settings(payload: UserSettingsUpdate, db: Session = Depends(get_db)):
    us = db.query(UserSettings).first()
    if not us:
        us = UserSettings()
        db.add(us)
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(us, field, val)
    db.commit()
    return {"status": "updated"}
