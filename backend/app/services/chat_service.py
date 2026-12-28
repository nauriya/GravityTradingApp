"""Grounded AI Research Chat Service.

Queries live database state (macro, geopolitical events, 41 sectors, 36 equities,
recommendations, news, MY STOCKS) and answers with explicit source citations and
timestamps. Uses optional LLM API key when configured; otherwise uses deterministic
structured quantitative synthesis so it is always 100% functional and grounded.
"""
from __future__ import annotations

from datetime import datetime, timezone
import httpx
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    ChatMessage,
    FundamentalRecord,
    GeopoliticalEvent,
    MacroIndicator,
    NewsItem,
    Recommendation,
    Sector,
    Stock,
    TechnicalSnapshot,
)
from app.services.manual_stocks_service import get_manual_portfolio_summary


def _build_grounded_response(db: Session, query: str) -> tuple[str, list[dict]]:
    q = query.lower()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    citations: list[dict] = []

    # 1. Check MY STOCKS / portfolio queries
    if any(k in q for k in ("my stock", "my portfolio", "holding", "continue holding", "book profit", "stop-loss", "stop loss")):
        manual = get_manual_portfolio_summary(db)
        if not manual["holdings"]:
            return (
                "You have not manually entered any purchased stocks in **MY STOCKS** yet. "
                "Because this platform is strictly advisory-only with zero broker connectivity, "
                "please add your actual holdings manually on the **My Stocks** page for tailored monitoring.",
                [{"label": "MY STOCKS Ledger", "timestamp": now_iso, "status": "MANUAL_ONLY"}],
            )
        lines = [
            f"### MY STOCKS Monitoring Assessment ({now_iso})",
            f"Tracked manual positions: **{manual['active_stock_count']}** | Invested: **₹{manual['total_invested_inr']:,.0f}** | Current Value: **₹{manual['total_current_value_inr']:,.0f}** | Unrealised P&L: **{manual['total_unrealised_pnl_pct']:+.2f}%**.",
            "",
        ]
        mentioned = [h for h in manual["holdings"] if h["symbol"].lower() in q or h["stock_name"].lower().split()[0] in q]
        targets = mentioned if mentioned else manual["holdings"]
        for h in targets:
            ev = h["ai_evaluation"]
            if ev:
                lines.append(
                    f"- **{h['symbol']}** ({h['sector_name']}): Avg ₹{h['weighted_avg_price']:,.1f} → CMP ₹{h['current_price']:,.1f} ({h['unrealised_pnl_pct']:+.1f}%) | **AI Action: {ev['ai_action']}** | Thesis: {ev['thesis_status']} | Suggested SL: ₹{ev['suggested_stop_loss']:,.1f}.\n  - *{ev['rationale']}*"
                )
            else:
                lines.append(f"- **{h['symbol']}**: Avg ₹{h['weighted_avg_price']:,.1f} → CMP ₹{h['current_price']:,.1f} ({h['unrealised_pnl_pct']:+.1f}%). Click *Re-evaluate All* in My Stocks for a fresh independent assessment.")
        citations.append({"label": "MY STOCKS Manual Ledger + Independent Evaluator", "timestamp": now_iso, "status": "DEMO_BASELINE"})
        return "\n".join(lines), citations

    # 2. Check comparison between 2 stocks
    all_stocks = db.query(Stock).all()
    matched_stocks = [s for s in all_stocks if s.symbol.lower() in q or s.name.lower().split()[0].lower() in q and len(s.name.split()[0]) > 3]
    if len(matched_stocks) >= 2 and "compar" in q:
        s1, s2 = matched_stocks[0], matched_stocks[1]
        f1 = db.query(FundamentalRecord).filter(FundamentalRecord.stock_id == s1.id, FundamentalRecord.is_latest.is_(True)).first()
        f2 = db.query(FundamentalRecord).filter(FundamentalRecord.stock_id == s2.id, FundamentalRecord.is_latest.is_(True)).first()
        sec1 = db.query(Sector).filter(Sector.id == s1.sector_id).first()
        sec2 = db.query(Sector).filter(Sector.id == s2.sector_id).first()
        lines = [
            f"### Side-by-Side Comparison: {s1.symbol} vs {s2.symbol}",
            "",
            f"| Metric | {s1.symbol} | {s2.symbol} |",
            f"|---|---|---|",
            f"| Sector | {sec1.name if sec1 else '-'} | {sec2.name if sec2 else '-'} |",
            f"| CMP | ₹{s1.current_price:,.1f} | ₹{s2.current_price:,.1f} |",
            f"| Fundamental Score | {s1.fundamental_score:.1f}/100 | {s2.fundamental_score:.1f}/100 |",
            f"| Technical Score | {s1.technical_score:.1f}/100 | {s2.technical_score:.1f}/100 |",
            f"| P/E Ratio | {f'{f1.pe_ratio:.1f}x' if f1 else '-'} | {f'{f2.pe_ratio:.1f}x' if f2 else '-'} |",
            f"| ROE | {f'{f1.roe_pct:.1f}%' if f1 else '-'} | {f'{f2.roe_pct:.1f}%' if f2 else '-'} |",
            f"| Valuation | {f1.valuation_label if f1 else '-'} | {f2.valuation_label if f2 else '-'} |",
            "",
            f"**Takeaway**: **{s1.symbol if s1.overall_quality_score >= s2.overall_quality_score else s2.symbol}** holds the higher composite quality score ({max(s1.overall_quality_score, s2.overall_quality_score):.1f} vs {min(s1.overall_quality_score, s2.overall_quality_score):.1f}). Always verify entry timing and risk-to-reward on Stock Research.",
        ]
        citations.append({"label": "Fundamental & Technical Store (NSE Baseline)", "timestamp": now_iso, "status": "DEMO_BASELINE"})
        return "\n".join(lines), citations

    # 3. Single stock deep inquiry
    if matched_stocks and not any(k in q for k in ("sector", "geopolit")):
        st = matched_stocks[0]
        sec = db.query(Sector).filter(Sector.id == st.sector_id).first()
        fund = db.query(FundamentalRecord).filter(FundamentalRecord.stock_id == st.id, FundamentalRecord.is_latest.is_(True)).first()
        tech = db.query(TechnicalSnapshot).filter(TechnicalSnapshot.stock_id == st.id, TechnicalSnapshot.horizon_group == "MEDIUM").first()
        recs = db.query(Recommendation).filter(Recommendation.stock_id == st.id, Recommendation.is_paper.is_(False)).all()
        news = [n for n in db.query(NewsItem).all() if st.symbol in (n.affected_symbols or [])]
        lines = [
            f"### {st.name} ({st.symbol}) — Research Summary",
            f"- **Sector**: {sec.name if sec else '-'} ({sec.sector_rating if sec else '-'}, {sec.composite_score:.1f}/100)",
            f"- **CMP**: ₹{st.current_price:,.2f} ({st.day_change_pct:+.2f}%) | Tier: {st.market_cap_tier} | MCap: ₹{st.market_cap_cr:,.0f} Cr",
            f"- **Scores**: Fundamental **{st.fundamental_score:.1f}/100** ({fund.valuation_label if fund else '-'}) | Technical **{st.technical_score:.1f}/100** ({tech.trend_direction if tech else '-'}) | Moat: {st.competitive_moat}",
        ]
        if fund:
            lines.append(f"- **Key Metrics**: Rev YoY {fund.revenue_growth_yoy:.1f}% | EPS YoY {fund.eps_growth_yoy:.1f}% | ROE {fund.roe_pct:.1f}% | P/E {fund.pe_ratio:.1f}x | D/E {fund.debt_to_equity:.2f}x | Promoter Pledge {fund.promoter_pledge_pct:.1f}%")
        if recs:
            r = recs[0]
            lines.append(f"- **Active AI Recommendation ({r.horizon})**: **{r.classification}** | Entry ₹{r.entry_low:,.1f}–₹{r.entry_high:,.1f} | T1 ₹{r.target_1:,.1f} | SL ₹{r.stop_loss:,.1f} | R:R {r.risk_reward_ratio:.2f}x | Confidence {r.confidence_score:.1f}/100")
        if news:
            lines.append(f"- **Latest News**: *\"{news[0].title}\"* ({news[0].sentiment}, {'Confirmed' if news[0].is_confirmed else 'Speculative'})")
        citations.append({"label": f"{st.symbol} Filings & Technical Snapshot", "timestamp": now_iso, "status": st.data_status})
        return "\n".join(lines), citations

    # 4. Geopolitical / macro queries
    if any(k in q for k in ("geopolit", "war", "tariff", "sanction", "supply chain", "macro", "rbi", "fed", "inflation", "crude")):
        events = db.query(GeopoliticalEvent).order_by(GeopoliticalEvent.event_date.desc()).all()
        macros = db.query(MacroIndicator).all()
        lines = ["### Macro & Geopolitical Intelligence Briefing", ""]
        for ev in events[:4]:
            lines.append(f"- **[{ev.epistemic_status}] {ev.title}** (Net India Bias: {ev.net_india_bias})\n  - Beneficiaries: {', '.join(ev.beneficiary_sectors) or 'None'} | At Risk: {', '.join(ev.at_risk_sectors) or 'Limited'}\n  - *{ev.economic_assessment}*")
        rbi = next((m for m in macros if m.code == "RBI_REPO"), None)
        cpi = next((m for m in macros if m.code == "INDIA_CPI"), None)
        fed = next((m for m in macros if m.code == "FED_RATE"), None)
        if rbi and cpi and fed:
            lines.append(f"\n**Macro Anchor**: RBI Repo {rbi.value}% | India CPI {cpi.value}% | US Fed {fed.value}%. Distinguish confirmed policy actions from speculative headlines.")
        citations.append({"label": "Macro & Geopolitical Engine Store", "timestamp": now_iso, "status": "DEMO_BASELINE"})
        return "\n".join(lines), citations

    # 5. Short-term swing trading query
    if any(k in q for k in ("swing", "5 day", "15 day", "30 day", "short term", "short-term", "breakout", "bullish technical")):
        recs = (
            db.query(Recommendation)
            .filter(Recommendation.horizon.in_(["5D", "15D", "30D"]), Recommendation.classification.in_(["STRONG BUY", "BUY"]), Recommendation.is_paper.is_(False))
            .order_by(Recommendation.technical_score.desc())
            .limit(6)
            .all()
        )
        lines = ["### Top Short-Term Swing Candidates (5D–30D)", ""]
        for r in recs:
            lines.append(f"- **{r.symbol}** ({r.horizon}) — **{r.classification}** | CMP ₹{r.current_price:,.1f} | Entry ₹{r.entry_low:,.1f}–₹{r.entry_high:,.1f} | T1 ₹{r.target_1:,.1f} | SL ₹{r.stop_loss:,.1f} | R:R **{r.risk_reward_ratio:.2f}x** | Tech {r.technical_score:.1f}/100")
        lines.append("\n*Note: Short-term setups prioritise technical momentum, liquidity, and volatility (ATR). Always honour stop-loss discipline.*")
        citations.append({"label": "AI Recommendation Ledger (Short-Term)", "timestamp": now_iso, "status": "DEMO_BASELINE"})
        return "\n".join(lines), citations

    # 6. Sector questions (renewable, defence, banking, pharma, IT, AI, emerging, institutional accumulation)
    sectors = db.query(Sector).order_by(Sector.composite_score.desc()).all()
    matched_sectors = [s for s in sectors if any(tok in q for tok in s.name.lower().split() if len(tok) > 3 and tok not in ("energy", "management", "services", "sector"))]
    if matched_sectors and len(matched_sectors) <= 4:
        lines = ["### Sector Intelligence Analysis", ""]
        for s in matched_sectors:
            lines.append(
                f"**{s.name}** — Score **{s.composite_score:.1f}/100** | Rating: **{s.sector_rating}** | Rotation: {s.rotation_phase} (RS {s.relative_strength_vs_nifty:.2f}x)\n"
                f"- Valuation: {s.valuation_assessment} ({s.valuation_pe:.1f}x vs {s.valuation_hist_avg_pe:.1f}x avg)\n"
                f"- Outlook: {s.medium_term_outlook}\n"
                f"- Policy / Geo / ESG: {s.policy_impact} {s.sustainability_outlook}\n"
                f"- Invalidation: {s.invalidation_conditions[0] if s.invalidation_conditions else 'Monitor earnings'}"
            )
        citations.append({"label": "Sector Intelligence Engine (8-Factor Model)", "timestamp": now_iso, "status": "DEMO_BASELINE"})
        return "\n".join(lines), citations

    # Default comprehensive top-down summary
    top_sec = sectors[:5]
    weak_sec = sorted(sectors, key=lambda s: s.composite_score)[:4]
    acc_sec = [s for s in sectors if s.fii_flow_bias == "ACCUMULATION" and s.dii_flow_bias == "ACCUMULATION"][:5]
    lines = [
        f"### Top-Down India Market & Sector Intelligence ({now_iso})",
        "",
        "**Most Attractive Sectors (Weighted Score):**",
        *[f"- **{s.name}** — {s.composite_score:.1f}/100 ({s.sector_rating} | {s.rotation_phase} | Val: {s.valuation_assessment})" for s in top_sec],
        "",
        "**Institutional Accumulation (FII + DII Aligned):** " + ", ".join(s.name for s in acc_sec),
        "",
        "**Sectors Facing Headwinds / Caution:**",
        *[f"- **{s.name}** — {s.composite_score:.1f}/100 ({s.sector_rating} | 1M: {s.perf_1m_pct:+.1f}%)" for s in weak_sec],
        "",
        "*Ask about any specific sector, stock comparison (e.g., 'Compare HDFCBANK and ICICIBANK'), 15-day swing setups, geopolitical risks, or your MY STOCKS holdings.*",
    ]
    citations.append({"label": "Common Intelligence Layer (Macro + 41 Sectors + 36 Equities)", "timestamp": now_iso, "status": "DEMO_BASELINE"})
    return "\n".join(lines), citations


async def answer_chat_query(db: Session, query: str, session_id: str = "default") -> dict:
    user_msg = ChatMessage(session_id=session_id, role="user", content=query, citations=[])
    db.add(user_msg)
    db.commit()

    grounded_text, citations = _build_grounded_response(db, query)

    # Optional live LLM polish if user provided LLM_API_KEY in .env (strictly grounded in DB facts)
    final_text = grounded_text
    if settings.llm_api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.llm_model}:generateContent?key={settings.llm_api_key}"
            payload = {
                "contents": [{
                    "parts": [{
                        "text": (
                            "You are an advisory-only Indian equity research analyst (NO trade execution). "
                            "Refine and clearly explain the following database-grounded answer to the user's question without inventing numbers or facts:\n\n"
                            f"USER QUESTION: {query}\n\nGROUNDED DATA:\n{grounded_text}"
                        )
                    }]
                }]
            }
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.post(url, json=payload)
                if r.status_code == 200:
                    data = r.json()
                    cand = data["candidates"][0]["content"]["parts"][0]["text"]
                    if cand:
                        final_text = cand
                        citations.append({"label": f"Synthesised via {settings.llm_model}", "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "status": "LLM_ENHANCED"})
        except Exception:
            pass

    assistant_msg = ChatMessage(session_id=session_id, role="assistant", content=final_text, citations=citations)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "id": assistant_msg.id,
        "role": "assistant",
        "content": final_text,
        "citations": citations,
        "created_at": assistant_msg.created_at.isoformat(),
    }
