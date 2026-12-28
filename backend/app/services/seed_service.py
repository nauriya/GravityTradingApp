"""Idempotent database bootstrap service for all six intelligence engines."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models import (
    AlertItem,
    BacktestRun,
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
    UserSettings,
    WatchlistItem,
)
from app.providers import baseline_india as provider
from app.services.backtest_service import run_backtest
from app.services.fundamental_service import score_fundamental
from app.services.monitoring_service import generate_daily_briefing
from app.services.recommendation_service import compute_sentiment_for_stock, generate_recommendation_for_stock
from app.services.sector_service import HORIZON_WEIGHT_PRESETS, recompute_all_sectors
from app.services.technical_service import compute_technical_snapshot


def seed_if_empty(db: Session) -> bool:
    """Populate database once if sectors table is empty. Safe to invoke repeatedly."""
    if db.query(Sector).count() > 0:
        return False

    # 1. Data sources & default user settings
    for ds in provider.get_data_sources():
        db.add(DataSource(**ds))

    db.add(UserSettings(
        capital_inr=1_000_000.0,
        max_risk_per_trade_pct=1.5,
        max_sector_exposure_pct=25.0,
        default_horizon="90D",
        risk_profile="MODERATE",
        theme_mode="dark",
        alert_min_severity="MEDIUM",
    ))

    # 2. Configurable sector weight profiles by horizon
    for h_key, w in HORIZON_WEIGHT_PRESETS.items():
        db.add(SectorWeightProfile(horizon=h_key, **w))

    # 3. Macro indicators (Global + India)
    for m in provider.get_macro_indicators():
        db.add(MacroIndicator(**m, data_status="DEMO_BASELINE"))

    # 4. Geopolitical events (8-question framework)
    for g in provider.get_geopolitical_events():
        db.add(GeopoliticalEvent(**g, data_status="DEMO_BASELINE"))

    # 5. News items (SHA-256 deduplicated)
    for n in provider.get_news_items():
        db.add(NewsItem(**n, data_status="DEMO_BASELINE"))

    # 6. 41 Sectors
    sector_map: dict[str, Sector] = {}
    for s_data in provider.get_sectors():
        sec = Sector(**s_data, data_status="DEMO_BASELINE")
        db.add(sec)
        db.flush()
        sector_map[sec.slug] = sec

    db.commit()
    recompute_all_sectors(db, "DEFAULT")

    # Seed brief 6-month sector score history for top/bottom sectors
    for sec in db.query(Sector).all():
        for m_back in (5, 4, 3, 2, 1, 0):
            dt = date.today() - timedelta(days=m_back * 30)
            drift_adj = -m_back * (0.45 if sec.rotation_phase in ("LEADING", "IMPROVING") else -0.35)
            db.add(SectorScoreHistory(
                sector_id=sec.id,
                recorded_date=dt,
                horizon="DEFAULT",
                composite_score=round(max(20.0, min(96.0, sec.composite_score + drift_adj)), 1),
                sector_rating=sec.sector_rating,
                perf_1m_pct=round(sec.perf_1m_pct - m_back * 0.3, 2),
                relative_strength=round(sec.relative_strength_vs_nifty - m_back * 0.01, 3),
            ))
    db.commit()

    # 7. 36 Flagship NSE Equities + 260-day OHLCV + 8-quarter Fundamentals + 3-horizon Technicals
    stock_map: dict[str, Stock] = {}
    for st_data in provider.get_stocks():
        sec = sector_map[st_data["sector_slug"]]
        m = st_data["latest_metrics"]
        bars = provider.generate_ohlcv_bars(
            symbol=st_data["symbol"],
            target_price=st_data["base_price"],
            days=260,
            drift=st_data["drift"],
            vol=st_data["volatility"],
        )
        last_bar = bars[-1]
        prev_bar = bars[-2]
        day_chg = round(((last_bar["close"] - prev_bar["close"]) / max(prev_bar["close"], 1.0)) * 100.0, 2)
        hi_52 = max(b["high"] for b in bars[-250:])
        lo_52 = min(b["low"] for b in bars[-250:])
        avg_v20 = int(sum(b["volume"] for b in bars[-20:]) / 20)

        stock = Stock(
            symbol=st_data["symbol"],
            exchange=st_data["exchange"],
            market=st_data["market"],
            isin=st_data["isin"],
            name=st_data["name"],
            sector_id=sec.id,
            sub_sector=st_data["sub_sector"],
            market_cap_cr=st_data["market_cap_cr"],
            market_cap_tier=st_data["market_cap_tier"],
            discovery_tags=st_data["discovery_tags"],
            sector_template=st_data["sector_template"],
            current_price=last_bar["close"],
            prev_close=prev_bar["close"],
            day_change_pct=day_chg,
            week_52_high=hi_52,
            week_52_low=lo_52,
            volume=last_bar["volume"],
            avg_volume_20d=avg_v20,
            delivery_pct=last_bar["delivery_pct"],
            beta=st_data["beta"],
            business_summary=st_data["business_summary"],
            competitive_moat=st_data["competitive_moat"],
            management_quality_score=st_data["management_quality_score"],
            governance_score=st_data["governance_score"],
            sustainability_score=st_data["sustainability_score"],
            key_catalysts=st_data["key_catalysts"],
            key_risks=st_data["key_risks"],
            source="Gravity India Reference Baseline (NSE/BSE)",
            data_status="DEMO_BASELINE",
            quality_status="VERIFIED_BASELINE",
        )
        db.add(stock)
        db.flush()

        for b in bars:
            db.add(PriceBar(stock_id=stock.id, **b))

        quarters = provider.generate_8_quarters(st_data["symbol"], st_data["market_cap_cr"], m, st_data["sector_template"])
        latest_fund_score = 50.0
        for q in quarters:
            f_score, val_label, flags = score_fundamental(
                q,
                management_score=st_data["management_quality_score"],
                governance_score=st_data["governance_score"],
            )
            db.add(FundamentalRecord(
                stock_id=stock.id,
                **q,
                quality_flags=flags,
                fundamental_score=f_score,
                valuation_label=val_label,
                data_status="DEMO_BASELINE",
            ))
            if q["is_latest"]:
                latest_fund_score = f_score

        med_tech_score = 50.0
        for h_grp in ("SHORT", "MEDIUM", "LONG"):
            snap = compute_technical_snapshot(bars, horizon_group=h_grp)
            db.add(TechnicalSnapshot(
                stock_id=stock.id,
                horizon_group=h_grp,
                **snap,
            ))
            if h_grp == "MEDIUM":
                med_tech_score = snap["technical_score"]

        sent_s, _, _ = compute_sentiment_for_stock(db, stock.symbol, sec.name)
        stock.fundamental_score = latest_fund_score
        stock.technical_score = med_tech_score
        stock.sentiment_score = sent_s
        stock.overall_quality_score = round(0.30 * sec.composite_score + 0.35 * latest_fund_score + 0.25 * med_tech_score + 0.10 * sent_s, 1)
        stock_map[stock.symbol] = stock

    db.commit()

    # 8. Generate active recommendations spanning all 9 horizons (5D..LONG_TERM)
    rec_plan = [
        ("ICICIBANK", "1Y"), ("HDFCBANK", "LONG_TERM"), ("SBIN", "90D"),
        ("INFY", "15D"), ("HCLTECH", "30D"), ("PERSISTENT", "180D"), ("TCS", "LONG_TERM"),
        ("BEL", "45D"), ("HAL", "1Y"), ("DIXON", "60D"),
        ("NTPC", "1Y"), ("POWERGRID", "LONG_TERM"), ("TATAPOWER", "180D"),
        ("SUNPHARMA", "60D"), ("DRREDDY", "90D"), ("APOLLOHOSP", "LONG_TERM"),
        ("BHARTIARTL", "90D"), ("M&M", "30D"), ("LT", "180D"), ("INDIGO", "15D"),
        ("TATASTEEL", "5D"), ("HINDUNILVR", "45D"), ("SRF", "30D"), ("ULTRACEMCO", "5D"),
    ]
    for sym, hor in rec_plan:
        if sym in stock_map:
            generate_recommendation_for_stock(db, stock_map[sym], horizon=hor, is_paper=False, record_db=True)

    # Seed historical closed recommendations (with immutable audit events) so Analytics Engine
    # demonstrates win rate, profit factor, max DD, and horizon calibration out of the box.
    hist_outcomes = [
        ("ICICIBANK", "30D", "STRONG BUY", "TARGET_1_HIT", 9.8, 10.6, -1.4, 24),
        ("SUNPHARMA", "45D", "BUY", "TARGET_2_HIT", 15.2, 16.0, -2.1, 38),
        ("BEL", "15D", "BUY", "TARGET_1_HIT", 8.4, 9.1, -1.8, 14),
        ("HCLTECH", "60D", "BUY", "TARGET_1_HIT", 11.4, 12.1, -2.6, 52),
        ("TATASTEEL", "15D", "BUY", "SL_HIT", -5.2, 1.4, -5.8, 9),
        ("POWERGRID", "90D", "STRONG BUY", "TARGET_1_HIT", 12.6, 13.4, -2.0, 74),
        ("HINDUNILVR", "30D", "WATCHLIST", "EXPIRED", -1.1, 2.2, -3.4, 30),
        ("M&M", "30D", "STRONG BUY", "TARGET_2_HIT", 14.5, 15.3, -1.9, 27),
        ("DRREDDY", "60D", "BUY", "TARGET_1_HIT", 9.2, 10.1, -2.4, 48),
        ("SRF", "45D", "BUY", "SL_HIT", -4.8, 2.0, -5.3, 19),
    ]
    for sym, hor, cls_label, st_label, ret, peak, trough, days_ago in hist_outcomes:
        st = stock_map.get(sym)
        if not st:
            continue
        sec = db.query(Sector).filter(Sector.id == st.sector_id).first()
        entry_p = round(st.current_price / (1.0 + ret / 100.0), 2)
        created = datetime.now(timezone.utc) - timedelta(days=days_ago + 15)
        closed = datetime.now(timezone.utc) - timedelta(days=15)
        t1 = round(entry_p * 1.09, 2)
        t2 = round(entry_p * 1.15, 2)
        sl = round(entry_p * 0.945, 2)
        rec = Recommendation(
            stock_id=st.id,
            symbol=st.symbol,
            company_name=st.name,
            sector_name=sec.name if sec else "",
            sub_sector=st.sub_sector,
            classification=cls_label,
            horizon=hor,
            is_paper=False,
            price_at_recommendation=entry_p,
            current_price=st.current_price,
            entry_low=round(entry_p * 0.985, 2),
            entry_high=round(entry_p * 1.01, 2),
            target_1=t1,
            target_2=t2,
            stop_loss=sl,
            trailing_stop_loss=round(entry_p * 0.97, 2),
            expected_holding_duration=f"{hor} historical tracked",
            potential_upside_pct=9.0,
            potential_downside_pct=5.5,
            risk_reward_ratio=1.64,
            risk_classification="MODERATE",
            confidence_score=74.0 if "STRONG" in cls_label else 66.0,
            sector_score=sec.composite_score if sec else 70.0,
            fundamental_score=st.fundamental_score,
            technical_score=st.technical_score,
            sentiment_assessment="Constructive",
            rationale=f"Historical tracked {hor} thesis recorded in immutable audit ledger.",
            key_risks=["Market drawdown risk"],
            events_to_monitor=["Quarterly results"],
            invalidation_conditions=[f"Close below ₹{sl:,.1f}"],
            evidence=["Reference historical record for calibration analytics"],
            status=st_label,
            return_pct=ret,
            peak_return_pct=peak,
            trough_return_pct=trough,
            next_review_date=closed.date(),
            closed_at=closed,
            created_at=created,
            updated_at=closed,
            source="Gravity Historical Tracked Ledger (Ref)",
            data_status="DEMO_BASELINE",
        )
        db.add(rec)
        db.flush()
        db.add(RecommendationEvent(
            recommendation_id=rec.id, event_type="CREATED", previous_classification="", new_classification=cls_label,
            previous_status="", new_status="ACTIVE", market_price=entry_p,
            reasoning=f"Initial {hor} recommendation opened.", created_at=created,
        ))
        db.add(RecommendationEvent(
            recommendation_id=rec.id, event_type=st_label if "HIT" in st_label else "EXPIRED",
            previous_classification=cls_label, new_classification=cls_label,
            previous_status="ACTIVE", new_status=st_label, market_price=round(entry_p * (1 + ret / 100), 2),
            reasoning=f"Closed with {ret:+.2f}% outcome ({st_label}).", created_at=closed,
        ))

    # 9. Seed Watchlist items (NOT purchased — strictly watchlist)
    for sym, tp, hor, note in [
        ("KAYNES", 6150.0, "180D", "Track OSAT capex ramp and pullback toward 50 EMA."),
        ("SUZLON", 60.0, "1Y", "Monitor quarterly delivery execution and net-cash balance."),
        ("PIIND", 4120.0, "90D", "Watch specialty agrochem export orderbook inflection."),
    ]:
        st = stock_map.get(sym)
        if st:
            db.add(WatchlistItem(symbol=sym, stock_id=st.id, target_entry_price=tp, horizon=hor, notes=note))

    # 10. Seed initial deduplicated alerts
    today_s = date.today().isoformat()
    for key, cat, sev, title, msg, sym, sec_n in [
        (f"sec-semi-{today_s}", "SECTOR", "HIGH", "Semiconductor & Electronics leading 3M rotation", "Relative strength 1.18x Nifty with strong PLI policy tailwinds; watch valuation risk (48x P/E).", "", "Semiconductor and Electronics"),
        (f"geo-def-{today_s}", "GEOPOLITICAL", "HIGH", "Confirmed: Defence co-production expansion", "Multi-year European & Indo-Pacific orders reinforce backlog visibility in HAL, BEL, and MAZDOCK.", "BEL", "Defence and Aerospace"),
        (f"geo-cbam-{today_s}", "GEOPOLITICAL", "MEDIUM", "EU CBAM emissions verification phase-in", "Higher compliance cost watch for EU-exporting steel & cement producers; tailwind for green power.", "TATASTEEL", "Steel and Metals"),
        (f"entry-icici-{today_s}", "ENTRY", "MEDIUM", "ICICIBANK inside 1Y accumulation band", "Strong fundamental & asset quality scores with favourable banking sector valuation.", "ICICIBANK", "Banking and Financial Services"),
        (f"warn-chem-{today_s}", "SECTOR", "MEDIUM", "Chemicals sector flagged LAGGING", "Distribution pressure and weak pricing spreads; wait for technical base before adding exposure.", "", "Chemicals"),
    ]:
        db.add(AlertItem(dedup_key=key, category=cat, severity=sev, title=title, message=msg, symbol=sym, sector_name=sec_n))

    db.commit()

    # 11. Generate Morning, Intraday & Evening briefings
    generate_daily_briefing(db, "MORNING")
    generate_daily_briefing(db, "INTRADAY")
    generate_daily_briefing(db, "EVENING")

    # 12. Run one baseline paper backtest
    run_backtest(db, name="Baseline Trend-Pullback (All Sectors, 30D)", strategy="SUPERTREND_TREND", horizon="30D", sector_filter="ALL")

    # NOTE: MY STOCKS (user_holding_lots) is intentionally EMPTY on first boot!
    # The platform MUST NEVER assume a recommended stock has been purchased.
    return True
