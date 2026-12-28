# Gravity — AI-Powered Sector & Stock Investment Intelligence Platform (India NSE/BSE)

Strictly **advisory-only** investment research, sector strategy, recommendation, and manual-entry monitoring workstation for Indian equities.

## Operational Boundary

This application explicitly does **NOT**:
- Execute trades or place buy/sell orders.
- Connect to broker trading accounts.
- Accept or store broker login credentials.
- Assume that any recommended stock has been purchased.

All purchased holdings tracked inside **MY STOCKS** are strictly manually entered by the user.

## Architecture (Six Interconnected Intelligence Engines)

1. **Global & Domestic Macro + Geopolitical Intelligence** (`macro_service`, `geopolitical_service`) — 28 Global & India macro indicators plus an 8-question geopolitical framework distinguishing `CONFIRMED`, `EMERGING_RISK`, and `SPECULATIVE` events.
2. **Sector Intelligence & Rotation** (`sector_service`) — 41 Indian sectors & emerging themes with a configurable 8-factor weighted scoring model (horizon-adjustable), valuation guard, ESG risk level, institutional flow bias, and 18-field sector recommendations.
3. **Stock Discovery, Fundamentals, Technicals & News** (`fundamental_service`, `technical_service`, `news_service`) — 36 flagship NSE equities with 260-day OHLCV series, 8-quarter financial records evaluated via sector-specific templates (`BANK`, `INSURANCE`, `IT`, `UTILITY`, `PHARMA`, `GENERAL`), 15+ technical indicators, Fibonacci levels, patterns, and SHA-256 deduplicated news.
4. **AI Stock Recommendation Engine** (`recommendation_service`) — All 9 horizons (`5D`, `15D`, `30D`, `45D`, `60D`, `90D`, `180D`, `1Y`, `LONG_TERM`), all 24 required output fields, calibrated confidence, risk/reward & position sizing, and an append-only immutable `recommendation_events` audit ledger.
5. **Monitoring & MY STOCKS Engine** (`manual_stocks_service`, `monitoring_service`, `risk_service`) — Multi-lot weighted average cost basis, manual partial exits, independent HOLD/REASSESS/PARTIAL PROFIT BOOKING/SELL evaluations, portfolio concentration overlay on new recommendations, deduplicated alerts, and Morning/Intraday/Evening briefings.
6. **Analytics, Backtesting & AI Chat** (`analytics_service`, `backtest_service`, `chat_service`) — Separate AI vs Manual portfolio metrics (win rate, profit factor, max drawdown, avg holding), next-bar backtesting with Indian equity delivery STT/brokerage/slippage, and a DB-grounded conversational analyst with citations (optional Gemini key via `.env`).

## Running Locally

### 1. Backend (FastAPI + SQLAlchemy 2.0)

Uses zero-config SQLite WAL locally by default; point `DATABASE_URL` in `backend/.env` to PostgreSQL (+ TimescaleDB for `price_bars`) for production.

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000 --reload
```

Verify tests:
```bash
.venv/bin/pytest backend/tests/test_intelligence_platform.py -v
```

### 2. Frontend (React + TypeScript + Vite + Vanilla CSS)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` to the FastAPI backend on port 8000.

## Data-Source Strategy

Every API response carries provenance (`source`, `timestamp`, `data_status`). The out-of-the-box `backend/app/providers/baseline_india.py` adapter supplies deterministic NSE/BSE reference baselines tagged `DEMO_BASELINE` so all 6 engines run real quantitative math immediately without paid keys. Swap implementations behind `backend/app/providers/base.py` to connect authorised licensed market/fundamental/news feeds.

## Compliance Note

Intended solely for personal investment research. Review applicable SEBI regulations, exchange rules, and market data licensing requirements prior to any public or commercial deployment.
