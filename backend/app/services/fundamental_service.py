"""Engine 3: Sector-aware Fundamental Analysis Engine."""
from __future__ import annotations


def _clamp(val: float, lo: float = 10.0, hi: float = 98.0) -> float:
    return round(max(lo, min(hi, val)), 1)


def score_fundamental(record: dict, management_score: float = 80.0, governance_score: float = 82.0) -> tuple[float, str, list[str]]:
    """Evaluate company fundamentals using sector-specific metric templates.

    Banks/NBFCs prioritise NIM, GNPA, CAR, RoA/ROE rather than D/E or EV/EBITDA.
    Insurance prioritises solvency ratio & VNB margin.
    Utilities tolerate higher D/E given regulated cash flows.
    """
    tmpl = record.get("sector_template", "GENERAL")
    extra = record.get("sector_specific_metrics") or {}
    flags: list[str] = []

    rev_g = float(record.get("revenue_growth_yoy", 0))
    eps_g = float(record.get("eps_growth_yoy", 0))
    roe = float(record.get("roe_pct", 0))
    roce = float(record.get("roce_pct", 0))
    d_e = float(record.get("debt_to_equity", 0))
    pe = float(record.get("pe_ratio", 20))
    pb = float(record.get("pb_ratio", 3))
    peg = float(record.get("peg_ratio", 1.5))
    hist_pe = float(record.get("hist_5y_avg_pe", pe))
    pledge = float(record.get("promoter_pledge_pct", 0))
    ocf = float(record.get("ocf_cr", 0))
    pat = float(record.get("net_profit_cr", 1))
    ebitda_m = float(record.get("ebitda_margin_pct", 0))

    # 1. Growth (0-100)
    growth_s = _clamp(42.0 + rev_g * 1.45 + eps_g * 1.15)
    if rev_g >= 18 and eps_g >= 18:
        flags.append("STRONG_EARNINGS_ACCELERATION")
    elif rev_g < 5:
        flags.append("MUTED_TOPLINE_GROWTH")

    # 2. Profitability / Return Quality (0-100)
    if tmpl == "BANK":
        nim = float(extra.get("nim_pct", 3.5))
        gnpa = float(extra.get("gnpa_pct", 2.0))
        car = float(extra.get("car_pct", 15.0))
        prof_s = _clamp(35.0 + roe * 2.1 + (nim - 2.8) * 10.0 - gnpa * 4.5 + (car - 12.0) * 1.8)
        if gnpa <= 2.2:
            flags.append("CLEAN_ASSET_QUALITY")
        if car >= 15.0:
            flags.append("STRONG_CAPITAL_ADEQUACY")
    elif tmpl == "INSURANCE":
        solvency = float(extra.get("solvency_ratio", 1.8))
        vnb_m = float(extra.get("vnb_margin_pct", 22.0))
        prof_s = _clamp(36.0 + roe * 1.6 + vnb_m * 1.4 + (solvency - 1.5) * 20.0)
        if solvency >= 1.9:
            flags.append("HEALTHY_SOLVENCY_MARGIN")
    elif tmpl == "UTILITY":
        prof_s = _clamp(38.0 + roe * 2.3 + roce * 1.8 + min(ebitda_m, 65) * 0.25)
    else:
        prof_s = _clamp(30.0 + roe * 1.5 + roce * 1.35 + min(ebitda_m, 40) * 0.55)

    # 3. Balance Sheet & Cash Flow Quality (0-100)
    if tmpl in ("BANK", "INSURANCE"):
        bs_s = _clamp(78.0 - pledge * 3.0 + (governance_score - 75.0) * 0.6)
    elif tmpl == "UTILITY":
        # Utilities carry regulated project debt naturally
        bs_s = _clamp(84.0 - max(0.0, d_e - 1.6) * 20.0 - pledge * 2.5)
    else:
        bs_s = _clamp(88.0 - d_e * 22.0 - pledge * 3.5)
        if d_e <= 0.15:
            flags.append("LOW_OR_ZERO_DEBT")
        elif d_e > 1.2:
            flags.append("ELEVATED_LEVERAGE")

    if tmpl not in ("BANK", "INSURANCE") and pat > 0:
        if ocf / pat < 0.7:
            bs_s = _clamp(bs_s - 10.0)
            flags.append("CASH_FLOW_MISMATCH_WATCH")
        elif ocf / pat >= 1.05:
            bs_s = _clamp(bs_s + 6.0)
            flags.append("STRONG_OCF_CONVERSION")

    if pledge > 5.0:
        flags.append("PROMOTER_PLEDGE_RISK")
    elif pledge == 0.0:
        flags.append("ZERO_PROMOTER_PLEDGE")

    # 4. Valuation (0-100) — never confuse high growth with cheap valuation
    val_s = 65.0
    if tmpl == "BANK":
        val_s = _clamp(92.0 - (pb - 1.2) * 14.0 - (pe - 10.0) * 1.1)
    else:
        rel_hist = pe / max(hist_pe, 5.0)
        val_s = _clamp(85.0 - max(0.0, pe - 18.0) * 0.75 - max(0.0, peg - 1.2) * 16.0 - (rel_hist - 1.0) * 22.0)

    if val_s >= 72:
        val_label = "UNDERVALUED"
        flags.append("ATTRACTIVE_VALUATION")
    elif val_s >= 50:
        val_label = "FAIR"
    elif val_s >= 34:
        val_label = "STRETCHED"
        flags.append("STRETCHED_VALUATION")
    else:
        val_label = "EXPENSIVE"
        flags.append("HIGH_VALUATION_RISK")

    gov_s = _clamp((management_score + governance_score) / 2.0 - pledge * 2.0)

    total = _clamp(
        0.25 * growth_s
        + 0.25 * prof_s
        + 0.20 * bs_s
        + 0.18 * val_s
        + 0.12 * gov_s
    )
    return total, val_label, flags
