"""Deterministic Indian NSE/BSE reference baseline data provider.

Provides structured, realistic reference datasets tagged explicitly as DEMO_BASELINE
so all 6 intelligence engines execute genuine quantitative math offline without
requiring broker APIs or paid keys. Swappable with licensed adapters via base.py.
"""
from __future__ import annotations

import hashlib
import math
import random
from datetime import date, datetime, timedelta, timezone

from app.providers.base import ProvenanceMeta


def _days_ago(n: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=n)


def get_provenance() -> ProvenanceMeta:
    return ProvenanceMeta.baseline("Gravity India Reference Baseline (NSE/BSE)")


def get_data_sources() -> list[dict]:
    return [
        {
            "code": "NSE_BSE_BASELINE",
            "name": "NSE/BSE Reference Market Data Adapter",
            "domain": "MARKET",
            "provider_type": "BASELINE",
            "status": "ACTIVE",
            "data_freshness": "DEMO_BASELINE",
            "quality_score": 96.0,
            "notes": "Deterministic 260-session OHLCV + delivery volume series. Ready to swap with authorised TrueData / Global Datafeeds adapter. No broker execution API.",
            "is_broker_execution": False,
        },
        {
            "code": "INDIA_FILINGS_BASELINE",
            "name": "Quarterly Fundamentals & Shareholding Feed",
            "domain": "FUNDAMENTALS",
            "provider_type": "BASELINE",
            "status": "ACTIVE",
            "data_freshness": "DEMO_BASELINE",
            "quality_score": 95.0,
            "notes": "Sector-template financials covering 8 historical quarters (Banks, Insurance, IT, Utilities, Pharma, Manufacturing). Upgradeable to XBRL/licensed feed.",
            "is_broker_execution": False,
        },
        {
            "code": "MACRO_POLICY_BASELINE",
            "name": "Global & India Macro Intelligence Feed",
            "domain": "MACRO",
            "provider_type": "BASELINE",
            "status": "ACTIVE",
            "data_freshness": "DEMO_BASELINE",
            "quality_score": 94.0,
            "notes": "Covers RBI, MOSPI, US Fed, ECB, DXY, yields, Brent, bullion, PMI, and FII/DII flows. Upgradeable to RBI DBIE / FRED API.",
            "is_broker_execution": False,
        },
        {
            "code": "NEWS_GEO_BASELINE",
            "name": "Exchange Disclosures & Geopolitical News Feed",
            "domain": "NEWS",
            "provider_type": "BASELINE",
            "status": "ACTIVE",
            "data_freshness": "DEMO_BASELINE",
            "quality_score": 92.0,
            "notes": "SHA-256 deduplicated news with confirmed-vs-speculative tagging and 8-question geopolitical assessments.",
            "is_broker_execution": False,
        },
        {
            "code": "LICENSED_REALTIME_SLOT",
            "name": "Authorised Exchange Data Vendor Slot (Optional)",
            "domain": "MARKET",
            "provider_type": "LICENSED_FEED",
            "status": "PLANNED",
            "data_freshness": "DELAYED",
            "quality_score": 0.0,
            "notes": "Placeholder interface for licensed read-only market data. Trade execution and broker login credentials are strictly prohibited by architecture.",
            "is_broker_execution": False,
        },
    ]


def get_macro_indicators() -> list[dict]:
    now = datetime.now(timezone.utc)
    return [
        # GLOBAL (14)
        {"code": "FED_RATE", "name": "US Federal Funds Rate", "region": "GLOBAL", "category": "MONETARY", "value": 3.75, "previous_value": 4.00, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Measured easing cycle supports EM liquidity and long-duration growth multiples.", "source": "Federal Reserve Reference"},
        {"code": "ECB_RATE", "name": "ECB Deposit Facility Rate", "region": "GLOBAL", "category": "MONETARY", "value": 2.25, "previous_value": 2.50, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Accommodative Eurozone rates ease financing stress and bolster industrial demand.", "source": "ECB Reference"},
        {"code": "GLOBAL_CPI", "name": "Global Headline Inflation", "region": "GLOBAL", "category": "INFLATION", "value": 2.8, "previous_value": 3.1, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Disinflation continues gradually though services wage pressure remains sticky.", "source": "IMF Global Macro Ref"},
        {"code": "US_10Y", "name": "US 10-Year Treasury Yield", "region": "GLOBAL", "category": "MONETARY", "value": 4.08, "previous_value": 4.24, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Moderating US term premia lowers equity discount rates across Indian IT and financials.", "source": "US Treasury Reference"},
        {"code": "DXY", "name": "US Dollar Index (DXY)", "region": "GLOBAL", "category": "FX", "value": 102.4, "previous_value": 104.1, "unit": "idx", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Softer dollar eases pressure on INR and attracts emerging market allocations.", "source": "ICE DXY Reference"},
        {"code": "BRENT", "name": "Brent Crude Oil", "region": "GLOBAL", "category": "COMMODITIES", "value": 74.2, "previous_value": 78.6, "unit": "$/bbl", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Range-bound crude reduces India's import bill and aids OMCs, paints, aviation, and tyres.", "source": "ICE Brent Reference"},
        {"code": "GOLD", "name": "Gold Spot Price", "region": "GLOBAL", "category": "COMMODITIES", "value": 2795.0, "previous_value": 2680.0, "unit": "$/oz", "trend": "RISING", "equity_impact": "MIXED", "commentary": "Central bank diversification and geopolitical hedging keep bullion structurally bid.", "source": "LBMA Reference"},
        {"code": "SILVER", "name": "Silver Spot Price", "region": "GLOBAL", "category": "COMMODITIES", "value": 33.4, "previous_value": 31.1, "unit": "$/oz", "trend": "RISING", "equity_impact": "MIXED", "commentary": "Solar PV and electronics demand add industrial tailwind alongside safe-haven appeal.", "source": "LBMA Reference"},
        {"code": "GLOBAL_LIQ", "name": "Global Liquidity Index (YoY)", "region": "GLOBAL", "category": "MONETARY", "value": 6.2, "previous_value": 5.1, "unit": "%", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Expanding central bank net liquidity underpins risk assets globally.", "source": "Global Liquidity Ref"},
        {"code": "GLOBAL_GDP", "name": "Global GDP Growth Forecast", "region": "GLOBAL", "category": "GROWTH", "value": 3.1, "previous_value": 3.0, "unit": "%", "trend": "STABLE", "equity_impact": "POSITIVE", "commentary": "Resilient US and India offset sluggish European manufacturing.", "source": "IMF WEO Reference"},
        {"code": "CHINA_PMI", "name": "China Manufacturing PMI", "region": "GLOBAL", "category": "GROWTH", "value": 50.3, "previous_value": 49.6, "unit": "idx", "trend": "IMPROVING", "equity_impact": "MIXED", "commentary": "Mild stimulus rebound supports metals demand but raises export competition risk in steel/chemicals.", "source": "NBS Reference"},
        {"code": "US_PMI", "name": "US ISM Manufacturing PMI", "region": "GLOBAL", "category": "GROWTH", "value": 51.1, "previous_value": 49.8, "unit": "idx", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Expansionary reading supports Indian IT discretionary spend and pharma/auto exports.", "source": "ISM Reference"},
        {"code": "GLOBAL_TRADE", "name": "Global Trade Volume Growth", "region": "GLOBAL", "category": "GROWTH", "value": 3.4, "previous_value": 2.9, "unit": "%", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "China+1 re-routing accelerates India's share in electronics and engineering goods exports.", "source": "WTO Trade Reference"},
        {"code": "EM_FLOWS", "name": "EM Equity Fund Flow Pulse", "region": "GLOBAL", "category": "FLOWS", "value": 1.8, "previous_value": -0.6, "unit": "$B/wk", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Turning positive as US rate differential narrows.", "source": "EPFR Reference"},

        # INDIA (14)
        {"code": "RBI_REPO", "name": "RBI Repo Rate", "region": "INDIA", "category": "MONETARY", "value": 5.75, "previous_value": 6.00, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Growth-supportive stance aids rate-sensitives (banks, autos, real estate) with NIM watch.", "source": "RBI Monetary Policy Ref"},
        {"code": "INDIA_CPI", "name": "India CPI Inflation (YoY)", "region": "INDIA", "category": "INFLATION", "value": 4.2, "previous_value": 4.6, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Comfortably within RBI's 4% ± 2% band, preserving room for policy flexibility.", "source": "MOSPI Reference"},
        {"code": "INDIA_WPI", "name": "India WPI Inflation (YoY)", "region": "INDIA", "category": "INFLATION", "value": 1.9, "previous_value": 2.2, "unit": "%", "trend": "FALLING", "equity_impact": "POSITIVE", "commentary": "Benign wholesale input prices defend gross margins for manufacturing and FMCG.", "source": "DPIIT Reference"},
        {"code": "INDIA_GDP", "name": "India Real GDP Growth (YoY)", "region": "INDIA", "category": "GROWTH", "value": 6.8, "previous_value": 6.6, "unit": "%", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Fastest-growing major economy anchored by public capex and rising services exports.", "source": "MOSPI Reference"},
        {"code": "INDIA_IIP", "name": "India Industrial Production (IIP)", "region": "INDIA", "category": "GROWTH", "value": 5.4, "previous_value": 4.8, "unit": "%", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Capital goods and electricity output lead industrial momentum.", "source": "MOSPI Reference"},
        {"code": "INDIA_MFG_PMI", "name": "India Manufacturing PMI", "region": "INDIA", "category": "GROWTH", "value": 57.2, "previous_value": 56.5, "unit": "idx", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Strong new orders and export bookings drive capacity expansion.", "source": "HSBC India PMI Ref"},
        {"code": "INDIA_SVC_PMI", "name": "India Services PMI", "region": "INDIA", "category": "GROWTH", "value": 59.4, "previous_value": 58.6, "unit": "idx", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Robust domestic demand and GCC/tech export expansion.", "source": "HSBC India PMI Ref"},
        {"code": "FISCAL_DEFICIT", "name": "Fiscal Deficit (% of GDP)", "region": "INDIA", "category": "FISCAL", "value": 4.4, "previous_value": 4.8, "unit": "%", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Disciplined consolidation keeps sovereign bond yields anchored while sustaining capex.", "source": "Union Budget Reference"},
        {"code": "GOV_CAPEX", "name": "Union Capex Allocation Growth", "region": "INDIA", "category": "FISCAL", "value": 11.4, "previous_value": 10.2, "unit": "%", "trend": "RISING", "equity_impact": "POSITIVE", "commentary": "Multi-year thrust across railways, defence, grid transmission, and highways.", "source": "Union Budget Reference"},
        {"code": "USDINR", "name": "USD / INR Exchange Rate", "region": "INDIA", "category": "FX", "value": 85.15, "previous_value": 85.70, "unit": "INR", "trend": "STABLE", "equity_impact": "NEUTRAL", "commentary": "Managed mild appreciation supports oil importers without hurting IT exporters materially.", "source": "RBI FBIL Reference"},
        {"code": "FX_RESERVES", "name": "India FX Reserves", "region": "INDIA", "category": "FX", "value": 688.0, "previous_value": 674.0, "unit": "$B", "trend": "RISING", "equity_impact": "POSITIVE", "commentary": "Over 11 months of import cover insulates India from external shocks.", "source": "RBI Weekly Stats Ref"},
        {"code": "FII_FLOW", "name": "FII Net Equity Flow (MTD)", "region": "INDIA", "category": "FLOWS", "value": 9850.0, "previous_value": -6420.0, "unit": "₹ Cr", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Foreign inflows turning constructive toward large-cap banks, telecom, and electronics.", "source": "NSDL/CDSL Reference"},
        {"code": "DII_FLOW", "name": "DII Net Equity Flow (MTD)", "region": "INDIA", "category": "FLOWS", "value": 24600.0, "previous_value": 21800.0, "unit": "₹ Cr", "trend": "IMPROVING", "equity_impact": "POSITIVE", "commentary": "Structural SIP inflows continue absorbing volatility and anchoring domestic liquidity.", "source": "NSE/AMFI Reference"},
        {"code": "CREDIT_GROWTH", "name": "Bank Non-Food Credit Growth", "region": "INDIA", "category": "MONETARY", "value": 12.6, "previous_value": 12.1, "unit": "%", "trend": "STABLE", "equity_impact": "POSITIVE", "commentary": "Healthy corporate capex and retail secured demand; unsecured pace moderated by RBI.", "source": "RBI Sectoral Credit Ref"},
    ]


def get_geopolitical_events() -> list[dict]:
    return [
        {
            "slug": "china-plus-one-electronics-tariffs",
            "title": "Escalating Tech & Electronics Tariff Re-alignment Across Asia",
            "epistemic_status": "CONFIRMED",
            "severity": "HIGH",
            "what_happened": "Major Western economies finalised stepped tariff adjustments on select Chinese semiconductors, solar modules, and consumer electronics assemblies, incentivising supply-chain diversification.",
            "affected_regions": ["United States", "China", "European Union", "India", "Vietnam"],
            "affected_industries": ["Semiconductor & Electronics", "Solar Energy", "Battery & Energy Storage", "Telecom Hardware"],
            "beneficiary_sectors": ["Semiconductor and Electronics", "Solar Energy", "Telecommunications", "Logistics"],
            "at_risk_sectors": ["Chemicals", "Consumer Durables"],
            "short_term_impact": "Volatile input sourcing for firms dependent on Chinese PCBs and APIs; order inquiry surge for Indian EMS players.",
            "long_term_impact": "Structural acceleration of India's electronics manufacturing ecosystem backed by PLI schemes and domestic value addition.",
            "affected_companies": ["DIXON", "KAYNES", "BEL", "RELIANCE"],
            "economic_assessment": "Net positive for Indian electronics exporters over 12–36 months, but short-term margin compression risk exists where local component ecosystems remain immature.",
            "net_india_bias": "POSITIVE",
            "source": "WTO / Commerce Ministry Policy Briefs (Ref)",
            "event_date": _days_ago(2),
        },
        {
            "slug": "red-sea-maritime-rerouting",
            "title": "Persistent Maritime Route Adjustments Around Middle East Chokepoints",
            "epistemic_status": "CONFIRMED",
            "severity": "MEDIUM",
            "what_happened": "Container carriers continue routing select Europe-bound vessels around southern Africa, elevating transit times and marine insurance premia versus pre-2024 averages.",
            "affected_regions": ["Middle East", "Europe", "India West Coast"],
            "affected_industries": ["Shipping & Ports", "Specialty Chemicals", "Textiles", "Automotive Exports"],
            "beneficiary_sectors": ["Defence and Aerospace", "Logistics", "Oil and Gas"],
            "at_risk_sectors": ["Chemicals", "Specialty Chemicals", "Aviation"],
            "short_term_impact": "10–14 day longer export cycles and elevated freight costs for chemical and engineering exporters.",
            "long_term_impact": "Heightened focus on resilient near-shoring, domestic port automation, and strategic petroleum reserves.",
            "affected_companies": ["PIIND", "SRF", "INDIGO", "LT"],
            "economic_assessment": "Not a blanket negative: well-capitalised logistics operators and domestic-facing firms absorb disruption better than low-margin commodity exporters.",
            "net_india_bias": "MIXED",
            "source": "UNCTAD / Maritime Trade Bulletin (Ref)",
            "event_date": _days_ago(5),
        },
        {
            "slug": "europe-defence-procurement-cycle",
            "title": "NATO & Indo-Pacific Defence Modernisation & Export Co-Production",
            "epistemic_status": "CONFIRMED",
            "severity": "HIGH",
            "what_happened": "Multiple European and Southeast Asian nations expanded multi-year defence budgets and initiated co-production MOUs covering radar, ammunition, and naval platforms with Indian entities.",
            "affected_regions": ["India", "European Union", "Southeast Asia", "Middle East"],
            "affected_industries": ["Defence and Aerospace", "Naval Shipbuilding", "Avionics & Radar"],
            "beneficiary_sectors": ["Defence and Aerospace", "Semiconductor and Electronics", "Steel and Metals"],
            "at_risk_sectors": ["Aviation"],
            "short_term_impact": "Expanded order-book visibility and strong institutional sentiment in Indian DPSUs and private aerospace suppliers.",
            "long_term_impact": "India transitions from net importer toward credible regional defence exporter; execution timelines and component imports remain watch items.",
            "affected_companies": ["HAL", "BEL", "MAZDOCK", "LT"],
            "economic_assessment": "Strong structural tailwind, though elevated valuations require disciplined entry and monitoring of delivery milestones rather than chasing news spikes.",
            "net_india_bias": "POSITIVE",
            "source": "MoD India / SIPRI Policy Tracker (Ref)",
            "event_date": _days_ago(4),
        },
        {
            "slug": "critical-minerals-battery-export-controls",
            "title": "Emerging Export Licensing Risks on Refined Battery Minerals",
            "epistemic_status": "EMERGING_RISK",
            "severity": "MEDIUM",
            "what_happened": "Key producing nations signaled tighter environmental and export-quota reviews for processed lithium, graphite, and rare earth magnets used in EV drivetrains and grid batteries.",
            "affected_regions": ["China", "Australia", "South America", "India"],
            "affected_industries": ["Electric Vehicles", "Battery and Energy Storage", "Renewable Energy", "Automotive"],
            "beneficiary_sectors": ["Battery and Energy Storage", "Mining", "Waste Management"],
            "at_risk_sectors": ["Electric Vehicles", "Automotive", "Wind Energy"],
            "short_term_impact": "Potential raw-material cost volatility and supply qualification delays for EV OEMs.",
            "long_term_impact": "Accelerates investment in sodium-ion alternatives, battery recycling, and India's Critical Mineral Mission.",
            "affected_companies": ["TATAMOTORS", "M&M", "TATAPOWER"],
            "economic_assessment": "Emerging supply-side risk: favours diversified OEMs with multi-vendor contracts and recycling partnerships.",
            "net_india_bias": "MIXED",
            "source": "IEA Critical Minerals Outlook (Ref)",
            "event_date": _days_ago(6),
        },
        {
            "slug": "eu-cbam-carbon-border-phasein",
            "title": "EU Carbon Border Adjustment Mechanism (CBAM) Reporting Tightening",
            "epistemic_status": "CONFIRMED",
            "severity": "MEDIUM",
            "what_happened": "European importers began transitioning from transitional reporting to verified embedded-emissions liability pricing for steel, aluminium, and fertilisers.",
            "affected_regions": ["European Union", "India", "Global Exporters"],
            "affected_industries": ["Steel and Metals", "Cement", "Fertilisers", "Renewable Energy"],
            "beneficiary_sectors": ["Renewable Energy", "Solar Energy", "Power and Utilities", "Water Management"],
            "at_risk_sectors": ["Steel and Metals", "Mining", "Cement"],
            "short_term_impact": "Higher compliance and audit costs for blast-furnace steel exporters targeting the EU.",
            "long_term_impact": "Rewards Indian manufacturers investing early in green hydrogen, captive solar/wind power, and electric arc furnaces.",
            "affected_companies": ["TATASTEEL", "ULTRACEMCO", "NTPC", "SUZLON"],
            "economic_assessment": "Creates clear ESG winners vs laggards within heavy industry; penalises high-carbon producers lacking transition capex.",
            "net_india_bias": "MIXED",
            "source": "European Commission CBAM Briefing (Ref)",
            "event_date": _days_ago(9),
        },
        {
            "slug": "us-pharma-biosecure-speculation",
            "title": "Unconfirmed Speculation on Expanded US Pharma Supply-Chain Reshoring",
            "epistemic_status": "SPECULATIVE",
            "severity": "LOW",
            "what_happened": "Industry reports cite legislative discussions proposing expanded funding for allied-nation biologics and API sourcing, though final bill language and timelines remain unconfirmed.",
            "affected_regions": ["United States", "India", "China"],
            "affected_industries": ["Pharmaceuticals", "Biotechnology", "Specialty Chemicals"],
            "beneficiary_sectors": ["Pharmaceuticals", "Biotechnology", "Specialty Chemicals"],
            "at_risk_sectors": [],
            "short_term_impact": "Sentiment lift in CDMO/CRAMS names; risk of whipsaw if legislative progress stalls.",
            "long_term_impact": "If enacted, could meaningfully expand contract manufacturing revenue for USFDA-compliant Indian sites.",
            "affected_companies": ["SUNPHARMA", "DRREDDY", "PIIND"],
            "economic_assessment": "Strictly SPECULATIVE — do NOT treat as a confirmed earnings catalyst until final statutory passage.",
            "net_india_bias": "POSITIVE",
            "source": "Global Healthcare Policy Monitor (Ref)",
            "event_date": _days_ago(1),
        },
    ]


# 41 Sectors covering every single sector requested in Section 4 of the Master Project Prompt
# Columns: slug, name, group, benchmark, is_emerging, is_cyclical, is_defensive,
#          8 scores: (macro, policy, geo, growth, tech, esg, fin, mom_val),
#          (p1w, p1m, p3m, p1y, rs_nifty, fii, dii, vol_ratio, phase, pe, hist_pe, val_label, esg_risk, rec_horizon)
_SECTOR_SPECS = [
    ("banking-financials", "Banking and Financial Services", "Financials", "NIFTY BANK", False, True, False, (82, 76, 70, 74, 72, 68, 86, 78), (1.4, 3.8, 7.2, 16.5, 1.04, "ACCUMULATION", "ACCUMULATION", 1.18, "LEADING", 15.8, 17.6, "UNDERVALUED", "LOW", "1Y")),
    ("insurance", "Insurance", "Financials", "NIFTY FIN SERVICE", False, False, True, (76, 74, 68, 78, 66, 72, 82, 72), (0.9, 2.6, 5.8, 19.2, 1.02, "NEUTRAL", "ACCUMULATION", 1.06, "IMPROVING", 68.0, 72.0, "FAIR", "LOW", "LONG_TERM")),
    ("information-technology", "Information Technology", "Technology", "NIFTY IT", False, False, True, (78, 70, 74, 72, 88, 82, 88, 68), (1.8, 4.9, 9.4, 21.0, 1.07, "ACCUMULATION", "NEUTRAL", 1.24, "IMPROVING", 27.4, 25.8, "FAIR", "LOW", "180D")),
    ("artificial-intelligence", "Artificial Intelligence", "Technology", "NIFTY IT", True, False, False, (80, 82, 76, 92, 96, 76, 72, 58), (2.4, 6.2, 14.1, 34.5, 1.15, "ACCUMULATION", "ACCUMULATION", 1.42, "LEADING", 42.0, 34.0, "STRETCHED", "LOW", "LONG_TERM")),
    ("semiconductor-electronics", "Semiconductor and Electronics", "Technology", "NIFTY INDIA MFG", True, True, False, (82, 94, 88, 92, 92, 74, 70, 62), (2.1, 5.8, 13.6, 42.0, 1.18, "ACCUMULATION", "ACCUMULATION", 1.38, "LEADING", 48.0, 35.0, "EXPENSIVE", "MODERATE", "1Y")),
    ("defence-aerospace", "Defence and Aerospace", "Industrials", "NIFTY INDIA DEFENCE", True, False, False, (78, 95, 92, 88, 82, 62, 80, 56), (1.2, 3.1, 8.5, 38.4, 1.12, "NEUTRAL", "ACCUMULATION", 1.29, "LEADING", 44.5, 29.0, "EXPENSIVE", "MODERATE", "LONG_TERM")),
    ("renewable-energy", "Renewable Energy", "Energy & Green", "NIFTY ENERGY", True, False, False, (80, 92, 82, 90, 84, 96, 68, 66), (1.6, 4.4, 10.2, 29.0, 1.09, "ACCUMULATION", "ACCUMULATION", 1.26, "LEADING", 32.0, 26.5, "STRETCHED", "LOW", "LONG_TERM")),
    ("solar-energy", "Solar Energy", "Energy & Green", "NIFTY ENERGY", True, True, False, (78, 94, 84, 92, 82, 96, 66, 60), (1.9, 5.1, 11.8, 35.2, 1.11, "ACCUMULATION", "ACCUMULATION", 1.31, "LEADING", 35.0, 28.0, "STRETCHED", "LOW", "1Y")),
    ("wind-energy", "Wind Energy", "Energy & Green", "NIFTY ENERGY", True, True, False, (74, 88, 76, 84, 78, 94, 62, 62), (0.8, 2.2, 4.8, 26.5, 1.01, "NEUTRAL", "ACCUMULATION", 1.14, "IMPROVING", 33.5, 27.0, "STRETCHED", "LOW", "180D")),
    ("electric-vehicles", "Electric Vehicles", "Mobility", "NIFTY AUTO", True, True, False, (76, 86, 64, 88, 88, 90, 68, 64), (1.1, 2.9, 6.4, 24.8, 1.03, "ACCUMULATION", "NEUTRAL", 1.15, "IMPROVING", 29.5, 25.0, "FAIR", "LOW", "LONG_TERM")),
    ("battery-energy-storage", "Battery and Energy Storage", "Energy & Green", "NIFTY INDIA MFG", True, True, False, (76, 88, 68, 90, 86, 92, 60, 62), (1.5, 3.6, 8.9, 31.0, 1.08, "ACCUMULATION", "ACCUMULATION", 1.21, "IMPROVING", 38.0, 30.0, "STRETCHED", "MODERATE", "LONG_TERM")),
    ("power-utilities", "Power and Utilities", "Energy & Green", "NIFTY POWER", False, False, True, (80, 86, 76, 80, 72, 74, 78, 74), (1.3, 3.5, 7.6, 22.4, 1.06, "ACCUMULATION", "ACCUMULATION", 1.16, "LEADING", 19.2, 18.0, "FAIR", "MODERATE", "1Y")),
    ("oil-gas", "Oil and Gas", "Energy & Green", "NIFTY OIL & GAS", False, True, False, (70, 66, 60, 58, 56, 44, 78, 72), (-0.4, 1.1, -2.3, 8.5, 0.94, "NEUTRAL", "NEUTRAL", 0.96, "WEAKENING", 11.4, 11.8, "UNDERVALUED", "HIGH", "90D")),
    ("infrastructure", "Infrastructure", "Industrials", "NIFTY INFRA", False, True, False, (84, 92, 78, 82, 68, 64, 76, 70), (1.5, 4.1, 8.1, 23.6, 1.06, "ACCUMULATION", "ACCUMULATION", 1.22, "LEADING", 26.8, 24.0, "FAIR", "MODERATE", "1Y")),
    ("construction", "Construction", "Industrials", "NIFTY INFRA", False, True, False, (78, 86, 74, 76, 60, 58, 68, 68), (0.6, 1.8, 4.4, 18.2, 0.99, "NEUTRAL", "ACCUMULATION", 1.04, "IMPROVING", 22.4, 21.5, "FAIR", "MODERATE", "180D")),
    ("cement", "Cement", "Materials", "NIFTY COMMODITIES", False, True, False, (74, 72, 68, 68, 58, 52, 74, 58), (-0.7, -1.4, 2.1, 9.2, 0.95, "DISTRIBUTION", "NEUTRAL", 0.92, "LAGGING", 34.5, 29.0, "STRETCHED", "HIGH", "180D")),
    ("steel-metals", "Steel and Metals", "Materials", "NIFTY METAL", False, True, False, (68, 64, 54, 62, 56, 46, 70, 62), (0.4, -0.8, 1.9, 11.4, 0.96, "NEUTRAL", "DISTRIBUTION", 1.02, "WEAKENING", 14.2, 13.5, "FAIR", "HIGH", "90D")),
    ("mining", "Mining", "Materials", "NIFTY METAL", False, True, False, (66, 68, 58, 60, 52, 42, 74, 64), (-0.3, -1.1, 0.6, 12.1, 0.95, "NEUTRAL", "NEUTRAL", 0.94, "LAGGING", 12.8, 12.0, "FAIR", "HIGH", "90D")),
    ("pharmaceuticals", "Pharmaceuticals", "Healthcare", "NIFTY PHARMA", False, False, True, (80, 80, 78, 78, 76, 78, 84, 76), (1.7, 4.6, 10.4, 27.8, 1.10, "ACCUMULATION", "ACCUMULATION", 1.25, "LEADING", 29.8, 28.5, "FAIR", "LOW", "1Y")),
    ("healthcare", "Healthcare", "Healthcare", "NIFTY HEALTHCARE", False, False, True, (82, 78, 78, 82, 78, 82, 82, 72), (1.4, 3.9, 9.1, 28.5, 1.08, "ACCUMULATION", "ACCUMULATION", 1.19, "LEADING", 36.2, 32.0, "FAIR", "LOW", "LONG_TERM")),
    ("biotechnology", "Biotechnology", "Healthcare", "NIFTY PHARMA", True, False, False, (76, 82, 76, 84, 88, 80, 68, 64), (1.1, 2.8, 7.3, 22.9, 1.04, "ACCUMULATION", "NEUTRAL", 1.12, "IMPROVING", 40.5, 36.0, "STRETCHED", "LOW", "LONG_TERM")),
    ("hospitals", "Hospitals", "Healthcare", "NIFTY HEALTHCARE", False, False, True, (82, 76, 80, 86, 76, 82, 80, 68), (1.2, 3.4, 8.8, 31.2, 1.09, "ACCUMULATION", "ACCUMULATION", 1.17, "LEADING", 46.0, 38.0, "STRETCHED", "LOW", "LONG_TERM")),
    ("chemicals", "Chemicals", "Materials", "NIFTY 500", False, True, False, (62, 60, 52, 60, 64, 52, 66, 50), (-1.2, -2.9, -4.6, -3.5, 0.88, "DISTRIBUTION", "NEUTRAL", 0.88, "LAGGING", 30.8, 26.0, "STRETCHED", "HIGH", "90D")),
    ("specialty-chemicals", "Specialty Chemicals", "Materials", "NIFTY 500", False, True, False, (68, 68, 60, 70, 72, 58, 72, 58), (-0.5, 0.4, -1.8, 4.2, 0.92, "NEUTRAL", "ACCUMULATION", 0.95, "IMPROVING", 35.4, 32.0, "FAIR", "MODERATE", "180D")),
    ("fmcg", "FMCG", "Consumer", "NIFTY FMCG", False, False, True, (72, 68, 72, 64, 58, 76, 86, 60), (-0.8, -1.6, -2.9, 3.8, 0.90, "DISTRIBUTION", "NEUTRAL", 0.89, "LAGGING", 42.6, 41.0, "STRETCHED", "LOW", "180D")),
    ("consumer-durables", "Consumer Durables", "Consumer", "NIFTY CONSR DURBL", False, True, False, (76, 78, 70, 78, 72, 68, 76, 62), (0.9, 2.3, 4.9, 19.6, 1.01, "NEUTRAL", "ACCUMULATION", 1.08, "IMPROVING", 49.0, 42.0, "EXPENSIVE", "LOW", "180D")),
    ("retail", "Retail", "Consumer", "NIFTY CONSR DURBL", False, True, False, (78, 68, 74, 82, 74, 68, 74, 58), (0.5, 1.9, 5.2, 26.1, 1.03, "NEUTRAL", "ACCUMULATION", 1.11, "LEADING", 62.0, 52.0, "EXPENSIVE", "LOW", "1Y")),
    ("telecommunications", "Telecommunications", "Communication", "NIFTY 500", False, False, True, (80, 78, 78, 78, 84, 74, 76, 76), (1.6, 4.2, 8.7, 29.4, 1.09, "ACCUMULATION", "ACCUMULATION", 1.24, "LEADING", 38.0, 34.0, "FAIR", "LOW", "1Y")),
    ("real-estate", "Real Estate", "Property", "NIFTY REALTY", False, True, False, (80, 74, 74, 80, 62, 62, 72, 66), (1.1, 3.2, 6.1, 21.8, 1.03, "ACCUMULATION", "NEUTRAL", 1.13, "IMPROVING", 34.0, 30.0, "STRETCHED", "MODERATE", "180D")),
    ("logistics", "Logistics", "Industrials", "NIFTY INFRA", False, True, False, (78, 84, 72, 78, 74, 66, 74, 70), (0.8, 2.5, 5.9, 17.5, 1.02, "NEUTRAL", "ACCUMULATION", 1.09, "IMPROVING", 25.0, 24.0, "FAIR", "MODERATE", "1Y")),
    ("railways", "Railways", "Industrials", "NIFTY INFRA", True, False, False, (78, 92, 82, 84, 72, 80, 76, 58), (0.5, 1.4, 3.8, 24.0, 1.00, "NEUTRAL", "ACCUMULATION", 1.10, "WEAKENING", 37.5, 25.0, "EXPENSIVE", "LOW", "1Y")),
    ("aviation", "Aviation", "Mobility", "NIFTY 500", False, True, False, (76, 72, 64, 82, 66, 52, 68, 72), (1.3, 3.7, 7.4, 25.6, 1.05, "ACCUMULATION", "NEUTRAL", 1.14, "LEADING", 24.0, 23.0, "FAIR", "HIGH", "90D")),
    ("automotive", "Automotive", "Mobility", "NIFTY AUTO", False, True, False, (78, 78, 68, 76, 78, 70, 80, 72), (1.0, 2.7, 5.3, 18.4, 1.01, "ACCUMULATION", "ACCUMULATION", 1.12, "IMPROVING", 21.8, 22.5, "UNDERVALUED", "MODERATE", "1Y")),
    ("agriculture", "Agriculture", "Agri & Food", "NIFTY 500", False, False, True, (70, 76, 72, 66, 62, 74, 64, 62), (0.2, 1.1, 2.8, 9.4, 0.96, "NEUTRAL", "NEUTRAL", 0.96, "IMPROVING", 18.5, 19.0, "FAIR", "MODERATE", "180D")),
    ("fertilisers", "Fertilisers", "Agri & Food", "NIFTY 500", False, True, False, (68, 74, 60, 62, 54, 56, 66, 56), (-0.6, -0.9, -1.5, 6.2, 0.91, "DISTRIBUTION", "NEUTRAL", 0.87, "LAGGING", 16.2, 15.0, "FAIR", "HIGH", "90D")),
    ("food-processing", "Food Processing", "Agri & Food", "NIFTY FMCG", False, False, True, (74, 76, 74, 74, 64, 74, 72, 62), (0.3, 1.3, 3.1, 13.8, 0.98, "NEUTRAL", "ACCUMULATION", 0.99, "IMPROVING", 36.0, 34.0, "FAIR", "LOW", "1Y")),
    ("tourism-hospitality", "Tourism and Hospitality", "Consumer", "NIFTY 500", False, True, False, (78, 72, 74, 80, 66, 68, 74, 68), (0.9, 2.4, 6.2, 23.1, 1.04, "ACCUMULATION", "NEUTRAL", 1.10, "LEADING", 38.5, 35.0, "FAIR", "MODERATE", "180D")),
    ("education", "Education", "Services", "NIFTY 500", False, False, True, (68, 66, 72, 64, 70, 74, 62, 54), (-0.4, -1.2, -2.1, 2.4, 0.90, "DISTRIBUTION", "NEUTRAL", 0.86, "LAGGING", 24.0, 25.0, "FAIR", "LOW", "1Y")),
    ("water-management", "Water Management", "Sustainability", "NIFTY INFRA", True, False, False, (76, 86, 80, 82, 72, 96, 66, 68), (1.1, 2.9, 6.8, 22.7, 1.04, "ACCUMULATION", "ACCUMULATION", 1.13, "IMPROVING", 27.5, 24.0, "FAIR", "LOW", "LONG_TERM")),
    ("waste-management", "Waste Management", "Sustainability", "NIFTY 500", True, False, False, (74, 82, 78, 80, 70, 96, 64, 64), (0.7, 2.1, 5.1, 19.3, 1.01, "NEUTRAL", "ACCUMULATION", 1.06, "IMPROVING", 29.0, 25.0, "FAIR", "LOW", "LONG_TERM")),
    ("data-centers-digital-infra", "Data Centers and Digital Infra", "Technology", "NIFTY INFRA", True, False, False, (82, 86, 78, 92, 94, 72, 74, 66), (1.8, 5.0, 11.4, 33.8, 1.13, "ACCUMULATION", "ACCUMULATION", 1.33, "LEADING", 36.5, 29.0, "STRETCHED", "MODERATE", "LONG_TERM")),
]


def get_sectors() -> list[dict]:
    out = []
    for spec in _SECTOR_SPECS:
        slug, name, group, benchmark, is_emerging, is_cyclical, is_defensive, scores, mkt = spec
        macro, policy, geo, growth, tech, esg, fin, mom = scores
        p1w, p1m, p3m, p1y, rs, fii, dii, vol_r, phase, pe, hist_pe, val_label, esg_risk, rec_h = mkt
        out.append({
            "slug": slug,
            "name": name,
            "parent_group": group,
            "benchmark_index": benchmark,
            "is_emerging": is_emerging,
            "is_cyclical": is_cyclical,
            "is_defensive": is_defensive,
            "market_size_note": f"Key constituent of India's {group} equity universe tracked via {benchmark}.",
            "description": f"Comprehensive tracking of Indian listed companies in {name}, evaluated across macro, policy, geopolitical, growth, innovation, sustainability, financial health, and valuation pillars.",
            "macro_score": float(macro),
            "gov_policy_score": float(policy),
            "global_geo_score": float(geo),
            "industry_growth_score": float(growth),
            "tech_innovation_score": float(tech),
            "sustainability_score": float(esg),
            "financial_strength_score": float(fin),
            "momentum_valuation_score": float(mom),
            "perf_1w_pct": p1w,
            "perf_1m_pct": p1m,
            "perf_3m_pct": p3m,
            "perf_1y_pct": p1y,
            "relative_strength_vs_nifty": rs,
            "fii_flow_bias": fii,
            "dii_flow_bias": dii,
            "volume_ratio_20d": vol_r,
            "rotation_phase": phase,
            "valuation_pe": pe,
            "valuation_hist_avg_pe": hist_pe,
            "valuation_assessment": val_label,
            "esg_risk_level": esg_risk,
            "recommended_horizon": rec_h,
            "short_term_outlook": f"{'Constructive momentum with institutional interest' if phase in ('LEADING', 'IMPROVING') else 'Consolidating; selective stock picking advised'} ({p1m:+.1f}% 1M vs Nifty).",
            "medium_term_outlook": f"6–12M visibility anchored by {'strong order/demand cycle' if growth >= 78 else 'steady normalisation'}; valuation is {val_label.lower()}.",
            "long_term_outlook": f"{'Structural multi-year compounding theme' if (growth + policy + esg) / 3 >= 78 else 'Cyclical or mature compounder requiring disciplined entry valuations'}.",
            "key_drivers": [
                f"{'Strong' if policy >= 80 else 'Steady'} Union Budget, PLI & regulatory framework alignment",
                f"Industry demand score at {growth}/100 with domestic capex/consumption support",
                f"FII bias: {fii.title()} | DII bias: {dii.title()} | Relative Strength: {rs:.2f}x",
            ],
            "major_risks": [
                f"Valuation currently {val_label.lower()} ({pe:.1f}x P/E vs {hist_pe:.1f}x historical average)" if pe > hist_pe else "Macro slowdown or margin pressure could delay earnings rerating",
                "Global supply-chain, commodity, or currency volatility",
                f"ESG / transition exposure rated {esg_risk}",
            ],
            "geopolitical_impact": f"Global & geopolitical resilience scored {geo}/100. {'Direct beneficiary of China+1 and domestic self-reliance.' if geo >= 78 else 'Exposed to global trade, commodity prices, or export tariff shifts.'}",
            "policy_impact": f"Policy support score {policy}/100. {'High priority in national capex, PLI, and strategic manufacturing plans.' if policy >= 82 else 'Moderate regulatory sensitivity; monitor tax and subsidy changes.'}",
            "sustainability_outlook": f"Sustainability score {esg}/100 ({esg_risk} ESG risk). {'Direct enabler of decarbonisation and resource efficiency.' if esg >= 80 else 'Requires ongoing emissions, water, and compliance monitoring.'}",
            "upgrade_conditions": [
                "Sustained earnings upgrade cycle across top 3 sector constituents",
                f"Relative strength climbing above {max(rs + 0.05, 1.08):.2f}x Nifty 50 on expanding delivery volume",
                "Valuation cooling toward historical mean without fundamental deterioration",
            ],
            "invalidation_conditions": [
                "Sharp adverse policy/tax/tariff reversal affecting sector margins",
                "Consecutive quarters of margin contraction or rising leverage",
                f"Breakdown in FII/DII institutional support ({phase} failing into LAGGING)",
            ],
        })
    return out


# 36 flagship NSE stocks mapped to sectors
# (symbol, name, sector_slug, sub_sector, mcap_cr, tier, template, tags, price, drift, vol, mgmt, gov, sust,
#  rev_g, ebitda_m, npm, eps_g, roe, roce, d_e, pe, fwd_pe, pb, peg, ev_ebitda, div_y, prom, pledge, fii, dii, sector_extra, moat)
_STOCK_SPECS = [
    ("HDFCBANK", "HDFC Bank Ltd", "banking-financials", "Private Sector Bank", 1320000, "LARGE", "BANK", ["LEADER", "UNDERVALUED", "STRUCTURAL_GROWTH"], 1785.0, 0.0007, 0.013, 90, 92, 78, 14.5, 42.0, 22.8, 15.2, 16.4, 15.0, 0.0, 18.2, 16.1, 2.5, 1.2, 0.0, 1.2, 0.0, 0.0, 47.2, 34.5, {"nim_pct": 3.48, "gnpa_pct": 1.33, "nnpa_pct": 0.41, "car_pct": 19.3, "casa_pct": 35.8}, "Largest private sector banking franchise with unmatched liability scale and prudent underwriting."),
    ("ICICIBANK", "ICICI Bank Ltd", "banking-financials", "Private Sector Bank", 945000, "LARGE", "BANK", ["LEADER", "MOMENTUM", "STRUCTURAL_GROWTH"], 1345.0, 0.0010, 0.014, 92, 92, 78, 16.8, 45.0, 24.4, 17.6, 18.2, 16.2, 0.0, 18.8, 16.7, 3.1, 1.07, 0.0, 0.8, 0.0, 0.0, 45.1, 41.2, {"nim_pct": 4.27, "gnpa_pct": 1.97, "nnpa_pct": 0.42, "car_pct": 16.6, "casa_pct": 40.6}, "Best-in-class digital underwriting, balanced corporate/retail mix, and industry-leading RoA."),
    ("SBIN", "State Bank of India", "banking-financials", "PSU Bank", 765000, "LARGE", "BANK", ["LEADER", "UNDERVALUED", "POLICY_BENEFICIARY"], 858.0, 0.0008, 0.018, 82, 84, 72, 13.2, 38.0, 19.5, 14.8, 18.6, 14.5, 0.0, 10.6, 9.6, 1.65, 0.72, 0.0, 1.7, 57.5, 0.0, 11.4, 23.6, {"nim_pct": 3.14, "gnpa_pct": 2.13, "nnpa_pct": 0.53, "car_pct": 14.2, "casa_pct": 40.0}, "Systemically pivotal PSU lender trading at attractive valuation with clean corporate asset cycle."),
    ("BAJFINANCE", "Bajaj Finance Ltd", "banking-financials", "NBFC", 465000, "LARGE", "BANK", ["LEADER", "STRUCTURAL_GROWTH"], 7520.0, 0.0006, 0.017, 90, 90, 74, 25.4, 48.0, 25.1, 21.2, 20.5, 13.8, 3.2, 26.5, 21.8, 4.9, 1.25, 0.0, 0.5, 54.7, 0.0, 20.8, 15.6, {"nim_pct": 9.8, "gnpa_pct": 1.06, "nnpa_pct": 0.46, "car_pct": 21.7, "aum_growth_pct": 28.0}, "Dominant omnichannel consumer lending franchise with rapid cross-sell flywheels."),
    ("SBILIFE", "SBI Life Insurance Co", "insurance", "Life Insurance", 174000, "LARGE", "INSURANCE", ["LEADER", "STRUCTURAL_GROWTH"], 1740.0, 0.0005, 0.015, 86, 88, 76, 18.2, 14.0, 5.2, 16.5, 14.2, 14.2, 0.0, 71.0, 60.0, 10.2, 2.2, 0.0, 0.2, 55.4, 0.0, 24.8, 15.2, {"solvency_ratio": 2.04, "vnb_margin_pct": 26.9, "persistency_13m_pct": 86.2}, "Industry-lowest cost ratio and vast SBI bancassurance distribution moat."),

    ("TCS", "Tata Consultancy Services", "information-technology", "IT Services", 1560000, "LARGE", "IT", ["LEADER", "STRUCTURAL_GROWTH"], 4310.0, 0.0006, 0.013, 94, 96, 86, 7.8, 26.8, 19.8, 9.4, 51.2, 62.4, 0.08, 29.8, 26.8, 15.4, 2.6, 20.5, 1.5, 71.8, 0.0, 12.6, 11.4, {"attrition_pct": 12.3, "tcv_usd_bn": 9.6, "digital_share_pct": 42.0}, "Global tier-1 IT powerhouse with best-in-class operating margins, FCF conversion, and Tata governance."),
    ("INFY", "Infosys Ltd", "information-technology", "IT Services", 795000, "LARGE", "IT", ["LEADER", "MOMENTUM"], 1920.0, 0.0009, 0.015, 92, 95, 88, 8.6, 24.2, 17.6, 10.8, 32.4, 41.2, 0.09, 27.6, 24.9, 8.6, 2.2, 18.8, 2.3, 14.6, 0.0, 33.4, 38.2, {"attrition_pct": 12.8, "tcv_usd_bn": 7.8, "ai_pipeline_pct": 28.0}, "Strong enterprise GenAI platform (Topaz), large-deal wins, and generous payout policy."),
    ("HCLTECH", "HCL Technologies Ltd", "information-technology", "IT Services & ER&D", 505000, "LARGE", "IT", ["LEADER", "UNDERVALUED", "MOMENTUM"], 1865.0, 0.0010, 0.015, 88, 90, 82, 9.4, 22.8, 15.4, 11.5, 24.8, 30.6, 0.08, 26.2, 23.4, 6.9, 2.0, 16.5, 2.9, 60.8, 0.0, 18.8, 15.4, {"attrition_pct": 12.9, "erd_share_pct": 16.2, "tcv_usd_bn": 2.4}, "Balanced mix of resilient software products, ER&D, and cloud infrastructure services."),
    ("PERSISTENT", "Persistent Systems Ltd", "artificial-intelligence", "Digital & AI Engineering", 92500, "MID", "IT", ["EMERGING_LEADER", "MOMENTUM", "STRUCTURAL_GROWTH"], 6010.0, 0.0014, 0.022, 88, 89, 78, 21.8, 17.9, 12.4, 24.5, 26.8, 32.1, 0.06, 54.0, 44.5, 14.8, 1.9, 36.2, 0.6, 30.7, 0.0, 24.2, 26.4, {"attrition_pct": 11.8, "top10_client_pct": 41.0, "ai_projects_pct": 34.0}, "High-velocity AI-led software engineering leader with consecutive quarters of industry-beating growth."),

    ("DIXON", "Dixon Technologies (India)", "semiconductor-electronics", "Electronics Manufacturing (EMS)", 98000, "MID", "GENERAL", ["LEADER", "POLICY_BENEFICIARY", "MOMENTUM"], 16350.0, 0.0015, 0.026, 86, 86, 72, 62.5, 4.1, 2.3, 68.0, 28.4, 34.2, 0.14, 86.0, 58.0, 32.0, 1.3, 46.0, 0.1, 32.9, 0.0, 21.8, 22.9, {"pli_verticals": 5, "order_book_years": 2.8}, "India's largest electronics contract manufacturer capturing mobile, IT hardware, and display PLI waves."),
    ("KAYNES", "Kaynes Technology India", "semiconductor-electronics", "OSAT & High-Tech EMS", 41200, "MID", "GENERAL", ["EMERGING_LEADER", "POLICY_BENEFICIARY", "STRUCTURAL_GROWTH"], 6440.0, 0.0016, 0.029, 85, 84, 70, 54.0, 15.2, 10.6, 58.0, 16.8, 18.4, 0.28, 92.0, 62.0, 14.2, 1.5, 58.0, 0.0, 57.8, 0.0, 14.6, 12.1, {"osat_capex_cr": 3300, "order_book_cr": 5400}, "High-margin industrial, aerospace, and semiconductor OSAT innovator."),

    ("HAL", "Hindustan Aeronautics Ltd", "defence-aerospace", "Aerospace & Defence", 312000, "LARGE", "GENERAL", ["LEADER", "POLICY_BENEFICIARY", "STRUCTURAL_GROWTH"], 4660.0, 0.0009, 0.021, 86, 88, 66, 14.6, 29.8, 24.1, 19.2, 26.4, 34.0, 0.0, 34.8, 29.2, 9.6, 1.8, 26.5, 0.8, 71.6, 0.0, 11.9, 9.6, {"order_book_cr": 120000, "book_to_bill": 3.8}, "Monopoly indigenous combat aircraft and helicopter OEM with multi-year order backlog."),
    ("BEL", "Bharat Electronics Ltd", "defence-aerospace", "Defence Electronics", 232000, "LARGE", "GENERAL", ["LEADER", "POLICY_BENEFICIARY", "MOMENTUM"], 318.0, 0.0011, 0.020, 88, 89, 70, 18.4, 26.4, 20.8, 22.4, 28.2, 37.5, 0.0, 41.2, 34.5, 11.8, 1.7, 30.8, 0.7, 51.1, 0.0, 17.5, 22.1, {"order_book_cr": 76000, "indigenisation_pct": 85.0}, "Core radar, missile electronics, and EW supplier with zero debt and strong execution track record."),
    ("MAZDOCK", "Mazagon Dock Shipbuilders", "defence-aerospace", "Naval Shipbuilding", 98000, "MID", "GENERAL", ["LEADER", "POLICY_BENEFICIARY"], 2440.0, 0.0006, 0.029, 82, 85, 62, 22.0, 22.5, 21.8, 26.0, 33.4, 43.2, 0.0, 36.4, 30.0, 11.6, 1.4, 27.2, 1.1, 84.8, 0.0, 3.2, 2.8, {"order_book_cr": 39000, "navy_sub_pipeline": 6}, "Premier Indian naval yard constructing submarines and stealth destroyers."),

    ("NTPC", "NTPC Ltd", "power-utilities", "Power Generation & Green Energy", 368000, "LARGE", "UTILITY", ["LEADER", "UNDERVALUED", "POLICY_BENEFICIARY"], 380.0, 0.0007, 0.016, 84, 86, 74, 9.8, 29.5, 12.2, 12.4, 13.6, 10.4, 1.42, 16.4, 14.2, 2.15, 1.25, 9.8, 2.2, 51.1, 0.0, 18.2, 26.4, {"plf_pct": 77.8, "renewable_target_gw": 60.0}, "Largest utility pivoting rapidly to 60 GW renewables while regulated thermal provides steady cash flows."),
    ("TATAPOWER", "Tata Power Co Ltd", "renewable-energy", "Integrated Green Power", 142000, "LARGE", "UTILITY", ["LEADER", "STRUCTURAL_GROWTH"], 444.0, 0.0008, 0.019, 86, 90, 88, 12.6, 20.4, 6.9, 15.8, 12.8, 11.2, 1.54, 31.8, 26.4, 3.9, 1.8, 14.2, 0.5, 46.9, 0.0, 9.6, 16.8, {"solar_epc_gw": 6.2, "ev_chargers": 5800}, "Integrated solar manufacturing, utility-scale RE, rooftop EPC, and EV charging leader."),
    ("SUZLON", "Suzlon Energy Ltd", "wind-energy", "Wind Turbines & O&M", 88000, "MID", "UTILITY", ["EMERGING_LEADER", "POLICY_BENEFICIARY"], 64.5, 0.0009, 0.032, 74, 72, 92, 52.0, 16.8, 14.1, 48.0, 29.2, 24.8, 0.05, 58.0, 39.0, 18.5, 1.2, 42.0, 0.0, 13.2, 0.0, 22.8, 9.4, {"order_book_gw": 5.1, "om_margin_pct": 38.0}, "Turnaround domestic wind OEM with net-cash balance sheet and sticky annuity O&M revenue."),
    ("POWERGRID", "Power Grid Corp of India", "power-utilities", "Power Transmission", 308000, "LARGE", "UTILITY", ["LEADER", "UNDERVALUED", "POLICY_BENEFICIARY"], 332.0, 0.0008, 0.014, 86, 88, 80, 7.6, 85.4, 34.2, 8.8, 18.2, 13.4, 1.38, 18.8, 17.2, 3.3, 1.9, 9.4, 3.4, 51.3, 0.0, 28.9, 16.2, {"transmission_share_pct": 85.0, "capex_pipeline_cr": 180000}, "Grid backbone essential to connect 500 GW renewables; predictable regulated RoE + dividend yield."),

    ("RELIANCE", "Reliance Industries Ltd", "oil-gas", "Energy, Telecom & Retail", 1840000, "LARGE", "GENERAL", ["LEADER", "STRUCTURAL_GROWTH"], 1360.0, 0.0005, 0.014, 88, 86, 70, 9.2, 18.4, 8.1, 10.6, 9.8, 10.2, 0.42, 24.8, 21.4, 2.2, 1.7, 11.4, 0.4, 50.3, 0.0, 21.2, 17.4, {"jio_arpu": 203.0, "new_energy_capex_cr": 75000}, "Diversified conglomerate with Jio telecom pricing power, organised retail scale, and new energy optionality."),
    ("LT", "Larsen & Toubro Ltd", "infrastructure", "EPC, Infra & Defence", 518000, "LARGE", "GENERAL", ["LEADER", "POLICY_BENEFICIARY", "STRUCTURAL_GROWTH"], 3765.0, 0.0009, 0.015, 92, 92, 74, 16.4, 10.8, 6.2, 18.8, 16.2, 14.8, 0.72, 33.4, 27.6, 5.6, 1.6, 19.2, 0.8, 0.0, 0.0, 22.4, 39.8, {"order_book_cr": 510000, "intl_share_pct": 38.0}, "India's premier infrastructure, power grid, green hydrogen, and defence engineering bellwether."),
    ("ULTRACEMCO", "UltraTech Cement Ltd", "cement", "Building Materials", 342000, "LARGE", "GENERAL", ["LEADER"], 11840.0, 0.0003, 0.015, 90, 90, 62, 5.8, 18.2, 9.4, 6.2, 11.8, 14.2, 0.19, 44.5, 34.8, 5.4, 2.8, 23.8, 0.6, 60.0, 0.0, 17.8, 13.6, {"capacity_mtpa": 156.0, "green_power_pct": 31.0}, "Dominant pan-India cement leader gaining share via organic and inorganic consolidation."),
    ("TATASTEEL", "Tata Steel Ltd", "steel-metals", "Integrated Steel", 186000, "LARGE", "GENERAL", ["LEADER"], 149.0, 0.0002, 0.022, 82, 84, 58, 3.4, 11.4, 3.2, 8.5, 7.6, 9.2, 0.94, 22.0, 14.5, 2.0, 1.5, 8.6, 2.4, 33.2, 0.0, 19.6, 23.4, {"india_ebitda_t": 14800, "uk_eaf_transition": 1.0}, "Low-cost domestic integrated steel operations offset by European transition capex."),

    ("SUNPHARMA", "Sun Pharmaceutical Ind.", "pharmaceuticals", "Specialty & Generics Pharma", 448000, "LARGE", "PHARMA", ["LEADER", "MOMENTUM", "STRUCTURAL_GROWTH"], 1868.0, 0.0011, 0.013, 90, 90, 80, 11.8, 28.4, 21.2, 16.4, 17.8, 21.4, 0.05, 37.8, 31.6, 6.4, 1.9, 25.4, 0.8, 54.5, 0.0, 17.9, 19.2, {"specialty_rev_pct": 21.0, "rd_pct_sales": 7.2}, "Global dermatology and specialty pharma franchise insulating margins from generic price erosion."),
    ("DRREDDY", "Dr. Reddy's Laboratories", "pharmaceuticals", "Global Generics & API", 112000, "LARGE", "PHARMA", ["UNDERVALUED", "LEADER"], 1342.0, 0.0007, 0.015, 88, 90, 82, 12.4, 27.6, 18.8, 13.8, 19.2, 24.5, 0.08, 19.4, 17.8, 3.6, 1.35, 11.8, 0.6, 26.6, 0.0, 29.4, 22.1, {"us_rev_pct": 46.0, "rd_pct_sales": 8.1}, "Reasonable valuation, clean balance sheet, and expanding biosimilars/GLP-1 readiness."),
    ("APOLLOHOSP", "Apollo Hospitals Enterprise", "hospitals", "Healthcare Delivery & Digital", 104000, "LARGE", "PHARMA", ["LEADER", "STRUCTURAL_GROWTH"], 7230.0, 0.0009, 0.016, 90, 90, 82, 14.8, 14.2, 6.4, 26.5, 17.4, 16.8, 0.42, 69.0, 52.0, 13.2, 2.1, 32.0, 0.2, 29.3, 1.4, 44.2, 20.6, {"arpo_b_inr": 59500, "occupancy_pct": 68.0}, "Integrated hospital network, diagnostics, and Apollo 24/7 digital healthcare moat."),

    ("PIIND", "PI Industries Ltd", "specialty-chemicals", "Agrochem CSM & Pharma", 64800, "MID", "GENERAL", ["LEADER", "UNDERVALUED"], 4270.0, 0.0005, 0.018, 90, 92, 76, 10.6, 27.4, 21.8, 11.2, 19.4, 25.2, 0.02, 34.6, 29.8, 6.8, 2.1, 23.4, 0.4, 46.1, 0.0, 19.2, 25.8, {"csm_export_pct": 78.0, "order_book_usd_bn": 1.6}, "High-IP innovator-focused CSM platform expanding into pharma CDMO."),
    ("SRF", "SRF Ltd", "specialty-chemicals", "Fluorochemicals & Packaging", 72500, "LARGE", "GENERAL", ["EMERGING_LEADER"], 2445.0, 0.0004, 0.018, 86, 88, 68, 8.2, 19.8, 10.4, 12.4, 12.2, 13.8, 0.41, 46.2, 34.5, 6.1, 2.4, 21.6, 0.3, 50.3, 0.0, 18.4, 16.2, {"specialty_share_pct": 48.0, "capex_cycle_peak": 1.0}, "Complex fluorine chemistry platform positioned for cyclical recovery as destocking concludes."),

    ("HINDUNILVR", "Hindustan Unilever Ltd", "fmcg", "Staples & Home Care", 564000, "LARGE", "GENERAL", ["LEADER"], 2400.0, 0.0001, 0.011, 92, 95, 84, 3.2, 23.8, 17.2, 4.1, 20.6, 27.8, 0.02, 53.0, 48.5, 11.0, 4.2, 37.5, 1.8, 61.9, 0.0, 11.8, 14.2, {"volume_growth_pct": 3.0, "rural_recovery": 1.0}, "Cash-generative defensive staple leader facing soft near-term urban volume trends."),
    ("TITAN", "Titan Company Ltd", "consumer-durables", "Jewellery, Watches & Eyewear", 312000, "LARGE", "GENERAL", ["LEADER", "STRUCTURAL_GROWTH"], 3515.0, 0.0006, 0.016, 92, 94, 78, 18.5, 10.8, 7.2, 14.2, 34.5, 22.8, 0.85, 76.0, 61.0, 28.0, 3.1, 48.0, 0.3, 52.9, 0.0, 18.2, 11.4, {"tanishq_share_pct": 8.2, "stores_count": 3180}, "Iconic organised jewellery share-gainer backed by Tata brand trust."),
    ("TRENT", "Trent Ltd", "retail", "Apparel & Value Fashion", 242000, "LARGE", "GENERAL", ["EMERGING_LEADER", "MOMENTUM"], 6810.0, 0.0012, 0.024, 90, 92, 74, 41.2, 16.2, 10.4, 48.0, 32.8, 28.4, 0.35, 118.0, 88.0, 46.0, 2.4, 72.0, 0.1, 37.0, 0.0, 26.8, 14.2, {"zudio_stores": 620, "sssg_pct": 14.0}, "Hyper-efficient fast-fashion (Zudio) store economics with strong execution, priced at a steep multiple."),

    ("BHARTIARTL", "Bharti Airtel Ltd", "telecommunications", "Digital Connectivity & Cloud", 982000, "LARGE", "GENERAL", ["LEADER", "MOMENTUM", "STRUCTURAL_GROWTH"], 1648.0, 0.0011, 0.014, 90, 88, 76, 15.2, 53.6, 12.8, 34.0, 19.6, 14.4, 1.85, 48.0, 34.0, 9.6, 1.4, 11.8, 0.5, 53.1, 0.0, 24.8, 19.4, {"arpu_inr": 233.0, "capex_intensity": 19.5}, "Duopoly telecom compounder converting 5G capex peaks into rising FCF and ARPU expansion."),
    ("DLF", "DLF Ltd", "real-estate", "Luxury & Commercial Realty", 214000, "LARGE", "GENERAL", ["LEADER"], 864.0, 0.0007, 0.021, 84, 84, 72, 17.8, 31.2, 42.0, 22.0, 8.8, 7.6, 0.12, 58.0, 44.0, 5.2, 2.1, 46.0, 0.6, 74.1, 0.0, 16.4, 5.8, {"pre_sales_cr": 19500, "annuity_rent_cr": 5100}, "Trophy NCR residential landbank paired with stable commercial office rental annuities."),
    ("M&M", "Mahindra & Mahindra Ltd", "automotive", "SUVs, Tractors & EVs", 378000, "LARGE", "GENERAL", ["LEADER", "MOMENTUM", "STRUCTURAL_GROWTH"], 3045.0, 0.0011, 0.017, 90, 90, 78, 14.6, 14.8, 9.2, 19.5, 19.8, 17.2, 0.12, 26.8, 22.8, 5.1, 1.35, 18.4, 0.7, 18.5, 0.0, 41.2, 26.4, {"suv_order_backlog": 165000, "tractor_share_pct": 42.5}, "Dominant SUV & tractor franchise leading India's electric SUV launch pipeline."),
    ("TATAMOTORS", "Tata Motors Ltd", "automotive", "PV, EV, CV & JLR", 312000, "LARGE", "GENERAL", ["UNDERVALUED", "POLICY_BENEFICIARY"], 848.0, 0.0004, 0.022, 86, 86, 80, 7.4, 13.6, 5.8, 11.2, 24.6, 19.4, 0.68, 10.4, 9.8, 2.8, 0.92, 5.4, 0.7, 42.6, 0.0, 20.4, 16.8, {"ev_pv_share_pct": 66.0, "jlr_net_debt_gbp_bn": 1.2}, "Rapid deleveraging and India EV leadership trading at discounted global auto multiples."),
    ("IRCTC", "IRCTC Ltd", "railways", "Rail Ticketing & Catering", 67200, "MID", "GENERAL", ["LEADER", "POLICY_BENEFICIARY"], 840.0, 0.0003, 0.019, 82, 84, 80, 11.4, 34.8, 27.6, 13.6, 38.4, 51.2, 0.02, 52.0, 44.5, 19.6, 3.1, 39.2, 1.1, 62.4, 0.0, 7.8, 14.2, {"online_share_pct": 84.0, "convenience_margin_pct": 82.0}, "Asset-light monopoly rail digital ticketing and tourism ecosystem."),
    ("INDIGO", "InterGlobe Aviation Ltd", "aviation", "Domestic & Intl Airline", 174000, "LARGE", "GENERAL", ["LEADER", "MOMENTUM"], 4510.0, 0.0009, 0.021, 86, 86, 56, 16.8, 24.2, 11.4, 18.0, 42.0, 21.8, 2.1, 22.8, 19.4, 19.2, 1.2, 10.2, 0.0, 49.3, 0.0, 24.6, 17.8, {"dom_share_pct": 63.0, "fleet_count": 410}, "Unrivalled Indian domestic aviation scale benefiting from benign Brent crude and intl route expansion."),
]


def get_stocks() -> list[dict]:
    out = []
    for idx, s in enumerate(_STOCK_SPECS):
        (
            sym, name, sec_slug, sub_sec, mcap, tier, tmpl, tags, price, drift, vol,
            mgmt, gov, sust, rev_g, ebitda_m, npm, eps_g, roe, roce, d_e, pe, fwd_pe,
            pb, peg, ev_ebitda, div_y, prom, pledge, fii, dii, extra, moat,
        ) = s
        out.append({
            "symbol": sym,
            "exchange": "NSE",
            "market": "INDIA",
            "isin": f"INE{100 + idx:03d}A010{idx % 90 + 10:02d}",
            "name": name,
            "sector_slug": sec_slug,
            "sub_sector": sub_sec,
            "market_cap_cr": float(mcap),
            "market_cap_tier": tier,
            "sector_template": tmpl,
            "discovery_tags": tags,
            "base_price": float(price),
            "drift": drift,
            "volatility": vol,
            "beta": round(0.75 + (vol - 0.011) * 28, 2),
            "management_quality_score": float(mgmt),
            "governance_score": float(gov),
            "sustainability_score": float(sust),
            "business_summary": moat,
            "competitive_moat": moat,
            "key_catalysts": [
                f"YoY revenue growth of {rev_g:.1f}% and EPS growth of {eps_g:.1f}%",
                f"Return profile: ROE {roe:.1f}% / ROCE {roce:.1f}%",
                f"Institutional ownership: FII {fii:.1f}% + DII {dii:.1f}%",
            ],
            "key_risks": [
                f"Valuation check: P/E {pe:.1f}x (Forward {fwd_pe:.1f}x)" if pe > 38 else "Cyclical demand or macro rate shifts may impact near-term multiples",
                f"Leverage monitor: Debt-to-Equity at {d_e:.2f}x" if d_e > 0.7 else "Execution delays or input-cost inflation",
                "Broader market drawdown risk and foreign flow volatility",
            ],
            "latest_metrics": {
                "rev_g": rev_g,
                "ebitda_m": ebitda_m,
                "npm": npm,
                "eps_g": eps_g,
                "roe": roe,
                "roce": roce,
                "d_e": d_e,
                "pe": pe,
                "fwd_pe": fwd_pe,
                "pb": pb,
                "peg": peg,
                "ev_ebitda": ev_ebitda,
                "div_y": div_y,
                "prom": prom,
                "pledge": pledge,
                "fii": fii,
                "dii": dii,
                "sector_extra": extra,
            },
        })
    return out


def generate_ohlcv_bars(
    symbol: str,
    target_price: float,
    days: int = 260,
    drift: float = 0.0007,
    vol: float = 0.017,
) -> list[dict]:
    """Generate deterministic, realistic NSE trading-day OHLCV bars anchored to target_price."""
    seed = int(hashlib.sha256(symbol.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    bench_rng = random.Random(20261228)

    # Generate trading dates ending on the most recent weekday <= today
    today = date.today()
    dates: list[date] = []
    cur = today
    while len(dates) < days:
        if cur.weekday() < 5:
            dates.append(cur)
        cur -= timedelta(days=1)
    dates.reverse()

    # Build raw close series & nifty benchmark series
    bench_series = [23200.0]
    for _ in range(1, days):
        b_ret = 0.00045 + bench_rng.gauss(0, 0.0085)
        bench_series.append(bench_series[-1] * math.exp(b_ret))

    raw = [100.0]
    wave_phase = rng.uniform(0, 2 * math.pi)
    for i in range(1, days):
        cycle = 0.0018 * math.sin(i / 21.0 + wave_phase)
        shock = rng.gauss(drift + cycle, vol)
        raw.append(max(raw[-1] * math.exp(shock), 10.0))

    scale = target_price / raw[-1]
    base_vol = int(max(120_000, min(14_000_000, 120_000_000 / max(target_price, 25.0))))

    bars = []
    for i, d in enumerate(dates):
        close = round(raw[i] * scale, 2)
        prev = round(raw[i - 1] * scale, 2) if i > 0 else round(close * (1 - rng.uniform(-0.01, 0.01)), 2)
        open_p = round(prev * (1 + rng.gauss(0, vol * 0.35)), 2)
        intraday_range = abs(rng.gauss(vol * 1.15, vol * 0.4))
        high = round(max(open_p, close) * (1 + intraday_range * 0.55), 2)
        low = round(min(open_p, close) * (1 - intraday_range * 0.55), 2)
        low = max(low, 0.5)
        move_boost = 1.0 + min(abs(close - prev) / max(prev, 1) * 18, 2.2)
        volume = int(base_vol * rng.uniform(0.62, 1.48) * move_boost)
        delivery_pct = round(max(24.0, min(78.0, 50.0 + rng.gauss(4.0 if close > prev else -3.0, 9.0))), 1)
        bars.append({
            "bar_date": d,
            "open": open_p,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
            "delivery_pct": delivery_pct,
            "benchmark_close": round(bench_series[i], 2),
        })
    return bars


def generate_8_quarters(symbol: str, market_cap_cr: float, m: dict, template: str) -> list[dict]:
    """Generate 8 consistent quarterly records ending Q2FY27."""
    seed = int(hashlib.sha256(f"q-{symbol}".encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    periods = ["Q3FY25", "Q4FY25", "Q1FY26", "Q2FY26", "Q3FY26", "Q4FY26", "Q1FY27", "Q2FY27"]

    # Back-solve approximate quarterly net profit from mcap / PE
    annual_pat = max(market_cap_cr / max(m["pe"], 6.0), 80.0)
    latest_pat = annual_pat / 4.0
    latest_rev = latest_pat / max(m["npm"] / 100.0, 0.025)
    latest_ebitda = latest_rev * (m["ebitda_m"] / 100.0)
    latest_eps = round(max(2.5, (m["pb"] * 4.5 + rng.uniform(0.8, 3.0)) * (m["pe"] / 25.0)), 2)

    records = []
    for i, period in enumerate(periods):
        steps_back = len(periods) - 1 - i
        g_factor = (1 + m["rev_g"] / 100.0 / 4.0) ** (-steps_back)
        p_factor = (1 + m["eps_g"] / 100.0 / 4.0) ** (-steps_back)
        noise = 1 + rng.uniform(-0.025, 0.025)

        rev = round(latest_rev * g_factor * noise, 1)
        pat = round(latest_pat * p_factor * noise, 1)
        ebitda = round(latest_ebitda * (g_factor * 0.6 + p_factor * 0.4) * noise, 1)
        ebitda_m = round(m["ebitda_m"] - steps_back * rng.uniform(-0.15, 0.28), 1)
        npm = round(m["npm"] - steps_back * rng.uniform(-0.12, 0.22), 1)
        rev_g_yoy = round(m["rev_g"] + rng.uniform(-2.2, 2.2) - steps_back * 0.2, 1)
        eps_g_yoy = round(m["eps_g"] + rng.uniform(-2.8, 2.8) - steps_back * 0.2, 1)
        ocf = round(pat * rng.uniform(0.85, 1.38), 1)
        fcf = round(ocf * rng.uniform(0.42, 0.85), 1)

        records.append({
            "period": period,
            "period_type": "QUARTERLY",
            "is_latest": i == len(periods) - 1,
            "sector_template": template,
            "revenue_cr": rev,
            "revenue_growth_yoy": rev_g_yoy,
            "ebitda_cr": ebitda,
            "ebitda_margin_pct": max(2.0, ebitda_m),
            "operating_margin_pct": max(1.5, round(ebitda_m - 2.4, 1)),
            "net_profit_cr": pat,
            "eps": round(max(0.5, latest_eps * p_factor * noise), 2),
            "eps_growth_yoy": eps_g_yoy,
            "roe_pct": round(m["roe"] - steps_back * 0.12, 1),
            "roce_pct": round(m["roce"] - steps_back * 0.10, 1),
            "debt_to_equity": m["d_e"],
            "interest_coverage": round(max(2.0, 22.0 / max(m["d_e"] + 0.18, 0.3)), 1),
            "ocf_cr": ocf,
            "fcf_cr": fcf,
            "working_capital_days": round(rng.uniform(22.0, 74.0), 0),
            "current_ratio": round(rng.uniform(1.3, 2.6), 2),
            "sector_specific_metrics": m["sector_extra"],
            "promoter_holding_pct": m["prom"],
            "promoter_pledge_pct": m["pledge"],
            "fii_holding_pct": round(m["fii"] - steps_back * rng.uniform(-0.15, 0.18), 1),
            "dii_holding_pct": round(m["dii"] - steps_back * rng.uniform(-0.18, 0.12), 1),
            "pe_ratio": m["pe"],
            "forward_pe": m["fwd_pe"],
            "pb_ratio": m["pb"],
            "peg_ratio": m["peg"],
            "ev_ebitda": m["ev_ebitda"],
            "dividend_yield_pct": m["div_y"],
            "price_to_sales": round(max(0.6, m["pe"] * (m["npm"] / 100.0)), 2),
            "peer_median_pe": round(m["pe"] * rng.uniform(0.92, 1.15), 1),
            "hist_5y_avg_pe": round(m["pe"] * rng.uniform(0.88, 1.12), 1),
        })
    return records


def get_news_items() -> list[dict]:
    items = [
        ("HDFCBANK & ICICIBANK Lead Q2 Credit-Deposit Ratio Improvement", "Both tier-1 private banks reported disciplined deposit accretion and benign slippages, reinforcing sector asset quality resilience.", "RESULTS", "POSITIVE", 0.72, "HIGH", True, "NSE Corporate Disclosures (Ref)", ["Banking and Financial Services"], ["HDFCBANK", "ICICIBANK"], 0),
        ("BEL Secures ₹4,200 Cr Radar & Electronic Warfare Defence Order", "Bharat Electronics announced multi-year domestic defence electronics orders lifting total backlog past ₹76,000 Cr.", "ORDER_WIN", "POSITIVE", 0.85, "HIGH", True, "BSE Filing Announcement (Ref)", ["Defence and Aerospace", "Semiconductor and Electronics"], ["BEL", "HAL"], 1),
        ("Union Ministry Expands Electronics Component PLI Guidelines", "Additional incentive slabs approved for printed circuit boards, camera modules, and semiconductor packaging facilities.", "POLICY", "POSITIVE", 0.80, "HIGH", True, "PIB / MeitY Release (Ref)", ["Semiconductor and Electronics", "Solar Energy"], ["DIXON", "KAYNES"], 1),
        ("Persistent Systems Expands Enterprise GenAI Partnership Across BFSI", "Management commentary points to accelerating AI modernisation deals in North American banking clients with stable margins.", "SECTOR", "POSITIVE", 0.68, "MEDIUM", True, "Exchange Investor Presentation (Ref)", ["Artificial Intelligence", "Information Technology"], ["PERSISTENT", "INFY", "TCS"], 2),
        ("Sun Pharma Specialty Dermatology Portfolio Posts Strong US Traction", "Specialty revenues expanded faster than core generics, supporting EBITDA margin durability near 28%.", "RESULTS", "POSITIVE", 0.74, "HIGH", True, "NSE Corporate Disclosures (Ref)", ["Pharmaceuticals", "Healthcare"], ["SUNPHARMA", "DRREDDY"], 2),
        ("EU CBAM Verified Emissions Audits Raise Costs for Steel Exporters", "Domestic blast-furnace producers face higher compliance outlay on European shipments until green-steel capacity scales.", "GEOPOLITICAL", "NEGATIVE", -0.52, "MEDIUM", True, "European Commission Trade Feed (Ref)", ["Steel and Metals", "Cement"], ["TATASTEEL", "ULTRACEMCO"], 3),
        ("Bharti Airtel ARPU Climbs on Postpaid & Data Pack Upgrades", "Free cash flow generation strengthened sharply as 5G radio rollout capex moderated year-on-year.", "RESULTS", "POSITIVE", 0.76, "HIGH", True, "BSE Filing Announcement (Ref)", ["Telecommunications"], ["BHARTIARTL"], 3),
        ("India Solar & Transmission Capex Pipeline Surpasses FY27 Target Pace", "Central Electricity Authority reports record grid-scale renewable tendering paired with high-voltage transmission corridors.", "POLICY", "POSITIVE", 0.79, "HIGH", True, "Ministry of Power Release (Ref)", ["Renewable Energy", "Solar Energy", "Power and Utilities"], ["NTPC", "TATAPOWER", "POWERGRID", "SUZLON"], 4),
        ("FMCG Urban Demand Soft While Rural Volumes Show Gradual Recovery", "Staples majors note stable input costs but cautious urban discretionary spending weighing on near-term volume prints.", "SECTOR", "NEUTRAL", -0.15, "MEDIUM", True, "Financial Press Summary (Ref)", ["FMCG", "Food Processing"], ["HINDUNILVR"], 4),
        ("Chemical Sector Faces Chinese Supply Overcapacity Pressure", "Agrochemical and basic chemical spreads remain compressed despite early signs of inventory stabilisation in specialty CSM.", "SECTOR", "NEGATIVE", -0.58, "HIGH", True, "Global Chemicals Weekly (Ref)", ["Chemicals", "Specialty Chemicals"], ["PIIND", "SRF"], 5),
        ("Larsen & Toubro Wins Mega Grid & Middle East Water Infra Package", "New EPC mandate deepens international order diversity and sustains multi-year revenue visibility.", "ORDER_WIN", "POSITIVE", 0.73, "HIGH", True, "NSE Corporate Disclosures (Ref)", ["Infrastructure", "Water Management", "Construction"], ["LT"], 5),
        ("Mahindra & Mahindra Electric SUV Bookings Cross Early Milestone", "Born-electric platform demand reinforces EV SUV leadership while tractor cycle improves on reservoir levels.", "SECTOR", "POSITIVE", 0.70, "MEDIUM", True, "Company Sales Disclosure (Ref)", ["Automotive", "Electric Vehicles"], ["M&M", "TATAMOTORS"], 6),
        ("Market Speculation Around Potential US Pharma Reshoring Incentives", "Unconfirmed policy discussions circulated regarding allied-nation API sourcing; official statutory draft not yet tabled.", "GEOPOLITICAL", "POSITIVE", 0.35, "LOW", False, "Global Policy Wire (Unconfirmed)", ["Pharmaceuticals", "Biotechnology"], ["SUNPHARMA", "DRREDDY"], 1),
        ("RBI Commentary Signals Comfortable Systemic Liquidity Ahead of Q4", "Central bank reiterated inflation anchor while maintaining growth-supportive liquidity operations for credit expansion.", "MACRO", "POSITIVE", 0.62, "HIGH", True, "RBI Press Release (Ref)", ["Banking and Financial Services", "Real Estate", "Automotive"], ["HDFCBANK", "SBIN", "BAJFINANCE", "DLF"], 0),
        ("Apollo Hospitals Confirms 1,500-Bed Capacity Addition Roadmap", "Brownfield and greenfield hospital expansion targets Tier-1/Tier-2 clusters with improving ARPOB mix.", "CORPORATE_ACTION", "POSITIVE", 0.66, "MEDIUM", True, "BSE Filing Announcement (Ref)", ["Hospitals", "Healthcare"], ["APOLLOHOSP"], 6),
        ("IndiGo Fleet Expansion & Soft Brent Support Margin Cushion", "Benign aviation turbine fuel spreads and resilient domestic load factors mitigate select international route diversions.", "SECTOR", "POSITIVE", 0.58, "MEDIUM", True, "DGCA / Exchange Release (Ref)", ["Aviation", "Oil and Gas"], ["INDIGO"], 3),
    ]
    out = []
    for title, summary, cat, sent, score, impact, confirmed, src, sectors, syms, days_back in items:
        h = hashlib.sha256(f"{title}|{src}".encode("utf-8")).hexdigest()
        out.append({
            "content_hash": h,
            "title": title,
            "summary": summary,
            "category": cat,
            "sentiment": sent,
            "sentiment_score": score,
            "impact_level": impact,
            "is_confirmed": confirmed,
            "source": src,
            "source_url": "",
            "affected_sectors": sectors,
            "affected_symbols": syms,
            "published_at": _days_ago(days_back),
        })
    return out
