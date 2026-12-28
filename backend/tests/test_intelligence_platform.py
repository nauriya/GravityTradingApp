"""End-to-end validation suite for all six intelligence engines and operational boundary."""
from __future__ import annotations

from datetime import date
import os
import sys

# Add backend directory to sys.path
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from fastapi.testclient import TestClient

from app.main import app


client_ctx = None


def get_client():
    global client_ctx
    if client_ctx is None:
        client_ctx = TestClient(app)
        client_ctx.__enter__()
    return client_ctx


def test_health_and_advisory_boundary():
    c = get_client()
    r = c.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["advisory_only"] is True
    assert data["broker_integration_enabled"] is False
    assert data["trade_execution_enabled"] is False
    assert r.headers["x-advisory-only"] == "true"
    assert r.headers["x-broker-execution"] == "disabled"


def test_dashboard_and_macro_geopolitics():
    c = get_client()
    dash = c.get("/api/dashboard")
    assert dash.status_code == 200
    d = dash.json()
    assert d["market_pulse"]["total_sectors_tracked"] >= 40
    assert d["provenance"]["broker_connected"] is False
    assert d["my_stocks_summary"]["active_stock_count"] == 0  # Never assumes purchases

    mi = c.get("/api/market-intelligence").json()
    assert len(mi["global_macro"]) >= 12
    assert len(mi["india_macro"]) >= 12
    statuses = {g["epistemic_status"] for g in mi["geopolitical_events"]}
    assert {"CONFIRMED", "EMERGING_RISK", "SPECULATIVE"}.issubset(statuses)


def test_sector_weights_and_horizon_scoring():
    c = get_client()
    sec_def = c.get("/api/sectors?horizon=DEFAULT").json()
    sec_st = c.get("/api/sectors?horizon=SHORT_TERM").json()
    sec_lt = c.get("/api/sectors?horizon=LONG_TERM").json()
    assert len(sec_def["sectors"]) >= 40
    assert len(sec_def["rotation_insights"]) >= 3
    # Horizon weights must yield different scores for high-momentum vs structural sectors
    score_def = {s["slug"]: s["composite_score"] for s in sec_def["sectors"]}
    score_lt = {s["slug"]: s["composite_score"] for s in sec_lt["sectors"]}
    score_st = {s["slug"]: s["composite_score"] for s in sec_st["sectors"]}
    assert score_lt["artificial-intelligence"] != score_st["artificial-intelligence"]
    assert "composite_score" in sec_def["sectors"][0]


def test_stock_research_technicals_and_8_quarters():
    c = get_client()
    r = c.get("/api/stocks/ICICIBANK?horizon_group=MEDIUM")
    assert r.status_code == 200
    data = r.json()
    assert len(data["price_bars"]) >= 100
    assert len(data["fundamentals_history"]) == 8
    ind = data["technicals"]["indicators"]
    for key in ("rsi", "stoch_rsi", "macd", "ema_20", "ema_50", "ema_100", "ema_200", "sma_20", "bb_upper", "vwap_20", "supertrend_level", "adx", "atr", "fibonacci"):
        assert key in ind
    assert data["stock"]["sector_template"] == "BANK"
    assert "nim_pct" in data["fundamentals_history"][-1]["sector_specific_metrics"]


def test_recommendations_immutable_events_and_9_horizons():
    c = get_client()
    recs = c.get("/api/recommendations").json()
    assert set(recs["horizons"]) == {"5D", "15D", "30D", "45D", "60D", "90D", "180D", "1Y", "LONG_TERM"}
    assert len(recs["recommendations"]) >= 20
    first = recs["recommendations"][0]
    ev = c.get(f"/api/recommendations/{first['id']}/events").json()
    assert len(ev) >= 1
    assert ev[-1]["event_type"] == "CREATED"

    # Generate new paper rec and ensure immutable log recorded
    new_rec = c.post("/api/recommendations/generate", json={"symbol": "INFY", "horizon": "15D", "is_paper": True})
    assert new_rec.status_code == 200
    nr = new_rec.json()
    assert nr["is_paper"] is True
    assert nr["risk_reward_ratio"] > 0
    assert nr["stop_loss"] < nr["current_price"] < nr["target_1"] < nr["target_2"]


def test_position_sizing_guard():
    c = get_client()
    good = c.post("/api/risk/position-size", json={"entry_price": 1000, "stop_loss": 950}).json()
    assert good["valid"] is True
    assert good["recommended_qty"] > 0
    bad = c.post("/api/risk/position-size", json={"entry_price": 1000, "stop_loss": 1050}).json()
    assert bad["valid"] is False
    assert bad["recommended_qty"] == 0


def test_manual_stocks_multi_lot_exit_and_concentration():
    c = get_client()
    # Add two lots of HDFCBANK manually
    r1 = c.post("/api/my-stocks/lots", json={
        "stock_name": "HDFC Bank Ltd", "symbol": "HDFCBANK",
        "purchase_date": date(2026, 8, 10).isoformat(), "purchase_price": 1600.0, "quantity": 10, "investment_horizon": "LONG_TERM"
    })
    assert r1.status_code == 200
    lot1_id = r1.json()["id"]

    r2 = c.post("/api/my-stocks/lots", json={
        "stock_name": "HDFC Bank Ltd", "symbol": "HDFCBANK",
        "purchase_date": date(2026, 9, 15).isoformat(), "purchase_price": 1800.0, "quantity": 10, "investment_horizon": "LONG_TERM"
    })
    assert r2.status_code == 200
    lot2_id = r2.json()["id"]

    summary = c.get("/api/my-stocks").json()
    hdfc = next(h for h in summary["holdings"] if h["symbol"] == "HDFCBANK")
    assert hdfc["remaining_quantity"] == 20
    assert hdfc["weighted_avg_price"] == 1700.0
    assert hdfc["ai_evaluation"] is not None

    # Record partial manual exit of 5 shares from lot 1 at 1750 -> realised PnL = +750
    ex = c.post(f"/api/my-stocks/lots/{lot1_id}/exits", json={
        "exit_date": date(2026, 11, 1).isoformat(), "exit_price": 1750.0, "quantity": 5
    })
    assert ex.status_code == 200
    assert ex.json()["realised_pnl"] == 750.0

    # Check portfolio concentration overlay flags Banking at 100%
    recs = c.get("/api/recommendations").json()["recommendations"]
    bank_rec = next(r for r in recs if r["sector_name"] == "Banking and Financial Services")
    assert bank_rec["concentration_overlay"]["level"] == "HIGH"

    # Cleanup test lots so demo starts genuinely clean
    c.delete(f"/api/my-stocks/lots/{lot1_id}")
    c.delete(f"/api/my-stocks/lots/{lot2_id}")
    assert c.get("/api/my-stocks").json()["active_stock_count"] == 0


def test_analytics_backtest_monitoring_and_chat():
    c = get_client()
    an = c.get("/api/analytics").json()
    assert an["ai_recommendation_analytics"]["total"] >= 20
    assert an["ai_recommendation_analytics"]["metrics"]["win_rate_pct"] > 0
    assert "user_manual_portfolio_analytics" in an

    bt = c.post("/api/backtests/run", json={
        "name": "Test EMA Cross", "strategy": "EMA_CROSSOVER", "horizon": "30D", "sector_filter": "ALL"
    })
    assert bt.status_code == 200
    b = bt.json()
    assert b["is_paper"] is True
    assert b["total_costs_inr"] >= 0
    assert len(b["equity_curve"]) >= 1

    mon = c.post("/api/monitoring/run")
    assert mon.status_code == 200
    assert mon.json()["checked_recommendations"] >= 10

    chat = c.post("/api/chat", json={"query": "Compare HDFCBANK and ICICIBANK"})
    assert chat.status_code == 200
    assert "HDFCBANK" in chat.json()["content"]
    assert "ICICIBANK" in chat.json()["content"]
    assert len(chat.json()["citations"]) >= 1
