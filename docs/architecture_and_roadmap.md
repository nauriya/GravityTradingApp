# AI-Powered Sector & Stock Investment Intelligence Platform
## Architecture, Database Schema, Data-Source Strategy & Implementation Roadmap

> [!IMPORTANT]
> **Strict Advisory-Only Boundary**: This platform is exclusively a research, recommendation, and manual-entry monitoring system. It contains **zero** broker integrations, **zero** broker credential storage, **zero** order-execution endpoints, and **zero** automatic purchase assumptions.

---

## 1. System Architecture

The platform follows a **top-down macroeconomic-to-equity intelligence pipeline** backed by six interconnected engines sharing a single common intelligence layer and an immutable audit/history store.

```mermaid
flowchart TD
    subgraph Sources["Authorized Data Layer (Provider-Agnostic Adapters)"]
        MKT["Market Data Adapter (NSE/BSE OHLCV, Indices, Delivery Vol)"]
        FUND["Fundamentals Adapter (Quarterly/Annual Filings, Shareholding)"]
        MAC["Macro & Policy Adapter (RBI, Fed, CPI, PMI, FX, Commodities)"]
        NEWS["News & Filings Adapter (Exchange Disclosures, RSS, Geopolitics)"]
    end

    subgraph Common["Common Intelligence Layer & Persistence"]
        PROV["Provenance & Quality Guard (source, timestamp, status, freshness)"]
        DB[("PostgreSQL / TimescaleDB-ready Relational Store\n(SQLite zero-config local dev)")]
        EVENT["Immutable Recommendation & Audit Ledger"]
    end

    subgraph Engines["Six Interconnected Intelligence Engines"]
        E1["Engine 1: Global & Domestic Macro + Geopolitical"]
        E2["Engine 2: Sector Intelligence & Rotation"]
        E3["Engine 3: Stock Discovery & Screening (Fund + Tech + News)"]
        E4["Engine 4: AI Stock Recommendation Engine (9 Horizons)"]
        E5["Engine 5: Monitoring & MY STOCKS (Manual Entries Only)"]
        E6["Engine 6: Analytics, Backtesting & Self-Evaluation"]
    end

    subgraph API["FastAPI Backend (REST + WebSocket-ready)"]
        REST["Domain Routers (12 Modules) + APScheduler Jobs"]
        RISK["Risk Management & Position Sizing Guard"]
        CHAT["Context-Aware Research Chat Service"]
    end

    subgraph UI["Frontend (React + TypeScript + Vite + Vanilla CSS)"]
        DASH["12-Module Financial Intelligence Workstation\n(Dark/Light Mode, Interactive Charts, Heatmaps)"]
    end

    Sources --> PROV --> DB
    DB --> E1 --> E2 --> E3 --> E4 --> E5 --> E6
    E4 --> EVENT
    E5 --> EVENT
    E6 -->|"Out-of-sample calibrated weights"| E2
    E6 -->|"Confidence calibration"| E4
    Engines --> REST
    RISK --> E4
    RISK --> E5
    CHAT --> DB
    CHAT --> Engines
    REST --> DASH
```

### Independent Backend Services (13 Modules)

| # | Service | Responsibility |
|---|---------|----------------|
| 1 | `macro_service` | Global (Fed, ECB, DXY, US10Y, Brent, Gold, Silver, China/US PMI) and India (RBI Repo, CPI, WPI, GDP, IIP, Mfg/Svc PMI, INR, FX Reserves, FII/DII flows, Capex) macro state & regime assessment. |
| 2 | `geopolitical_service` | Structured event model capturing what happened, affected countries/industries, Indian sector beneficiaries vs at-risk sectors, short-term vs long-term impact, and epistemic status (`CONFIRMED`, `EMERGING_RISK`, `SPECULATIVE`). |
| 3 | `sector_service` | 40+ NSE/BSE sectors & sub-sectors, configurable 8-factor weighted scoring (0–100) adjustable by investment horizon, valuation guard, sector rotation tracker, and independent sector classifications (`STRONG OVERWEIGHT` to `AVOID`). |
| 4 | `screening_service` | Sector-to-stock discovery evaluating companies independently against peers (leaders, emerging leaders, undervalued, policy beneficiaries, momentum breakouts). |
| 5 | `fundamental_service` | Sector-aware fundamental scoring (Banking/NBFC vs Insurance vs Utilities vs Manufacturing/IT), 4–8 quarter trend checks, promoter pledging, cash flow quality, and valuation ranges. |
| 6 | `technical_service` | Pure quantitative indicator engine using `pandas`/`numpy`: RSI, MACD, EMA/SMA (20/50/100/200), Bollinger Bands, VWAP, Supertrend, ADX, Stochastic RSI, Fibonacci retracements, ATR, volume/delivery confirmation, support/resistance, and horizon-tuned technical scores (0–100). |
| 7 | `news_service` | Deduplicated news, exchange disclosures, quarterly results, corporate actions, sentiment classification, confidence/impact estimates, and confirmed-vs-speculative tagging. |
| 8 | `recommendation_service` | Combines Sector + Fundamental + Technical + News + Macro + Geopolitics + Risk across all 9 horizons (`5D`, `15D`, `30D`, `45D`, `60D`, `90D`, `180D`, `1Y`, `LONG_TERM`). Outputs all 24 required fields and writes immutable history records. |
| 9 | `manual_stocks_service` | Strictly manual `MY STOCKS` ledger supporting multiple purchase lots, partial manual exits, weighted average cost basis, independent HOLD/REASSESS/PARTIAL PROFIT BOOKING/SELL evaluations, and portfolio-aware concentration flags on new recommendations. |
| 10 | `risk_service` | Computes R:R, stop-loss validity, capital-based position sizing (never issued without entry, SL, and user capital), sector concentration, volatility (ATR), and invalidation triggers. |
| 11 | `analytics_service` | Computes win rate, avg return, profit factor, max drawdown, avg holding period, sector rotation metrics, and strictly separates **AI Recommendation Performance** from **User-Entered Manual Holdings Performance**. |
| 12 | `chat_service` | Grounded conversational analyst querying the live database state (sectors, stocks, recommendations, manual holdings, macro, geopolitical events, news) with source citations and timestamps; supports optional LLM enhancement via environment API key while remaining fully functional offline via structured synthesis. |
| 13 | `monitoring_service` | Market-hours-aware scheduler (pre-open, open, intraday 15–30 min checks, close, post-close), target/SL/entry triggers, immutable recommendation change logging, daily briefings (Morning/Intraday/Evening), and alert deduplication. |

---

## 2. Database Schema (PostgreSQL / TimescaleDB-Compatible)

Designed in SQLAlchemy 2.0 so it runs seamlessly on **PostgreSQL** (with TimescaleDB hypertable migration for `price_bars` in production) and **SQLite** for instant local validation.

```mermaid
erDiagram
    SECTORS ||--o{ STOCKS : contains
    SECTORS ||--o{ SECTOR_SCORES : evaluated_by
    SECTORS ||--o{ SECTOR_RECOMMENDATIONS : generates
    STOCKS ||--o{ PRICE_BARS : has_history
    STOCKS ||--o{ FUNDAMENTALS : reports
    STOCKS ||--o{ TECHNICAL_SNAPSHOTS : computes
    STOCKS ||--o{ RECOMMENDATIONS : receives
    RECOMMENDATIONS ||--o{ RECOMMENDATION_EVENTS : immutable_audit
    STOCKS ||--o{ USER_HOLDING_LOTS : manually_logged
    USER_HOLDING_LOTS ||--o{ USER_HOLDING_EXITS : partial_manual_sells
    STOCKS ||--o{ WATCHLIST_ITEMS : tracked_in
    BACKTEST_RUNS ||--o{ BACKTEST_TRADES : simulates
    NEWS_ITEMS }o--o{ SECTORS : impacts
    NEWS_ITEMS }o--o{ STOCKS : mentions
```

### Core Tables

1. **Provenance & Configuration**: `data_sources`, `user_settings` (capital, risk-per-trade %, horizon defaults, dark/light preference, alert prefs — **no broker keys**), `sector_weight_profiles` (configurable 8-factor weights per horizon).
2. **Macro & Geopolitical (Engine 1)**: `macro_indicators` (region, category, code, value, previous, unit, trend, impact, `source`, `observed_at`, `data_status`), `geopolitical_events` (title, summary, region, status `CONFIRMED|EMERGING_RISK|SPECULATIVE`, affected_industries JSON,beneficiary/at-risk Indian sectors JSON, short/long impact, listed companies JSON, source, timestamp).
3. **Sectors (Engine 2)**: `sectors` (slug, name, parent_sector, benchmark_index, is_emerging, market_cap_share, description), `sector_scores` (8 component scores 0–100, weighted total, classification, valuation_regime, momentum_score, relative_strength, fii_flow_bias, reasoning, `horizon`), `sector_recommendations` (all 18 required fields including catalysts, risks, policy/geo/ESG impact, upgrade/invalidation triggers, rating `STRONG OVERWEIGHT`..`AVOID`).
4. **Stocks & Analysis (Engine 3)**: `stocks` (symbol, exchange `NSE|BSE`, isin, name, sector_id, sub_sector, market_cap_cr, market_cap_tier, benchmark, current_price, prev_close, day_change_pct, volume, delivery_pct, `source`, `data_status`, `updated_at`), `price_bars` (stock_id, bar_date, open, high, low, close, volume, delivery_pct — TimescaleDB hypertable target), `fundamentals` (stock_id, period, sector_template, all financial & valuation metrics, promoter holding/pledging, FII/DII, earnings quality flags, fundamental_score 0–100), `technical_snapshots` (stock_id, horizon, rsi, macd, ema/sma 20/50/100/200, bb, vwap, supertrend, adx, stoch_rsi, fib levels, atr, relative_strength, patterns, technical_score 0–100), `news_items` (dedup hash, title, summary, category, sentiment, impact_level, is_confirmed, source, published_at, affected_sector_ids, affected_stock_symbols).
5. **Recommendations & Immutable Ledger (Engine 4 & 6)**: `recommendations` (all 24 required fields: classification, horizon, entry low/high, T1, T2, SL, trailing SL, R:R, confidence calibrated, sector/fund/tech scores, rationale, risks, events_to_monitor, status `ACTIVE|TARGET_1_HIT|TARGET_2_HIT|SL_HIT|EXPIRED|INVALIDATED|CLOSED`, next_review_at, realised/unrealised return %, is_paper), `recommendation_events` (**append-only immutable log** of every creation, price update, action change, rationale diff, and timestamp).
6. **Manual User Portfolio (Engine 5 — `MY STOCKS`)**: `user_holding_lots` (stock_id, purchase_date, purchase_price, quantity, remaining_qty, horizon, notes — strictly manual), `user_holding_exits` (lot_id, exit_date, exit_price, quantity, notes), `user_holding_evaluations` (independent AI rating `HOLD|HOLD WITH REVISED STOP-LOSS|PARTIAL PROFIT BOOKING|SELL|REASSESS|AVOID ADDITIONAL PURCHASES`, thesis_status, concentration_warning, rationale, timestamp).
7. **Operations & Learning (Engines 5 & 6)**: `watchlist_items`, `alerts` (deduplicated severity-ranked alerts with read/dismissed state), `daily_briefings` (`MORNING|INTRADAY|EVENING` snapshots), `backtest_runs` & `backtest_trades` (explicit brokerage, STT/taxes, slippage, paper-vs-live separation, no look-ahead bias).

---

## 3. Data-Source Strategy & Provenance

Every external feed sits behind a `MarketDataProvider`, `FundamentalsProvider`, `MacroProvider`, and `NewsProvider` interface under `backend/app/providers/`.

| Domain | Phase 1–2 (Local / Zero-Key Ready) | Production Licensed Upgrade | Broker Trading APIs? |
|--------|------------------------------------|-----------------------------|----------------------|
| **NSE/BSE Prices & OHLCV** | Deterministic NSE-realistic market snapshot & 300-day historical OHLCV engine (`data_status: SIMULATED_BASELINE`) + optional pluggable Yahoo/public adapter | Authorised NSE/BSE data vendor (TrueData, Global Datafeeds, Refinitiv, or market-data-only feeds) | **Never** (No order APIs or credentials) |
| **Company Fundamentals** | Structured quarterly/annual financial profiles (8 quarters) with sector-specific metric templates (Bank/NBFC, Insurance, Utility, IT, Manufacturing, Pharma) | Licensed fundamental data feed / BSE-NSE XBRL filing parser | **Never** |
| **Macro & Policy Indicators** | Structured RBI/MOSPI/Fed/Global baseline dataset updated via REST adapter (`data_status: REFERENCE_SNAPSHOT` or `LIVE_FEED`) | RBI DBIE, FRED API, MOSPI releases, World Bank API | **Never** |
| **News & Geopolitics** | Curated structured feed + deduplication pipeline (SHA-256 content hash) + confirmed vs speculative classifier | Authorised financial news APIs, NSE/BSE corporate announcement RSS/APIs, Reuters/PTI feeds | **Never** |

> [!NOTE]
> Every API response carries provenance metadata (`source`, `timestamp`, `data_status`: `LIVE`, `DELAYED`, or `DEMO_BASELINE`, and `quality_status`). Real-time action guards explicitly flag stale or baseline data rather than presenting simulated prices as live exchange quotes.

---

## 4. Incremental Implementation Roadmap

| Phase | Scope | Validation Gate |
|-------|-------|-----------------|
| **Phase 1: Foundation** | FastAPI + SQLAlchemy schema (PostgreSQL-ready), data abstraction layer, market overview, 42-sector database, Macro Intelligence (Global + India). | DB migrations, seed idempotency, REST API health & OpenAPI schema tests. |
| **Phase 2: Sector Intelligence** | Configurable 8-factor weighted scoring (horizon-adjustable), Geopolitical Intelligence (8-question framework), Sustainability/ESG assessment, Sector Rotation tracker, 18-field Sector Recommendations. | Score weight normalization checks, horizon-shift scoring test, rotation ranking validation. |
| **Phase 3: Stock Intelligence** | Sector-aware Fundamental Engine (8-quarter analysis), full Technical Analysis Engine (RSI, MACD, EMA/SMA 20–200, BB, VWAP, Supertrend, ADX, Stoch RSI, Fib, ATR), News/Sentiment Engine, Stock Screening, 24-field Recommendation Engine across 9 horizons. | Deterministic unit tests on indicators, sector-template scoring tests, immutable event creation test. |
| **Phase 4: User Stock Tracking (`MY STOCKS`)** | Strictly manual entry (multi-lot weighted avg cost, manual partial exits), independent AI holding reassessment, portfolio concentration risk overlay on new recommendations, Watchlist, deduplicated Alerts. | Weighted average & realised/unrealised P&L math tests, concentration check tests, verify zero broker code paths. |
| **Phase 5: Analytics, Backtesting & AI Chat** | Separate AI vs Manual analytics (win rate, profit factor, max drawdown, avg holding), Backtesting engine (brokerage/STT/slippage, no look-ahead bias), self-evaluation & confidence calibration, grounded AI Chat Assistant. | Backtest transaction cost & drawdown math tests, chat grounding & citation test. |
| **Phase 6: Briefings & Polish** | Morning/Intraday/Evening briefings, market-hours monitoring trigger endpoint, full 12-module responsive dark/light React dashboard, end-to-end verification in browser. | Full pytest suite, TypeScript production build, live browser visual & interaction audit. |
