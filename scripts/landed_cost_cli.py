#!/usr/bin/env python3
"""
2026 U.S. & Cross-Border Landed Cost, Tariff Stacking, 13-Tier NMFC LTL Density,
and 5-Channel E-Commerce Margin CLI + Dataset Verifier.

Zero third-party dependencies (Python 3.9+ standard library only).
Grounded in statutory customs rules (19 CFR Part 152, 19 CFR § 24.23 MPF,
19 CFR § 24.24 HMF, USTR Section 301 Lists 1-4A, EU/UK CIF VAT, AU VoTI GST)
and the TradeProfit Studio calculation engine (https://tradeprofit.windseed.app/).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Statutory Constants & 2026 13-Tier NMFC Density Schedule
# ---------------------------------------------------------------------------

US_MPF_RATE = 0.003464
US_MPF_MIN_USD = 32.71
US_MPF_MAX_USD = 634.62
US_HMF_RATE = 0.00125
DEFAULT_WI_RECLASS_FEE_USD = 175.0
DNS_TRAILER_HEIGHT_IN = 96.0


@dataclass(frozen=True)
class NmfcTier:
    tier_rank: int
    freight_class: float
    min_pcf: float
    max_pcf: Optional[float]
    range_label: str
    rate_factor: float
    stowability_handling_notes: str
    typical_import_cargo: str


NMFC_2026_TIERS: Tuple[NmfcTier, ...] = (
    NmfcTier(1, 50, 50.0, None, "50.0+ PCF", 1.00, "Highest density; lowest LTL linehaul base; watch 1,500 lb FBA pallet cap.", "Cast-iron fasteners, solid steel fittings"),
    NmfcTier(2, 55, 35.0, 50.0, "35.0 - <50.0 PCF", 1.10, "Heavy dense freight; verify floor-load axle weight limits on multi-pallet LTL.", "Ceramic tile cartons, dense stone slabs"),
    NmfcTier(3, 60, 30.0, 35.0, "30.0 - <35.0 PCF", 1.20, "Compact heavy goods; strong crush resistance allows safe double-stacking.", "Auto rotors, boxed bottled beverages"),
    NmfcTier(4, 65, 22.5, 30.0, "22.5 - <30.0 PCF", 1.32, "Dense boxed cargo; verify gross pallet weight stays under warehouse dock limits.", "Printed books, boxed power tools"),
    NmfcTier(5, 70, 15.0, 22.5, "15.0 - <22.5 PCF", 1.46, "Sweet spot for dense e-commerce SKUs; reaches 1,500 lb FBA cap at 72 in height.", "Stainless cookware, flat-pack MDF furniture"),
    NmfcTier(6, 85, 12.0, 15.0, "12.0 - <15.0 PCF", 1.72, "Most common FBA pallet tier; 96 in Do-Not-Stack re-cubing jumps to Class 125.", "Insulated tumblers, boxed small appliances"),
    NmfcTier(7, 92.5, 10.0, 12.0, "10.0 - <12.0 PCF", 1.92, "Sensitive boundary: 2 in stretch-wrap overhang can trigger Class 100 W&I rebill.", "Boxed monitors, consumer electronics"),
    NmfcTier(8, 100, 8.0, 10.0, "8.0 - <10.0 PCF", 2.15, "Mid-density consumer goods; flat-top corner boards prevent stackability surcharges.", "LED desk lamps, folded home textiles"),
    NmfcTier(9, 125, 6.0, 8.0, "6.0 - <8.0 PCF", 2.55, "Common destination for 96 in Do-Not-Stack reclassified Class 85 pallets.", "Boxed footwear, non-stackable mid-weight skids"),
    NmfcTier(10, 175, 4.0, 6.0, "4.0 - <6.0 PCF", 3.20, "Bulky retail cartons; vacuum-sealing textiles or nesting bins saves 25-45% LTL.", "Apparel in polybags, bulky plastic storage bins"),
    NmfcTier(11, 250, 2.0, 4.0, "2.0 - <4.0 PCF", 4.15, "Low-density cube-out cargo; often cheaper via parcel ground or FCL floor-load.", "Memory-foam pillows, assembled chairs"),
    NmfcTier(12, 300, 1.0, 2.0, "1.0 - <2.0 PCF", 5.10, "Extreme low density; prone to stowability surcharges and dimensional minimums.", "Empty retail display racks, foam props"),
    NmfcTier(13, 400, 0.0, 1.0, "< 1.0 PCF", 6.40, "Ultra-light freight; carriers apply 6.40x factor or linear-foot cubic capacity rules.", "Ping-pong balls, blown polyfill inserts"),
)


CONTAINER_SPECS: Dict[str, Dict[str, Any]] = {
    "20GP": {"name": "20ft Standard (20GP)", "length_cm": 589.0, "width_cm": 235.0, "height_cm": 239.0, "max_payload_kg": 28200.0},
    "40GP": {"name": "40ft Standard (40GP)", "length_cm": 1203.0, "width_cm": 235.0, "height_cm": 239.0, "max_payload_kg": 26700.0},
    "40HQ": {"name": "40ft High Cube (40HQ)", "length_cm": 1203.0, "width_cm": 235.0, "height_cm": 269.0, "max_payload_kg": 26500.0},
    "PALLET_48x40": {"name": "48x40 in US GMA Pallet (72 in cap)", "length_cm": 121.9, "width_cm": 101.6, "height_cm": 167.6, "max_payload_kg": 680.0},
}


# ---------------------------------------------------------------------------
# Core Deterministic Calculation Functions
# ---------------------------------------------------------------------------

def calc_us_mpf(fob_total: float, usmca_exempt: bool = False, formal_entry: bool = True) -> float:
    """19 CFR § 24.23 Merchandise Processing Fee (0.3464%, $32.71 min, $634.62 cap)."""
    if usmca_exempt or not formal_entry or fob_total <= 0:
        return 0.0
    raw = fob_total * US_MPF_RATE
    return min(US_MPF_MAX_USD, max(US_MPF_MIN_USD, raw))


def calc_us_hmf(fob_total: float, ocean_entry: bool = True) -> float:
    """19 CFR § 24.24 Harbor Maintenance Fee (0.125% uncapped on ocean port arrivals)."""
    if not ocean_entry or fob_total <= 0:
        return 0.0
    return fob_total * US_HMF_RATE


def calculate_import_batch(
    *,
    market: str,
    quantity: int,
    fob_unit_cost: float,
    intl_freight: float,
    insurance: float,
    mfn_duty_pct: float,
    section_301_pct: float = 0.0,
    vat_gst_pct: float = 0.0,
    brokerage_drayage: float = 0.0,
    inland_3pl_ltl: float = 0.0,
    retail_price: float = 0.0,
    channel_fee_pct: float = 0.0,
    fixed_fulfillment_unit: float = 0.0,
    ad_acos_pct: float = 0.0,
    ocean_entry: bool = True,
    usmca_exempt: bool = False,
    formal_entry: bool = True,
    entries_count: int = 1,
) -> Dict[str, float]:
    """
    Deterministic cross-border landed-cost & net-margin model supporting:
      - US: FOB valuation for MFN + Section 301 + MPF (per entry) + Ocean HMF
      - EU / UK: CIF valuation for MFN duty + Import VAT on (CIF + Duty + Brokerage)
      - AU: FOB valuation for MFN duty + 10% GST on VoTI (CIF + Duty)
    """
    qty = max(1, int(quantity))
    entries = max(1, int(entries_count))
    fob_total = fob_unit_cost * qty
    cif_total = fob_total + intl_freight + insurance
    mkt = market.upper()

    if mkt == "US":
        duty_total = fob_total * ((mfn_duty_pct + section_301_pct) / 100.0)
        per_entry_fob = fob_total / entries
        mpf_total = calc_us_mpf(per_entry_fob, usmca_exempt=usmca_exempt, formal_entry=formal_entry) * entries
        hmf_total = calc_us_hmf(fob_total, ocean_entry=ocean_entry)
        vat_gst_total = 0.0
    elif mkt in ("EU", "UK", "DE"):
        duty_total = cif_total * (mfn_duty_pct / 100.0)
        mpf_total = 0.0
        hmf_total = 0.0
        vat_gst_total = (cif_total + duty_total + brokerage_drayage) * (vat_gst_pct / 100.0)
    elif mkt == "AU":
        duty_total = fob_total * (mfn_duty_pct / 100.0)
        mpf_total = 0.0
        hmf_total = 0.0
        vat_gst_total = (cif_total + duty_total) * (vat_gst_pct / 100.0)
    else:
        raise ValueError(f"Unsupported market: {market}")

    total_landed_cost = (
        cif_total
        + duty_total
        + mpf_total
        + hmf_total
        + vat_gst_total
        + brokerage_drayage
        + inland_3pl_ltl
    )
    unit_landed_cost = total_landed_cost / qty
    unit_channel_fee = retail_price * (channel_fee_pct / 100.0) + fixed_fulfillment_unit
    unit_ad_cost = retail_price * (ad_acos_pct / 100.0)
    pre_ad_margin_unit = retail_price - unit_landed_cost - unit_channel_fee
    net_profit_unit = pre_ad_margin_unit - unit_ad_cost
    total_net_profit = net_profit_unit * qty
    net_margin_pct = (net_profit_unit / retail_price) * 100.0 if retail_price > 0 else 0.0
    roi_pct = (net_profit_unit / unit_landed_cost) * 100.0 if unit_landed_cost > 0 else 0.0
    keep_ratio = 1.0 - (channel_fee_pct + ad_acos_pct) / 100.0
    breakeven_price = (unit_landed_cost + fixed_fulfillment_unit) / keep_ratio if keep_ratio > 0 else math.inf
    breakeven_roas = retail_price / pre_ad_margin_unit if pre_ad_margin_unit > 0 else math.inf

    return {
        "quantity": float(qty),
        "fob_total": fob_total,
        "cif_total": cif_total,
        "duty_total": duty_total,
        "mpf_total": mpf_total,
        "hmf_total": hmf_total,
        "vat_gst_total": vat_gst_total,
        "brokerage_drayage": brokerage_drayage,
        "inland_3pl_ltl": inland_3pl_ltl,
        "total_landed_cost": total_landed_cost,
        "unit_landed_cost": unit_landed_cost,
        "unit_channel_fee": unit_channel_fee,
        "unit_ad_cost": unit_ad_cost,
        "pre_ad_margin_unit": pre_ad_margin_unit,
        "net_profit_unit": net_profit_unit,
        "total_net_profit": total_net_profit,
        "net_margin_pct": net_margin_pct,
        "roi_pct": roi_pct,
        "breakeven_price": breakeven_price,
        "breakeven_roas": breakeven_roas,
    }


def compare_four_markets(
    *,
    quantity: int,
    fob_unit_cost: float,
    intl_freight: float,
    insurance: float,
    base_duty_pct: float,
    customs_fees: float,
    retail_price: float,
    marketplace_fee_pct: float,
    ad_acos_pct: float,
    us_section_301_pct: float = 25.0,
    ocean_entry: bool = True,
) -> List[Dict[str, Any]]:
    """Reproduces TradeProfit Studio's compareFourMarkets() across US, EU, UK, and AU."""
    configs = [
        ("US", "United States (US)", us_section_301_pct, 0.0),
        ("EU", "European Union (EU)", 0.0, 20.0),
        ("UK", "United Kingdom (UK)", 0.0, 20.0),
        ("AU", "Australia (AU)", 0.0, 10.0),
    ]
    rows: List[Dict[str, Any]] = []
    for code, label, sec301, vat_gst in configs:
        res = calculate_import_batch(
            market=code,
            quantity=quantity,
            fob_unit_cost=fob_unit_cost,
            intl_freight=intl_freight,
            insurance=insurance,
            mfn_duty_pct=base_duty_pct,
            section_301_pct=sec301,
            vat_gst_pct=vat_gst,
            brokerage_drayage=customs_fees,
            inland_3pl_ltl=0.0,
            retail_price=retail_price,
            channel_fee_pct=marketplace_fee_pct,
            ad_acos_pct=ad_acos_pct,
            ocean_entry=ocean_entry,
        )
        res["market_code"] = code
        res["market_name"] = label
        rows.append(res)
    return rows


def lookup_nmfc_2026_tier(pcf: float) -> NmfcTier:
    """Lookup freight class on the 2026 13-tier NMFC density scale."""
    safe = pcf if math.isfinite(pcf) and pcf > 0 else 0.0
    for tier in NMFC_2026_TIERS:
        if safe >= tier.min_pcf:
            return tier
    return NMFC_2026_TIERS[-1]


def calculate_ltl_freight_class(
    *,
    length: float,
    width: float,
    height: float,
    weight: float,
    pallets: int = 1,
    unit: str = "imperial",
    do_not_stack: bool = False,
    base_quote_usd: float = 380.0,
    wi_fee_usd: float = DEFAULT_WI_RECLASS_FEE_USD,
) -> Dict[str, Any]:
    """Reproduces TradeProfit Studio's calculateLtlFreightClass() with 96 in Do-Not-Stack re-cubing."""
    factor_len = (1.0 / 2.54) if unit == "metric" else 1.0
    factor_wt = 2.20462262 if unit == "metric" else 1.0

    l_in = max(1.0, length * factor_len)
    w_in = max(1.0, width * factor_len)
    h_in = max(1.0, height * factor_len)
    wt_lb = max(1.0, weight * factor_wt)
    plt = max(1, int(pallets))

    actual_cft = (l_in * w_in * h_in) / 1728.0
    actual_pcf = wt_lb / actual_cft
    actual_tier = lookup_nmfc_2026_tier(actual_pcf)

    dns_h_in = max(h_in, DNS_TRAILER_HEIGHT_IN)
    dns_cft = (l_in * w_in * dns_h_in) / 1728.0
    dns_pcf = wt_lb / dns_cft
    dns_tier = lookup_nmfc_2026_tier(dns_pcf)

    class_jumped = dns_tier.freight_class > actual_tier.freight_class
    ratio = dns_tier.rate_factor / actual_tier.rate_factor
    inspection_fee = wi_fee_usd if class_jumped else 0.0
    est_dns_quote = (base_quote_usd * ratio + inspection_fee) if class_jumped else base_quote_usd
    est_penalty = max(0.0, est_dns_quote - base_quote_usd)

    return {
        "length_in": l_in,
        "width_in": w_in,
        "height_in": h_in,
        "weight_lb": wt_lb,
        "pallets": plt,
        "actual_cft": actual_cft,
        "actual_pcf": actual_pcf,
        "actual_class": actual_tier.freight_class,
        "actual_rate_factor": actual_tier.rate_factor,
        "dns_height_in": dns_h_in,
        "dns_cft": dns_cft,
        "dns_pcf": dns_pcf,
        "dns_class": dns_tier.freight_class,
        "dns_rate_factor": dns_tier.rate_factor,
        "class_jumped": class_jumped,
        "estimated_dns_quote_usd": est_dns_quote,
        "estimated_reclass_penalty_usd": est_penalty,
        "total_shipment_weight_lb": wt_lb * plt,
        "total_shipment_cft": (dns_cft if do_not_stack else actual_cft) * plt,
    }


def calculate_air_dim_weight(
    *,
    length_cm: float,
    width_cm: float,
    height_cm: float,
    weight_per_carton_kg: float,
    cartons: int,
    service_mode: str = "courier",
) -> Dict[str, Any]:
    """Reproduces TradeProfit Studio's calculateCbmAndDimWeight() for courier (/5000) vs IATA (/6000)."""
    divisor = 6000.0 if service_mode == "air-iata" else 5000.0
    unit_cbm = (length_cm * width_cm * height_cm) / 1_000_000.0
    total_cbm = unit_cbm * cartons
    actual_kg = weight_per_carton_kg * cartons
    dim_kg = ((length_cm * width_cm * height_cm) / divisor) * cartons
    chargeable_kg = max(actual_kg, dim_kg)
    return {
        "divisor": divisor,
        "total_cbm": total_cbm,
        "total_actual_kg": actual_kg,
        "total_dim_kg": dim_kg,
        "chargeable_kg": chargeable_kg,
        "billing_basis": "volumetric" if dim_kg > actual_kg else "actual",
        "volumetric_excess_kg": max(0.0, dim_kg - actual_kg),
    }


def calculate_container_load(
    *,
    length_cm: float,
    width_cm: float,
    height_cm: float,
    weight_kg: float,
    units_per_carton: int,
    spec_code: str = "40HQ",
    allow_sideways: bool = False,
) -> Dict[str, Any]:
    """Reproduces TradeProfit Studio's calculateContainerLoad() for 20GP / 40GP / 40HQ / GMA Pallet."""
    spec = CONTAINER_SPECS[spec_code]
    orientations = (
        [
            (length_cm, width_cm, height_cm),
            (width_cm, length_cm, height_cm),
            (length_cm, height_cm, width_cm),
            (height_cm, length_cm, width_cm),
            (width_cm, height_cm, length_cm),
            (height_cm, width_cm, length_cm),
        ]
        if allow_sideways
        else [(length_cm, width_cm, height_cm), (width_cm, length_cm, height_cm)]
    )
    best_count = 0
    best_grid = (0, 0, 0)
    for ox, oy, oz in orientations:
        a_l = math.floor(spec["length_cm"] / ox)
        a_w = math.floor(spec["width_cm"] / oy)
        lay = math.floor(spec["height_cm"] / oz)
        tot = a_l * a_w * lay
        if tot > best_count:
            best_count = tot
            best_grid = (a_l, a_w, lay)

    max_by_volume = best_count
    max_by_weight = math.floor(spec["max_payload_kg"] / weight_kg)
    final_cartons = min(max_by_volume, max_by_weight)
    carton_cbm = (length_cm * width_cm * height_cm) / 1_000_000.0
    capacity_cbm = (spec["length_cm"] * spec["width_cm"] * spec["height_cm"]) / 1_000_000.0
    total_cbm = final_cartons * carton_cbm
    total_weight_kg = final_cartons * weight_kg

    return {
        "spec_code": spec_code,
        "grid": best_grid,
        "max_by_volume": max_by_volume,
        "max_by_weight": max_by_weight,
        "final_cartons": final_cartons,
        "total_units": final_cartons * units_per_carton,
        "total_weight_kg": total_weight_kg,
        "total_cbm": total_cbm,
        "capacity_cbm": capacity_cbm,
        "volume_utilization_pct": min(100.0, (total_cbm / capacity_cbm) * 100.0),
        "weight_utilization_pct": min(100.0, (total_weight_kg / spec["max_payload_kg"]) * 100.0),
        "limiting_factor": "weight" if max_by_weight < max_by_volume else "volume",
    }


def calculate_channel_profit(
    *,
    sale_price: float,
    landed_cost: float,
    return_rate_pct: float,
    return_recovery_loss_pct: float,
    commission_pct: float,
    affiliate_pct: float = 0.0,
    fixed_fee: float = 0.0,
    fulfillment_fee: float = 0.0,
    ad_acos_pct: float = 0.0,
) -> Dict[str, float]:
    """Reproduces TradeProfit Studio's calculateChannelProfits() including expected return drag."""
    eff_comm_pct = commission_pct + affiliate_pct
    commission_fee = sale_price * (eff_comm_pct / 100.0) + fixed_fee
    ad_cost = sale_price * (ad_acos_pct / 100.0)
    ret_rate = min(100.0, max(0.0, return_rate_pct)) / 100.0
    loss_rate = min(100.0, max(0.0, return_recovery_loss_pct)) / 100.0
    return_drag = ret_rate * (fulfillment_fee + landed_cost * loss_rate)
    total_costs = landed_cost + commission_fee + fulfillment_fee + ad_cost + return_drag
    pre_ad_margin = sale_price - (landed_cost + commission_fee + fulfillment_fee + return_drag)
    net_profit = sale_price - total_costs
    net_margin_pct = (net_profit / sale_price) * 100.0 if sale_price > 0 else 0.0
    roi_pct = (net_profit / landed_cost) * 100.0 if landed_cost > 0 else 0.0
    breakeven_roas = (sale_price / pre_ad_margin) if pre_ad_margin > 0 else math.inf
    return {
        "effective_commission_pct": eff_comm_pct,
        "commission_fee": commission_fee,
        "fulfillment_fee": fulfillment_fee,
        "ad_cost": ad_cost,
        "return_drag": return_drag,
        "total_costs": total_costs,
        "pre_ad_margin": pre_ad_margin,
        "net_profit": net_profit,
        "net_margin_pct": net_margin_pct,
        "roi_pct": roi_pct,
        "breakeven_roas": breakeven_roas,
    }


# ---------------------------------------------------------------------------
# Self-Test Suite (Formulas + CSV/JSON Dataset Parity & Exact Recomputation)
# ---------------------------------------------------------------------------

def _approx(a: float, b: float, tol: float = 0.02) -> bool:
    return abs(a - b) <= tol


def run_self_test(data_dir: Path) -> Tuple[int, int]:
    """Execute full deterministic assertion suite over engine math and data/ CSV+JSON files."""
    passed = 0
    failed = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal passed, failed
        if cond:
            passed += 1
        else:
            failed += 1
            print(f"[FAIL] {msg}", file=sys.stderr)

    # 1. MPF Floor, Mid-Range, Cap, and USMCA Exemption
    check(_approx(calc_us_mpf(3000.0), 32.71, 1e-4), "MPF floor hit at $3,000 FOB = $32.71")
    check(_approx(calc_us_mpf(9443.0), 32.71, 0.01), "MPF floor breakeven at $9,443 FOB = $32.71")
    check(_approx(calc_us_mpf(30720.0), 106.4141, 0.01), "MPF mid-range at $30,720 FOB = $106.41")
    check(_approx(calc_us_mpf(183205.0), 634.62, 1e-4), "MPF cap threshold at $183,205 FOB = $634.62")
    check(_approx(calc_us_mpf(300000.0), 634.62, 1e-4), "MPF cap locked at $300,000 FOB = $634.62")
    check(calc_us_mpf(50000.0, usmca_exempt=True) == 0.0, "USMCA exempt MPF = $0.00")

    # 2. Ocean HMF (uncapped 0.125%) vs Air/Truck Exempt
    check(_approx(calc_us_hmf(30720.0, ocean_entry=True), 38.40, 1e-4), "Ocean HMF at $30,720 FOB = $38.40")
    check(_approx(calc_us_hmf(300000.0, ocean_entry=True), 375.00, 1e-4), "Ocean HMF uncapped at $300,000 = $375.00")
    check(calc_us_hmf(100000.0, ocean_entry=False) == 0.0, "Air/truck HMF exempt = $0.00")

    # 3. 13-Tier NMFC Boundary Checks
    boundary_cases = [
        (55.0, 50), (50.0, 50), (49.99, 55), (35.0, 55), (30.0, 60),
        (22.5, 65), (15.0, 70), (12.0, 85), (10.0, 92.5), (8.0, 100),
        (6.0, 125), (4.0, 175), (2.0, 250), (1.0, 300), (0.5, 400),
    ]
    for pcf, expected_cls in boundary_cases:
        got = lookup_nmfc_2026_tier(pcf).freight_class
        check(got == expected_cls, f"NMFC lookup {pcf} PCF -> Class {expected_cls} (got {got})")

    # 4. 96-Inch Do-Not-Stack Reclassification Math (48x40x46 in, 680 lb, $380 base)
    ltl_case = calculate_ltl_freight_class(
        length=48, width=40, height=46, weight=680, pallets=8,
        unit="imperial", do_not_stack=True, base_quote_usd=380.0
    )
    check(ltl_case["actual_class"] == 85, "48x40x46 @ 680 lb actual Class 85")
    check(ltl_case["dns_class"] == 125, "96 in DNS re-cube jumps to Class 125")
    check(_approx(ltl_case["actual_pcf"], 13.30, 0.02), "Actual PCF = 13.30")
    check(_approx(ltl_case["dns_pcf"], 6.38, 0.02), "DNS PCF = 6.38")
    check(_approx(ltl_case["estimated_dns_quote_usd"], 738.37, 0.02), "DNS quote/pallet = $738.37")
    check(_approx(ltl_case["estimated_reclass_penalty_usd"], 358.37, 0.02), "DNS penalty/pallet = $358.37")

    # 5. Air Express (/5000) vs IATA (/6000) DIM Weight
    air_courier = calculate_air_dim_weight(length_cm=50, width_cm=40, height_cm=35, weight_per_carton_kg=8.5, cartons=25, service_mode="courier")
    air_iata = calculate_air_dim_weight(length_cm=50, width_cm=40, height_cm=35, weight_per_carton_kg=8.5, cartons=25, service_mode="air-iata")
    check(_approx(air_courier["total_actual_kg"], 212.5, 0.01), "Air actual weight = 212.5 kg")
    check(_approx(air_courier["total_dim_kg"], 350.0, 0.01), "Air courier (/5000) DIM weight = 350.0 kg")
    check(_approx(air_courier["volumetric_excess_kg"], 137.5, 0.01), "Air courier volumetric excess = 137.5 kg")
    check(_approx(air_iata["total_dim_kg"], 291.67, 0.02), "Air IATA (/6000) DIM weight = 291.67 kg")

    # 6. 40'HQ Container Packing (54x38x36 cm, 13.5 kg, 12 units/ctn, upright)
    load_40hq = calculate_container_load(length_cm=54, width_cm=38, height_cm=36, weight_kg=13.5, units_per_carton=12, spec_code="40HQ", allow_sideways=False)
    check(load_40hq["final_cartons"] == 924, f"40'HQ default cartons = 924 (got {load_40hq['final_cartons']})")
    check(load_40hq["total_units"] == 11088, f"40'HQ total units = 11,088 (got {load_40hq['total_units']})")
    check(load_40hq["limiting_factor"] == "volume", "40'HQ carton load is volume-limited")

    # 7. 4-Market Comparison (US vs EU vs UK vs AU on TradeProfit Default $6.40 FOB x 1,000)
    four_mkts = compare_four_markets(
        quantity=1000, fob_unit_cost=6.40, intl_freight=1450.0, insurance=95.0,
        base_duty_pct=8.5, customs_fees=260.0, retail_price=29.99,
        marketplace_fee_pct=15.0, ad_acos_pct=14.0, us_section_301_pct=25.0, ocean_entry=True
    )
    by_code = {r["market_code"]: r for r in four_mkts}
    check(_approx(by_code["US"]["duty_total"], 2144.00, 0.02), "US 33.5% duty on $6,400 FOB = $2,144.00")
    check(_approx(by_code["US"]["mpf_total"], 32.71, 0.01), "US MPF floor at $6,400 FOB = $32.71")
    check(_approx(by_code["US"]["hmf_total"], 8.00, 0.01), "US Ocean HMF at $6,400 FOB = $8.00")
    check(_approx(by_code["EU"]["duty_total"], 675.33, 0.02), "EU 8.5% duty on $7,945 CIF = $675.33")
    check(_approx(by_code["EU"]["vat_gst_total"], 1776.07, 0.02), "EU 20% VAT on CIF+Duty+Clearance = $1,776.07")
    check(_approx(by_code["AU"]["duty_total"], 544.00, 0.02), "AU 8.5% duty on $6,400 FOB = $544.00")
    check(_approx(by_code["AU"]["vat_gst_total"], 848.90, 0.02), "AU 10% GST on VoTI (CIF+Duty) = $848.90")

    # 8. Verify ALL 4 CSV + JSON Dataset Pairs in data/
    expected_files = [
        "cross_border_tariff_corridors_2026",
        "nmfc_2026_13_tier_density_schedule",
        "ecommerce_5_channel_fee_benchmarks_2026",
        "worked_import_batch_scenarios_2026",
    ]
    for stem in expected_files:
        csv_path = data_dir / f"{stem}.csv"
        json_path = data_dir / f"{stem}.json"
        check(csv_path.exists() and json_path.exists(), f"Dataset pair exists: {stem}.csv & .json")
        if not (csv_path.exists() and json_path.exists()):
            continue

        with csv_path.open("r", encoding="utf-8", newline="") as f:
            csv_rows = list(csv.DictReader(f))
        with json_path.open("r", encoding="utf-8") as f:
            json_obj = json.load(f)
        json_rows = json_obj["records"] if isinstance(json_obj, dict) and "records" in json_obj else json_obj

        check(len(csv_rows) == len(json_rows) and len(csv_rows) > 0, f"{stem}: CSV rows ({len(csv_rows)}) == JSON rows ({len(json_rows)})")

        # Verify column parity & numeric recomputations per dataset
        if stem == "cross_border_tariff_corridors_2026":
            check(len(csv_rows) >= 15, f"{stem}: >= 15 corridor benchmarks (got {len(csv_rows)})")
            for row, jrow in zip(csv_rows, json_rows):
                expected_comb = round(float(row["mfn_duty_pct"]) + float(row["section_301_pct"]), 4)
                check(_approx(float(row["combined_duty_pct"]), expected_comb, 0.01), f"Corridor {row['corridor_id']}: MFN + Sec301 == combined_duty_pct")
                check(_approx(float(jrow["combined_duty_pct"]), expected_comb, 0.01), f"Corridor JSON {jrow['corridor_id']}: parity")

        elif stem == "nmfc_2026_13_tier_density_schedule":
            check(len(csv_rows) == 13, f"NMFC dataset has exactly 13 tiers (got {len(csv_rows)})")
            for row, tier in zip(csv_rows, NMFC_2026_TIERS):
                check(float(row["nmfc_class"]) == tier.freight_class, f"NMFC row class {row['nmfc_class']} == {tier.freight_class}")
                check(_approx(float(row["relative_rate_factor"]), tier.rate_factor, 1e-4), f"NMFC class {tier.freight_class} rate factor")
                expected_48 = math.ceil(tier.min_pcf * (48 * 40 * 48 / 1728.0)) if tier.min_pcf > 0 else 0
                check(int(row["min_gross_lb_48x40x48_pallet"]) == expected_48, f"NMFC class {tier.freight_class} 48x40x48 min lb == {expected_48}")

        elif stem == "ecommerce_5_channel_fee_benchmarks_2026":
            check(len(csv_rows) == 5, f"5-channel benchmark has exactly 5 rows (got {len(csv_rows)})")
            for row, jrow in zip(csv_rows, json_rows):
                calc = calculate_channel_profit(
                    sale_price=float(row["benchmark_retail_usd"]),
                    landed_cost=float(row["benchmark_landed_cost_usd"]),
                    return_rate_pct=float(row["return_rate_pct"]),
                    return_recovery_loss_pct=float(row["return_recovery_loss_pct"]),
                    commission_pct=float(row["base_referral_or_card_pct"]),
                    affiliate_pct=float(row["creator_affiliate_pct"]),
                    fixed_fee=float(row["fixed_order_fee_usd"]),
                    fulfillment_fee=float(row["fulfillment_fee_usd"]),
                    ad_acos_pct=float(row["typical_ad_acos_pct"]),
                )
                cid = row["channel_id"]
                check(_approx(float(row["commission_fee_usd"]), calc["commission_fee"], 0.02), f"{cid}: commission_fee_usd")
                check(_approx(float(row["return_drag_usd"]), calc["return_drag"], 0.02), f"{cid}: return_drag_usd")
                check(_approx(float(row["unit_net_profit_usd"]), calc["net_profit"], 0.02), f"{cid}: unit_net_profit_usd")
                check(_approx(float(row["net_margin_pct"]), calc["net_margin_pct"], 0.05), f"{cid}: net_margin_pct")
                check(_approx(float(row["breakeven_roas"]), calc["breakeven_roas"], 0.02), f"{cid}: breakeven_roas")
                check(_approx(float(jrow["unit_net_profit_usd"]), calc["net_profit"], 0.02), f"{cid}: JSON parity")

        elif stem == "worked_import_batch_scenarios_2026":
            check(len(csv_rows) >= 10, f"Worked scenarios has >= 10 scenarios (got {len(csv_rows)})")
            for row, jrow in zip(csv_rows, json_rows):
                calc = calculate_import_batch(
                    market=row["destination_market"],
                    quantity=int(row["quantity"]),
                    fob_unit_cost=float(row["fob_unit_cost"]),
                    intl_freight=float(row["intl_freight"]),
                    insurance=float(row["insurance"]),
                    mfn_duty_pct=float(row["mfn_duty_pct"]),
                    section_301_pct=float(row["section_301_pct"]),
                    vat_gst_pct=float(row["vat_gst_pct"]),
                    brokerage_drayage=float(row["brokerage_drayage"]),
                    inland_3pl_ltl=float(row["inland_3pl_ltl"]),
                    retail_price=float(row["retail_price"]),
                    channel_fee_pct=float(row["channel_fee_pct"]),
                    fixed_fulfillment_unit=float(row["fixed_fulfillment_unit"]),
                    ad_acos_pct=float(row["ad_acos_pct"]),
                    ocean_entry=(row["ocean_entry"].lower() == "true"),
                    usmca_exempt=(row["usmca_exempt"].lower() == "true"),
                    formal_entry=True,
                    entries_count=int(row["entries_count"]),
                )
                sid = row["scenario_id"]
                check(_approx(float(row["duty_total"]), calc["duty_total"], 0.05), f"{sid}: duty_total")
                check(_approx(float(row["mpf_total"]), calc["mpf_total"], 0.05), f"{sid}: mpf_total")
                check(_approx(float(row["hmf_total"]), calc["hmf_total"], 0.05), f"{sid}: hmf_total")
                check(_approx(float(row["vat_gst_total"]), calc["vat_gst_total"], 0.05), f"{sid}: vat_gst_total")
                check(_approx(float(row["total_landed_cost"]), calc["total_landed_cost"], 0.05), f"{sid}: total_landed_cost")
                check(_approx(float(row["unit_landed_cost"]), calc["unit_landed_cost"], 0.02), f"{sid}: unit_landed_cost")
                check(_approx(float(row["unit_net_profit"]), calc["net_profit_unit"], 0.02), f"{sid}: unit_net_profit")
                check(_approx(float(row["net_margin_pct"]), calc["net_margin_pct"], 0.05), f"{sid}: net_margin_pct")
                check(_approx(float(row["breakeven_price"]), calc["breakeven_price"], 0.02), f"{sid}: breakeven_price")
                check(_approx(float(row["breakeven_roas"]), calc["breakeven_roas"], 0.02), f"{sid}: breakeven_roas")
                check(_approx(float(jrow["unit_landed_cost"]), calc["unit_landed_cost"], 0.02), f"{sid}: JSON parity")

    return passed, failed


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="2026 Cross-Border Landed Cost, US Section 301 / MPF / HMF, NMFC LTL, and 5-Channel Margin CLI."
    )
    p.add_argument("--self-test", action="store_true", help="Run full formula & CSV/JSON dataset verification suite.")
    sub = p.add_subparsers(dest="cmd")

    lc = sub.add_parser("landed", help="Calculate unit landed cost, duties, net profit, and breakeven ROAS.")
    lc.add_argument("--market", default="US", choices=["US", "EU", "UK", "AU"])
    lc.add_argument("--qty", type=int, default=1000)
    lc.add_argument("--fob", type=float, default=6.40)
    lc.add_argument("--freight", type=float, default=1450.0)
    lc.add_argument("--insurance", type=float, default=95.0)
    lc.add_argument("--mfn", type=float, default=8.5)
    lc.add_argument("--sec301", type=float, default=25.0)
    lc.add_argument("--vat", type=float, default=0.0)
    lc.add_argument("--brokerage", type=float, default=260.0)
    lc.add_argument("--inland", type=float, default=0.0)
    lc.add_argument("--retail", type=float, default=29.99)
    lc.add_argument("--channel-pct", type=float, default=15.0)
    lc.add_argument("--fulfillment-unit", type=float, default=0.0)
    lc.add_argument("--acos", type=float, default=14.0)
    lc.add_argument("--air-or-truck", action="store_true", help="Set for HMF-exempt air or overland entries.")
    lc.add_argument("--usmca", action="store_true", help="Set for USMCA MPF-exempt entries.")

    cm = sub.add_parser("compare-markets", help="Compare US, EU, UK, and AU landed cost on one SKU.")
    cm.add_argument("--qty", type=int, default=1000)
    cm.add_argument("--fob", type=float, default=6.40)
    cm.add_argument("--freight", type=float, default=1450.0)
    cm.add_argument("--insurance", type=float, default=95.0)
    cm.add_argument("--mfn", type=float, default=8.5)
    cm.add_argument("--sec301", type=float, default=25.0)
    cm.add_argument("--brokerage", type=float, default=260.0)
    cm.add_argument("--retail", type=float, default=29.99)
    cm.add_argument("--channel-pct", type=float, default=15.0)
    cm.add_argument("--acos", type=float, default=14.0)

    nm = sub.add_parser("nmfc", help="Compute 2026 13-tier NMFC freight class and 96 in Do-Not-Stack penalty.")
    nm.add_argument("--length", type=float, default=48.0)
    nm.add_argument("--width", type=float, default=40.0)
    nm.add_argument("--height", type=float, default=46.0)
    nm.add_argument("--weight", type=float, default=680.0)
    nm.add_argument("--pallets", type=int, default=1)
    nm.add_argument("--unit", choices=["imperial", "metric"], default="imperial")
    nm.add_argument("--do-not-stack", action="store_true")
    nm.add_argument("--base-quote", type=float, default=380.0)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parent.parent
    data_dir = repo_root / "data"

    if args.self_test:
        passed, failed = run_self_test(data_dir)
        print(f"SELF-TEST COMPLETE: {passed} passed, {failed} failed.")
        return 0 if failed == 0 else 1

    if args.cmd == "landed":
        res = calculate_import_batch(
            market=args.market,
            quantity=args.qty,
            fob_unit_cost=args.fob,
            intl_freight=args.freight,
            insurance=args.insurance,
            mfn_duty_pct=args.mfn,
            section_301_pct=args.sec301 if args.market == "US" else 0.0,
            vat_gst_pct=args.vat,
            brokerage_drayage=args.brokerage,
            inland_3pl_ltl=args.inland,
            retail_price=args.retail,
            channel_fee_pct=args.channel_pct,
            fixed_fulfillment_unit=args.fulfillment_unit,
            ad_acos_pct=args.acos,
            ocean_entry=not args.air_or_truck,
            usmca_exempt=args.usmca,
        )
        print(json.dumps({k: round(v, 4) if math.isfinite(v) else "Infinity" for k, v in res.items()}, indent=2))
        return 0

    if args.cmd == "compare-markets":
        rows = compare_four_markets(
            quantity=args.qty, fob_unit_cost=args.fob, intl_freight=args.freight,
            insurance=args.insurance, base_duty_pct=args.mfn, customs_fees=args.brokerage,
            retail_price=args.retail, marketplace_fee_pct=args.channel_pct,
            ad_acos_pct=args.acos, us_section_301_pct=args.sec301,
        )
        for r in rows:
            print(
                f"{r['market_code']:2s} | Duty={r['duty_total']:8.2f} | VAT/GST={r['vat_gst_total']:8.2f} | "
                f"MPF+HMF={r['mpf_total']+r['hmf_total']:6.2f} | UnitLanded={r['unit_landed_cost']:6.2f} | "
                f"UnitNet={r['net_profit_unit']:6.2f} ({r['net_margin_pct']:5.1f}%) | BE_ROAS={r['breakeven_roas']:.2f}x"
            )
        return 0

    if args.cmd == "nmfc":
        res = calculate_ltl_freight_class(
            length=args.length, width=args.width, height=args.height,
            weight=args.weight, pallets=args.pallets, unit=args.unit,
            do_not_stack=args.do_not_stack, base_quote_usd=args.base_quote,
        )
        print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in res.items()}, indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
