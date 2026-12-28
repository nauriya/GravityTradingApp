"""Complete relational schema for all six intelligence engines (PostgreSQL/TimescaleDB-ready)."""
from __future__ import annotations

from datetime import datetime, date, timezone

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Provenance & User Configuration (NO broker credentials ever stored)
# ---------------------------------------------------------------------------

class DataSource(Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(140))
    domain: Mapped[str] = mapped_column(String(48))  # MARKET | FUNDAMENTALS | MACRO | NEWS | GEOPOLITICAL
    provider_type: Mapped[str] = mapped_column(String(48))  # BASELINE | PUBLIC_API | LICENSED_FEED
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE")  # ACTIVE | DEGRADED | PLANNED
    data_freshness: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")  # LIVE | DELAYED | DEMO_BASELINE
    quality_score: Mapped[float] = mapped_column(Float, default=95.0)
    last_synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    notes: Mapped[str] = mapped_column(Text, default="")
    is_broker_execution: Mapped[bool] = mapped_column(Boolean, default=False)  # Always False


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    capital_inr: Mapped[float] = mapped_column(Float, default=1_000_000.0)
    max_risk_per_trade_pct: Mapped[float] = mapped_column(Float, default=1.5)
    max_sector_exposure_pct: Mapped[float] = mapped_column(Float, default=25.0)
    default_horizon: Mapped[str] = mapped_column(String(24), default="90D")
    risk_profile: Mapped[str] = mapped_column(String(24), default="MODERATE")  # CONSERVATIVE | MODERATE | AGGRESSIVE
    theme_mode: Mapped[str] = mapped_column(String(16), default="dark")
    alert_min_severity: Mapped[str] = mapped_column(String(16), default="MEDIUM")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SectorWeightProfile(Base):
    __tablename__ = "sector_weight_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    horizon: Mapped[str] = mapped_column(String(24), unique=True, index=True)  # DEFAULT | SHORT_TERM | MEDIUM_TERM | LONG_TERM
    macro_outlook: Mapped[float] = mapped_column(Float, default=15.0)
    gov_policy: Mapped[float] = mapped_column(Float, default=15.0)
    global_geo: Mapped[float] = mapped_column(Float, default=15.0)
    industry_growth: Mapped[float] = mapped_column(Float, default=15.0)
    tech_innovation: Mapped[float] = mapped_column(Float, default=10.0)
    sustainability: Mapped[float] = mapped_column(Float, default=10.0)
    financial_strength: Mapped[float] = mapped_column(Float, default=10.0)
    momentum_valuation: Mapped[float] = mapped_column(Float, default=10.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# ---------------------------------------------------------------------------
# Engine 1: Global & Domestic Macroeconomic + Geopolitical Intelligence
# ---------------------------------------------------------------------------

class MacroIndicator(Base):
    __tablename__ = "macro_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(140))
    region: Mapped[str] = mapped_column(String(32), index=True)  # GLOBAL | INDIA
    category: Mapped[str] = mapped_column(String(64))  # MONETARY | INFLATION | GROWTH | COMMODITIES | FLOWS | FX | FISCAL
    value: Mapped[float] = mapped_column(Float)
    previous_value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(32))
    trend: Mapped[str] = mapped_column(String(24))  # IMPROVING | STABLE | DETERIORATING | RISING | FALLING
    equity_impact: Mapped[str] = mapped_column(String(24))  # POSITIVE | NEUTRAL | NEGATIVE | MIXED
    commentary: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(120))
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GeopoliticalEvent(Base):
    __tablename__ = "geopolitical_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(96), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(220))
    epistemic_status: Mapped[str] = mapped_column(String(32))  # CONFIRMED | EMERGING_RISK | SPECULATIVE
    severity: Mapped[str] = mapped_column(String(24))  # HIGH | MEDIUM | LOW
    what_happened: Mapped[str] = mapped_column(Text)
    affected_regions: Mapped[list] = mapped_column(JSON, default=list)
    affected_industries: Mapped[list] = mapped_column(JSON, default=list)
    beneficiary_sectors: Mapped[list] = mapped_column(JSON, default=list)
    at_risk_sectors: Mapped[list] = mapped_column(JSON, default=list)
    short_term_impact: Mapped[str] = mapped_column(Text)
    long_term_impact: Mapped[str] = mapped_column(Text)
    affected_companies: Mapped[list] = mapped_column(JSON, default=list)
    economic_assessment: Mapped[str] = mapped_column(Text)
    net_india_bias: Mapped[str] = mapped_column(String(24), default="MIXED")  # POSITIVE | NEGATIVE | MIXED | NEUTRAL
    source: Mapped[str] = mapped_column(String(120))
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ---------------------------------------------------------------------------
# Engine 2: Sector Intelligence & Recommendations
# ---------------------------------------------------------------------------

class Sector(Base):
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    parent_group: Mapped[str] = mapped_column(String(80), index=True)
    benchmark_index: Mapped[str] = mapped_column(String(64), default="NIFTY 500")
    is_emerging: Mapped[bool] = mapped_column(Boolean, default=False)
    is_cyclical: Mapped[bool] = mapped_column(Boolean, default=False)
    is_defensive: Mapped[bool] = mapped_column(Boolean, default=False)
    market_size_note: Mapped[str] = mapped_column(String(200), default="")
    description: Mapped[str] = mapped_column(Text, default="")

    # Raw 8-factor pillar scores (0-100) updated by Sector Intelligence Engine
    macro_score: Mapped[float] = mapped_column(Float, default=50.0)
    gov_policy_score: Mapped[float] = mapped_column(Float, default=50.0)
    global_geo_score: Mapped[float] = mapped_column(Float, default=50.0)
    industry_growth_score: Mapped[float] = mapped_column(Float, default=50.0)
    tech_innovation_score: Mapped[float] = mapped_column(Float, default=50.0)
    sustainability_score: Mapped[float] = mapped_column(Float, default=50.0)
    financial_strength_score: Mapped[float] = mapped_column(Float, default=50.0)
    momentum_valuation_score: Mapped[float] = mapped_column(Float, default=50.0)

    # Market & rotation metrics
    perf_1w_pct: Mapped[float] = mapped_column(Float, default=0.0)
    perf_1m_pct: Mapped[float] = mapped_column(Float, default=0.0)
    perf_3m_pct: Mapped[float] = mapped_column(Float, default=0.0)
    perf_1y_pct: Mapped[float] = mapped_column(Float, default=0.0)
    relative_strength_vs_nifty: Mapped[float] = mapped_column(Float, default=1.0)
    fii_flow_bias: Mapped[str] = mapped_column(String(32), default="NEUTRAL")  # ACCUMULATION | NEUTRAL | DISTRIBUTION
    dii_flow_bias: Mapped[str] = mapped_column(String(32), default="NEUTRAL")
    volume_ratio_20d: Mapped[float] = mapped_column(Float, default=1.0)
    rotation_phase: Mapped[str] = mapped_column(String(32), default="LEADING")  # LEADING | IMPROVING | WEAKENING | LAGGING
    valuation_pe: Mapped[float] = mapped_column(Float, default=22.0)
    valuation_hist_avg_pe: Mapped[float] = mapped_column(Float, default=20.0)
    valuation_assessment: Mapped[str] = mapped_column(String(32), default="FAIR")  # UNDERVALUED | FAIR | STRETCHED | EXPENSIVE

    # Qualitative intelligence for the 18-field sector recommendation
    short_term_outlook: Mapped[str] = mapped_column(String(240), default="")
    medium_term_outlook: Mapped[str] = mapped_column(String(240), default="")
    long_term_outlook: Mapped[str] = mapped_column(String(240), default="")
    key_drivers: Mapped[list] = mapped_column(JSON, default=list)
    major_risks: Mapped[list] = mapped_column(JSON, default=list)
    geopolitical_impact: Mapped[str] = mapped_column(Text, default="")
    policy_impact: Mapped[str] = mapped_column(Text, default="")
    sustainability_outlook: Mapped[str] = mapped_column(Text, default="")
    recommended_horizon: Mapped[str] = mapped_column(String(32), default="1Y")
    upgrade_conditions: Mapped[list] = mapped_column(JSON, default=list)
    invalidation_conditions: Mapped[list] = mapped_column(JSON, default=list)
    esg_risk_level: Mapped[str] = mapped_column(String(24), default="LOW")  # LOW | MODERATE | HIGH

    # Cached composite default score & rating (recomputed whenever weights change)
    composite_score: Mapped[float] = mapped_column(Float, default=50.0)
    attractiveness_class: Mapped[str] = mapped_column(String(32), default="Neutral")
    sector_rating: Mapped[str] = mapped_column(String(32), default="NEUTRAL")  # STRONG OVERWEIGHT..AVOID
    reasoning: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(120), default="Gravity Sector Engine Baseline")
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    stocks: Mapped[list["Stock"]] = relationship(back_populates="sector")


class SectorScoreHistory(Base):
    __tablename__ = "sector_score_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectors.id", ondelete="CASCADE"), index=True)
    recorded_date: Mapped[date] = mapped_column(Date, index=True)
    horizon: Mapped[str] = mapped_column(String(24), default="DEFAULT")
    composite_score: Mapped[float] = mapped_column(Float)
    sector_rating: Mapped[str] = mapped_column(String(32))
    perf_1m_pct: Mapped[float] = mapped_column(Float, default=0.0)
    relative_strength: Mapped[float] = mapped_column(Float, default=1.0)


# ---------------------------------------------------------------------------
# Engine 3: Equities, Time-Series OHLCV, Fundamentals, Technicals & News
# ---------------------------------------------------------------------------

class Stock(Base):
    __tablename__ = "stocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    exchange: Mapped[str] = mapped_column(String(12), default="NSE")  # NSE | BSE
    market: Mapped[str] = mapped_column(String(24), default="INDIA")  # Extensible for US/EU/GLOBAL
    isin: Mapped[str] = mapped_column(String(24), default="")
    name: Mapped[str] = mapped_column(String(160))
    sector_id: Mapped[int] = mapped_column(ForeignKey("sectors.id"), index=True)
    sub_sector: Mapped[str] = mapped_column(String(100), default="")
    market_cap_cr: Mapped[float] = mapped_column(Float, default=0.0)
    market_cap_tier: Mapped[str] = mapped_column(String(24), default="LARGE")  # LARGE | MID | SMALL
    discovery_tags: Mapped[list] = mapped_column(JSON, default=list)  # LEADER | EMERGING_LEADER | UNDERVALUED | POLICY_BENEFICIARY | MOMENTUM | STRUCTURAL_GROWTH
    sector_template: Mapped[str] = mapped_column(String(32), default="GENERAL")  # BANK | INSURANCE | IT | UTILITY | PHARMA | GENERAL

    current_price: Mapped[float] = mapped_column(Float, default=0.0)
    prev_close: Mapped[float] = mapped_column(Float, default=0.0)
    day_change_pct: Mapped[float] = mapped_column(Float, default=0.0)
    week_52_high: Mapped[float] = mapped_column(Float, default=0.0)
    week_52_low: Mapped[float] = mapped_column(Float, default=0.0)
    volume: Mapped[int] = mapped_column(Integer, default=0)
    avg_volume_20d: Mapped[int] = mapped_column(Integer, default=0)
    delivery_pct: Mapped[float] = mapped_column(Float, default=0.0)
    beta: Mapped[float] = mapped_column(Float, default=1.0)

    # Qualitative profile
    business_summary: Mapped[str] = mapped_column(Text, default="")
    competitive_moat: Mapped[str] = mapped_column(Text, default="")
    management_quality_score: Mapped[float] = mapped_column(Float, default=75.0)
    governance_score: Mapped[float] = mapped_column(Float, default=80.0)
    sustainability_score: Mapped[float] = mapped_column(Float, default=70.0)
    key_catalysts: Mapped[list] = mapped_column(JSON, default=list)
    key_risks: Mapped[list] = mapped_column(JSON, default=list)

    # Cached latest scores
    fundamental_score: Mapped[float] = mapped_column(Float, default=50.0)
    technical_score: Mapped[float] = mapped_column(Float, default=50.0)
    sentiment_score: Mapped[float] = mapped_column(Float, default=50.0)
    overall_quality_score: Mapped[float] = mapped_column(Float, default=50.0)

    source: Mapped[str] = mapped_column(String(120), default="Gravity NSE Baseline Engine")
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    quality_status: Mapped[str] = mapped_column(String(24), default="VERIFIED_BASELINE")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    sector: Mapped["Sector"] = relationship(back_populates="stocks")
    price_bars: Mapped[list["PriceBar"]] = relationship(back_populates="stock", cascade="all, delete-orphan")
    fundamentals: Mapped[list["FundamentalRecord"]] = relationship(back_populates="stock", cascade="all, delete-orphan")
    technicals: Mapped[list["TechnicalSnapshot"]] = relationship(back_populates="stock", cascade="all, delete-orphan")


class PriceBar(Base):
    """TimescaleDB hypertable target in PostgreSQL production deployments."""
    __tablename__ = "price_bars"
    __table_args__ = (
        UniqueConstraint("stock_id", "bar_date", name="uq_price_bars_stock_date"),
        Index("ix_price_bars_stock_date", "stock_id", "bar_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"))
    bar_date: Mapped[date] = mapped_column(Date)
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[int] = mapped_column(Integer)
    delivery_pct: Mapped[float] = mapped_column(Float, default=50.0)
    benchmark_close: Mapped[float] = mapped_column(Float, default=24000.0)

    stock: Mapped["Stock"] = relationship(back_populates="price_bars")


class FundamentalRecord(Base):
    """Stores last 4-8 quarters + annual valuation & quality metrics."""
    __tablename__ = "fundamentals"
    __table_args__ = (
        UniqueConstraint("stock_id", "period", name="uq_fundamentals_stock_period"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"), index=True)
    period: Mapped[str] = mapped_column(String(24))  # e.g., Q2FY27, Q1FY27, FY26
    period_type: Mapped[str] = mapped_column(String(16), default="QUARTERLY")  # QUARTERLY | ANNUAL
    is_latest: Mapped[bool] = mapped_column(Boolean, default=False)
    sector_template: Mapped[str] = mapped_column(String(32), default="GENERAL")

    # Core profitability & growth
    revenue_cr: Mapped[float] = mapped_column(Float, default=0.0)
    revenue_growth_yoy: Mapped[float] = mapped_column(Float, default=0.0)
    ebitda_cr: Mapped[float] = mapped_column(Float, default=0.0)
    ebitda_margin_pct: Mapped[float] = mapped_column(Float, default=0.0)
    operating_margin_pct: Mapped[float] = mapped_column(Float, default=0.0)
    net_profit_cr: Mapped[float] = mapped_column(Float, default=0.0)
    eps: Mapped[float] = mapped_column(Float, default=0.0)
    eps_growth_yoy: Mapped[float] = mapped_column(Float, default=0.0)

    # Returns & balance sheet
    roe_pct: Mapped[float] = mapped_column(Float, default=0.0)
    roce_pct: Mapped[float] = mapped_column(Float, default=0.0)
    debt_to_equity: Mapped[float] = mapped_column(Float, default=0.0)
    interest_coverage: Mapped[float] = mapped_column(Float, default=0.0)
    ocf_cr: Mapped[float] = mapped_column(Float, default=0.0)
    fcf_cr: Mapped[float] = mapped_column(Float, default=0.0)
    working_capital_days: Mapped[float] = mapped_column(Float, default=0.0)
    current_ratio: Mapped[float] = mapped_column(Float, default=1.5)

    # Sector-specific extras (e.g., NIM/GNPA/CAR for banks; Solvency/VNB for insurance; PLF for utilities)
    sector_specific_metrics: Mapped[dict] = mapped_column(JSON, default=dict)

    # Ownership & governance
    promoter_holding_pct: Mapped[float] = mapped_column(Float, default=50.0)
    promoter_pledge_pct: Mapped[float] = mapped_column(Float, default=0.0)
    fii_holding_pct: Mapped[float] = mapped_column(Float, default=20.0)
    dii_holding_pct: Mapped[float] = mapped_column(Float, default=15.0)

    # Valuation
    pe_ratio: Mapped[float] = mapped_column(Float, default=20.0)
    forward_pe: Mapped[float] = mapped_column(Float, default=18.0)
    pb_ratio: Mapped[float] = mapped_column(Float, default=3.0)
    peg_ratio: Mapped[float] = mapped_column(Float, default=1.2)
    ev_ebitda: Mapped[float] = mapped_column(Float, default=12.0)
    dividend_yield_pct: Mapped[float] = mapped_column(Float, default=1.0)
    price_to_sales: Mapped[float] = mapped_column(Float, default=3.0)
    peer_median_pe: Mapped[float] = mapped_column(Float, default=22.0)
    hist_5y_avg_pe: Mapped[float] = mapped_column(Float, default=22.0)

    # Quality flags & composite score
    quality_flags: Mapped[list] = mapped_column(JSON, default=list)
    fundamental_score: Mapped[float] = mapped_column(Float, default=50.0)
    valuation_label: Mapped[str] = mapped_column(String(24), default="FAIR")
    source: Mapped[str] = mapped_column(String(120), default="Gravity Financial Filings Baseline")
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")

    stock: Mapped["Stock"] = relationship(back_populates="fundamentals")


class TechnicalSnapshot(Base):
    __tablename__ = "technical_snapshots"
    __table_args__ = (
        UniqueConstraint("stock_id", "horizon_group", name="uq_tech_stock_horizon"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"), index=True)
    horizon_group: Mapped[str] = mapped_column(String(24), default="MEDIUM")  # SHORT | MEDIUM | LONG
    as_of_date: Mapped[date] = mapped_column(Date)
    indicators: Mapped[dict] = mapped_column(JSON, default=dict)
    signals: Mapped[list] = mapped_column(JSON, default=list)
    patterns: Mapped[list] = mapped_column(JSON, default=list)
    support_levels: Mapped[list] = mapped_column(JSON, default=list)
    resistance_levels: Mapped[list] = mapped_column(JSON, default=list)
    trend_direction: Mapped[str] = mapped_column(String(24), default="NEUTRAL")  # BULLISH | BEARISH | SIDEWAYS
    setup_type: Mapped[str] = mapped_column(String(48), default="CONSOLIDATION")
    technical_score: Mapped[float] = mapped_column(Float, default=50.0)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    stock: Mapped["Stock"] = relationship(back_populates="technicals")


class NewsItem(Base):
    __tablename__ = "news_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(280))
    summary: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(48))  # RESULTS | ORDER_WIN | POLICY | M&A | GOVERNANCE | CORPORATE_ACTION | SECTOR | GEOPOLITICAL | MACRO
    sentiment: Mapped[str] = mapped_column(String(24))  # POSITIVE | NEGATIVE | NEUTRAL
    sentiment_score: Mapped[float] = mapped_column(Float, default=0.0)  # -1.0 to +1.0
    impact_level: Mapped[str] = mapped_column(String(24), default="MEDIUM")  # HIGH | MEDIUM | LOW
    is_confirmed: Mapped[bool] = mapped_column(Boolean, default=True)  # Confirmed fact vs market speculation
    source: Mapped[str] = mapped_column(String(120))
    source_url: Mapped[str] = mapped_column(String(300), default="")
    affected_sectors: Mapped[list] = mapped_column(JSON, default=list)
    affected_symbols: Mapped[list] = mapped_column(JSON, default=list)
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# ---------------------------------------------------------------------------
# Engine 4 & 6: AI Stock Recommendations & Immutable Historical Audit Ledger
# ---------------------------------------------------------------------------

class Recommendation(Base):
    """Contains all 24 required recommendation output fields."""
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(24), index=True)
    company_name: Mapped[str] = mapped_column(String(160))
    sector_name: Mapped[str] = mapped_column(String(120))
    sub_sector: Mapped[str] = mapped_column(String(100), default="")

    # Classification & horizon (5D, 15D, 30D, 45D, 60D, 90D, 180D, 1Y, LONG_TERM)
    classification: Mapped[str] = mapped_column(String(32), index=True)  # STRONG BUY | BUY | HOLD | WATCHLIST | PARTIAL PROFIT BOOKING | SELL | AVOID
    horizon: Mapped[str] = mapped_column(String(24), index=True)
    is_paper: Mapped[bool] = mapped_column(Boolean, default=False)

    # Prices & risk parameters
    price_at_recommendation: Mapped[float] = mapped_column(Float)
    current_price: Mapped[float] = mapped_column(Float)
    entry_low: Mapped[float] = mapped_column(Float)
    entry_high: Mapped[float] = mapped_column(Float)
    target_1: Mapped[float] = mapped_column(Float)
    target_2: Mapped[float] = mapped_column(Float)
    stop_loss: Mapped[float] = mapped_column(Float)
    trailing_stop_loss: Mapped[float] = mapped_column(Float)
    expected_holding_duration: Mapped[str] = mapped_column(String(48))
    potential_upside_pct: Mapped[float] = mapped_column(Float)
    potential_downside_pct: Mapped[float] = mapped_column(Float)
    risk_reward_ratio: Mapped[float] = mapped_column(Float)
    risk_classification: Mapped[str] = mapped_column(String(24), default="MODERATE")  # LOW | MODERATE | HIGH

    # Calibrated confidence & pillar scores
    confidence_score: Mapped[float] = mapped_column(Float)  # Calibrated 0-100, NOT profit guarantee
    sector_score: Mapped[float] = mapped_column(Float)
    fundamental_score: Mapped[float] = mapped_column(Float)
    technical_score: Mapped[float] = mapped_column(Float)
    sentiment_assessment: Mapped[str] = mapped_column(String(120))

    # Explainability & monitoring
    rationale: Mapped[str] = mapped_column(Text)
    key_risks: Mapped[list] = mapped_column(JSON, default=list)
    events_to_monitor: Mapped[list] = mapped_column(JSON, default=list)
    invalidation_conditions: Mapped[list] = mapped_column(JSON, default=list)
    evidence: Mapped[list] = mapped_column(JSON, default=list)

    # Lifecycle & outcome tracking
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE | TARGET_1_HIT | TARGET_2_HIT | SL_HIT | EXPIRED | INVALIDATED | CLOSED
    return_pct: Mapped[float] = mapped_column(Float, default=0.0)
    peak_return_pct: Mapped[float] = mapped_column(Float, default=0.0)
    trough_return_pct: Mapped[float] = mapped_column(Float, default=0.0)
    next_review_date: Mapped[date] = mapped_column(Date)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Provenance
    source: Mapped[str] = mapped_column(String(120), default="Gravity AI Recommendation Engine")
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class RecommendationEvent(Base):
    """APPEND-ONLY immutable ledger recording every recommendation creation and change."""
    __tablename__ = "recommendation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(ForeignKey("recommendations.id", ondelete="RESTRICT"), index=True)
    event_type: Mapped[str] = mapped_column(String(48))  # CREATED | RATING_CHANGED | TARGET_HIT | SL_HIT | REVISED_SL | PRICE_CHECK | EXPIRED | INVALIDATED
    previous_classification: Mapped[str] = mapped_column(String(32), default="")
    new_classification: Mapped[str] = mapped_column(String(32), default="")
    previous_status: Mapped[str] = mapped_column(String(32), default="")
    new_status: Mapped[str] = mapped_column(String(32), default="")
    market_price: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# ---------------------------------------------------------------------------
# Engine 5: MY STOCKS (Strictly Manual User Entry — NO Broker Integration)
# ---------------------------------------------------------------------------

class UserHoldingLot(Base):
    __tablename__ = "user_holding_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    stock_id: Mapped[int | None] = mapped_column(ForeignKey("stocks.id"), nullable=True, index=True)
    stock_name: Mapped[str] = mapped_column(String(160))
    symbol: Mapped[str] = mapped_column(String(24), index=True)
    purchase_date: Mapped[date] = mapped_column(Date)
    purchase_price: Mapped[float] = mapped_column(Float)
    quantity: Mapped[float] = mapped_column(Float)
    remaining_quantity: Mapped[float] = mapped_column(Float)
    investment_horizon: Mapped[str] = mapped_column(String(24), default="LONG_TERM")
    notes: Mapped[str] = mapped_column(Text, default="")
    is_manual_entry: Mapped[bool] = mapped_column(Boolean, default=True)  # Always True
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    exits: Mapped[list["UserHoldingExit"]] = relationship(back_populates="lot", cascade="all, delete-orphan")


class UserHoldingExit(Base):
    __tablename__ = "user_holding_exits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("user_holding_lots.id", ondelete="CASCADE"), index=True)
    exit_date: Mapped[date] = mapped_column(Date)
    exit_price: Mapped[float] = mapped_column(Float)
    quantity: Mapped[float] = mapped_column(Float)
    realised_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    lot: Mapped["UserHoldingLot"] = relationship(back_populates="exits")


class UserHoldingEvaluation(Base):
    __tablename__ = "user_holding_evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(24), index=True)
    current_price: Mapped[float] = mapped_column(Float)
    weighted_avg_price: Mapped[float] = mapped_column(Float)
    unrealised_pnl_pct: Mapped[float] = mapped_column(Float)
    ai_action: Mapped[str] = mapped_column(String(48))  # HOLD | HOLD WITH REVISED STOP-LOSS | PARTIAL PROFIT BOOKING | SELL | REASSESS | AVOID ADDITIONAL PURCHASES
    suggested_stop_loss: Mapped[float] = mapped_column(Float)
    thesis_status: Mapped[str] = mapped_column(String(32))  # INTACT | STRENGTHENING | WATCH | WEAKENING | BROKEN
    concentration_warning: Mapped[str] = mapped_column(Text, default="")
    rationale: Mapped[str] = mapped_column(Text)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# ---------------------------------------------------------------------------
# Watchlist, Alerts, Daily Briefings & Backtesting
# ---------------------------------------------------------------------------

class WatchlistItem(Base):
    __tablename__ = "watchlist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    stock_id: Mapped[int | None] = mapped_column(ForeignKey("stocks.id"), nullable=True)
    target_entry_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    horizon: Mapped[str] = mapped_column(String(24), default="30D")
    notes: Mapped[str] = mapped_column(Text, default="")
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AlertItem(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dedup_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(48))  # SECTOR | STOCK_REC | ENTRY | TARGET | STOP_LOSS | GEOPOLITICAL | NEWS | MY_STOCKS
    severity: Mapped[str] = mapped_column(String(24), default="MEDIUM")  # HIGH | MEDIUM | LOW
    title: Mapped[str] = mapped_column(String(220))
    message: Mapped[str] = mapped_column(Text)
    symbol: Mapped[str] = mapped_column(String(24), default="")
    sector_name: Mapped[str] = mapped_column(String(120), default="")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class DailyBriefing(Base):
    __tablename__ = "daily_briefings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    briefing_type: Mapped[str] = mapped_column(String(24), index=True)  # MORNING | INTRADAY | EVENING
    briefing_date: Mapped[date] = mapped_column(Date, index=True)
    headline: Mapped[str] = mapped_column(String(240))
    sections: Mapped[dict] = mapped_column(JSON, default=dict)
    data_status: Mapped[str] = mapped_column(String(32), default="DEMO_BASELINE")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    strategy: Mapped[str] = mapped_column(String(64))  # EMA_CROSSOVER | RSI_MEAN_REVERSION | BREAKOUT_MOMENTUM | SUPERTREND_TREND
    horizon: Mapped[str] = mapped_column(String(24), default="30D")
    sector_filter: Mapped[str] = mapped_column(String(120), default="ALL")
    initial_capital: Mapped[float] = mapped_column(Float, default=1_000_000.0)
    final_capital: Mapped[float] = mapped_column(Float, default=1_000_000.0)
    total_return_pct: Mapped[float] = mapped_column(Float, default=0.0)
    win_rate_pct: Mapped[float] = mapped_column(Float, default=0.0)
    profit_factor: Mapped[float] = mapped_column(Float, default=0.0)
    max_drawdown_pct: Mapped[float] = mapped_column(Float, default=0.0)
    avg_holding_days: Mapped[float] = mapped_column(Float, default=0.0)
    sharpe_estimate: Mapped[float] = mapped_column(Float, default=0.0)
    total_trades: Mapped[int] = mapped_column(Integer, default=0)
    total_costs_inr: Mapped[float] = mapped_column(Float, default=0.0)
    params: Mapped[dict] = mapped_column(JSON, default=dict)
    equity_curve: Mapped[list] = mapped_column(JSON, default=list)
    trades_sample: Mapped[list] = mapped_column(JSON, default=list)
    is_paper: Mapped[bool] = mapped_column(Boolean, default=True)  # Always paper/hypothetical
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    role: Mapped[str] = mapped_column(String(16))  # user | assistant
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
