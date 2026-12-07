# 2026 U.S. & Cross-Border Landed Cost, Tariff Stacking (HTS + Section 301 + MPF/HMF), 13-Tier NMFC Density & 5-Channel E-Commerce Benchmark Dataset

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An open, MIT-licensed 2026 reference dataset and zero-dependency Python 3 calculation CLI covering U.S. and cross-border import landed cost math, additive HTS MFN + USTR Section 301 tariff stacking, CBP statutory user fees (`0.3464%` MPF floor/cap and `0.125%` ocean HMF), EU/UK CIF import VAT compounding, Australian VoTI GST, the modernized 13-tier NMFC LTL freight density schedule (`Class 50` to `Class 400`), 96-inch Do-Not-Stack reclassification penalties, and 5-channel e-commerce seller unit economics.

Every table, formula, and worked scenario in this repository is synchronized with the browser-local calculation engine powering [TradeProfit Studio](https://tradeprofit.windseed.app/) and the [2026 US Import Tariffs (HTS + Section 301 + MPF/HMF) & 13-Tier NMFC Density Freight Class Research Report](https://tradeprofit.windseed.app/guides/us-import-tariffs-section-301-and-nmfc-density-2026-research-report).

---

## Repository Contents

| File | Records | Description |
| --- | ---: | --- |
| [`data/cross_border_tariff_corridors_2026.csv`](data/cross_border_tariff_corridors_2026.csv) / [`.json`](data/cross_border_tariff_corridors_2026.json) | 17 | 2026 U.S. (China Section 301 Lists 3 & 4A, Vietnam/India MFN, Mexico USMCA, Air Express), EU/Germany (19%–20% VAT), UK (20% VAT / PVA), and Australia (10% GST) corridor rules |
| [`data/nmfc_2026_13_tier_density_schedule.csv`](data/nmfc_2026_13_tier_density_schedule.csv) / [`.json`](data/nmfc_2026_13_tier_density_schedule.json) | 13 | Complete 2026 13-tier NMFC LTL PCF density schedule (`Class 50` at `50+ PCF` down to `Class 400` at `< 1 PCF`) with relative rate factors, 48x40x48" & 48x40x72" GMA pallet thresholds, and stowability notes |
| [`data/ecommerce_5_channel_fee_benchmarks_2026.csv`](data/ecommerce_5_channel_fee_benchmarks_2026.csv) / [`.json`](data/ecommerce_5_channel_fee_benchmarks_2026.json) | 5 | Side-by-side 2026 seller fee, fulfillment, return-drag, net margin, ROI, and breakeven ROAS benchmarks for Amazon FBA, Shopify Payments, eBay, Walmart Marketplace (WFS), and TikTok Shop (US + FBT) |
| [`data/worked_import_batch_scenarios_2026.csv`](data/worked_import_batch_scenarios_2026.csv) / [`.json`](data/worked_import_batch_scenarios_2026.json) | 14 | Full batch-to-unit landed cost & net-margin breakdowns (FOB + ocean/air freight + insurance + stacked duty + MPF/HMF/VAT + brokerage/drayage + 3PL/LTL + channel fee + ACOS -> net profit & breakeven ROAS) |
| [`scripts/landed_cost_cli.py`](scripts/landed_cost_cli.py) | CLI | Zero-dependency Python 3 CLI implementing all customs, NMFC, container-load, air DIM, and 5-channel equations plus a 313-assertion `--self-test` suite |
| [`LICENSE`](LICENSE) | MIT | Permissive MIT License for commercial, analytical, and educational reuse |

---

## 1. 2026 U.S. & Cross-Border Customs Valuation & Tariff Corridor Benchmarks

Customs valuation bases diverge sharply across major import markets:

- **United States (`FOB` valuation under [19 CFR Part 152](https://www.ecfr.gov/current/title-19/chapter-I/part-152)):** General Column 1 MFN rates and Chapter 99 Section 301 surcharges (`7.5%` List 4A or `25.0%` List 3) stack additively on entered FOB value. Formal entries above `$2,500` pay **MPF** at `0.3464%` (`$32.71` floor below `$9,443` FOB; `$634.62` ceiling at `$183,205` FOB under [19 CFR § 24.23](https://www.ecfr.gov/current/title-19/chapter-I/part-24/section-24.23)) plus uncapped **Ocean HMF** at `0.125%` under [19 CFR § 24.24](https://www.ecfr.gov/current/title-19/chapter-I/part-24/section-24.24). Qualifying USMCA goods from Mexico/Canada pay `0%` duty and are MPF-exempt; air and truck arrivals are HMF-exempt.
- **European Union & United Kingdom (`CIF` valuation):** Ad valorem duties apply to Cost + Insurance + Freight (`CIF`), and `19%–20%` import VAT compounds on `(CIF + Duty + Clearance)`. UK VAT-registered importers can defer border cash outlay using HMRC Postponed VAT Accounting ([PVA](https://www.gov.uk/guidance/check-when-you-can-account-for-import-vat-on-your-vat-return)).
- **Australia (`FOB` duty, `VoTI` GST):** Customs duty applies on FOB, while `10%` Import GST applies to Value of Taxable Importation (`CIF + Duty`).

### Four-Market Landed Cost Comparison (`$6.40` FOB x `1,000` units, `$1,450` Ocean Freight, `$95` Insurance, `8.5%` MFN, `$260` Clearance, `$29.99` Retail, `15%` Channel, `14%` ACOS)

| Market | Valuation Rule | Duty + Sec. 301 | Import VAT / GST | MPF + HMF | Total Landed Cost | Unit Landed Cost | Unit Net Profit (Margin) | Breakeven Price | Breakeven ROAS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **United States (US)** | FOB `8.5%` + `25%` Sec. 301 | `$2,144.00` | `$0.00` | `$40.71` | `$10,389.71` | `$10.39` | `$10.90` (`36.36%`) | `$14.63` | `1.99x` |
| **European Union (EU)** | CIF `8.5%` + `20%` VAT | `$675.33` | `$1,776.07` | `$0.00` | `$10,656.39` | `$10.66` | `$10.64` (`35.47%`) | `$15.01` | `2.02x` |
| **United Kingdom (UK)** | CIF `8.5%` + `20%` VAT | `$675.33` | `$1,776.07` | `$0.00` | `$10,656.39` | `$10.66` | `$10.64` (`35.47%`) | `$15.01` | `2.02x` |
| **Australia (AU)** | FOB `8.5%` + `10%` VoTI GST | `$544.00` | `$848.90` | `$0.00` | `$9,597.90` | `$9.60` | `$11.70` (`39.00%`) | `$13.52` | `1.89x` |

---

## 2. 2026 13-Tier NMFC LTL Freight Density Schedule

Density is computed on gross palletized dimensions (including the `~40–50 lb` GMA wooden skid and wrap):

$$\text{Cubic Feet} = \frac{L \times W \times H \text{ (in)}}{1{,}728}, \qquad \text{PCF} = \frac{\text{Gross Weight (lb)}}{\text{Cubic Feet}}$$

| Tier | NMFC Class | Density Range (PCF) | Relative Rate Factor | Min Gross Weight (`48x40x48"`, `53.33 ft³`) | Min Gross Weight (`48x40x72"` FBA, `80.00 ft³`) | Typical Import Cargo |
| ---: | ---: | --- | ---: | ---: | ---: | --- |
| 1 | **50** | `50.0+ PCF` | `1.00x` | `2,667 lb` | `4,000 lb` (> FBA cap) | Cast-iron fasteners, solid steel fittings |
| 2 | **55** | `35.0 - <50.0 PCF` | `1.10x` | `1,867 lb` | `2,800 lb` (> FBA cap) | Ceramic tile cartons, dense stone slabs |
| 3 | **60** | `30.0 - <35.0 PCF` | `1.20x` | `1,600 lb` | `2,400 lb` (> FBA cap) | Auto rotors, boxed bottled beverages |
| 4 | **65** | `22.5 - <30.0 PCF` | `1.32x` | `1,200 lb` | `1,800 lb` (> FBA cap) | Printed books, boxed power tools |
| 5 | **70** | `15.0 - <22.5 PCF` | `1.46x` | `800 lb` | `1,200 lb` | Stainless cookware, flat-pack MDF furniture |
| 6 | **85** | `12.0 - <15.0 PCF` | `1.72x` | `640 lb` | `960 lb` | Insulated tumblers, boxed small appliances |
| 7 | **92.5** | `10.0 - <12.0 PCF` | `1.92x` | `534 lb` | `800 lb` | Boxed monitors, consumer electronics |
| 8 | **100** | `8.0 - <10.0 PCF` | `2.15x` | `427 lb` | `640 lb` | LED desk lamps, folded home textiles |
| 9 | **125** | `6.0 - <8.0 PCF` | `2.55x` | `320 lb` | `480 lb` | Boxed footwear, non-stackable mid-weight skids |
| 10 | **175** | `4.0 - <6.0 PCF` | `3.20x` | `214 lb` | `320 lb` | Apparel in polybags, bulky plastic bins |
| 11 | **250** | `2.0 - <4.0 PCF` | `4.15x` | `107 lb` | `160 lb` | Memory-foam pillows, assembled chairs |
| 12 | **300** | `1.0 - <2.0 PCF` | `5.10x` | `54 lb` | `80 lb` | Empty retail display racks, foam props |
| 13 | **400** | `< 1.0 PCF` | `6.40x` | `< 54 lb` | `< 80 lb` | Ping-pong balls, blown polyfill inserts |

> **96-Inch Do-Not-Stack Trap:** Placing a Do-Not-Stack cone on a `48x40x46"` pallet (`51.11 ft³`, `680 lb`, `13.30 PCF` -> `Class 85` at `$380` base quote) triggers carrier re-cubing at `96"` trailer height (`106.67 ft³`, `6.38 PCF` -> `Class 125`), lifting the invoice to **`$738.37` per pallet** (`+$358.37`, including a `$175` W&I inspection fee)—or **`+$2,866.98`** across an 8-pallet shipment. Shippers retain a 180-day statutory dispute window under [49 U.S.C. § 13710](https://www.law.cornell.edu/uscode/text/49/13710) and [49 CFR Part 378](https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-378).

---

## 3. 2026 5-Channel E-Commerce Seller Fee Benchmarks

Evaluated on an identical **`$39.99`** SKU (*Wireless Desk Lamp Pro*, `$10.80` fully landed cost, `5.0%` return rate, `40.0%` recovery loss on returned units). Expected return drag follows `return_rate * (outbound_fulfillment + landed_cost * recovery_loss_rate)`.

| Sales Channel | Effective Fee Rule | Commission & Card | Fulfillment | Ad Cost (ACOS) | Return Drag | Pre-Ad Margin | Unit Net Profit (Margin) | Unit ROI | Breakeven ROAS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Amazon FBA (US)** | `15.0%` referral | `$6.00` | `$5.42` | `$5.60` (`14%`) | `$0.49` | `$17.28` | `$11.69` (`29.22%`) | `108.20%` | `2.31x` |
| **Shopify Payments (DTC)** | `2.9%` + `$0.30` | `$1.46` | `$6.20` | `$8.80` (`22%`) | `$0.53` | `$21.00` | `$12.21` (`30.52%`) | `113.02%` | `1.90x` |
| **eBay (US Standard)** | `13.25%` + `$0.40` | `$5.70` | `$5.90` | `$3.20` (`8%`) | `$0.51` | `$17.08` | `$13.88` (`34.71%`) | `128.53%` | `2.34x` |
| **Walmart Marketplace (WFS)** | `15.0%` referral | `$6.00` | `$4.95` | `$4.80` (`12%`) | `$0.46` | `$17.78` | `$12.98` (`32.46%`) | `120.18%` | `2.25x` |
| **TikTok Shop (US + FBT)** | `6.0%` + `12.0%` affiliate | `$7.20` | `$4.85` | `$5.60` (`14%`) | `$0.46` | `$16.68` | `$11.08` (`27.72%`) | `102.64%` | `2.40x` |

---

## 4. Worked Import Batch Margin & Break-Even Scenarios (Sample of 14)

| Scenario ID | Origin -> Market | Qty | FOB / Unit | Duty + MPF/HMF + VAT | Unit Landed (+Uplift) | Retail | Unit Net (Margin) | Batch Net Profit | Breakeven Price | Breakeven ROAS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `CN-US-40HC-FLASK-L3` | China -> US | 6,000 | `$4.60` | `$7,996.11` | `$7.48` (`+62.5%`) | `$29.99` | `$9.02` (`30.07%`) | `$54,101.29` | `$17.29` | `2.27x` |
| `CN-US-40HC-TUMBLER-L4A` | China -> US | 4,800 | `$6.40` | `$5,060.01` | `$8.98` (`+40.3%`) | `$29.99` | `$7.46` (`24.88%`) | `$35,815.91` | `$19.48` | `2.57x` |
| `CN-US-40HC-TUMBLER-L3-DNS` | China -> US (DNS Trap) | 4,800 | `$6.40` | `$10,436.01` | `$10.70` (`+67.2%`) | `$29.99` | `$5.74` (`19.15%`) | `$27,572.93` | `$21.90` | `3.02x` |
| `CN-US-HARDWARE-L3` | China -> US (`30%`) | 2,000 | `$8.20` | `$4,997.31` | `$11.98` (`+46.1%`) | `$34.99` | `$8.66` (`24.76%`) | `$17,325.39` | `$23.12` | `2.72x` |
| `VN-US-HARDWARE-MFN` | Vietnam -> US (`5%`) | 2,000 | `$9.10` | `$995.79` | `$10.89` (`+19.7%`) | `$34.99` | `$9.75` (`27.86%`) | `$19,495.41` | `$21.64` | `2.51x` |
| `MX-US-USMCA-FTL` | Mexico -> US (`0%`) | 2,000 | `$9.40` | `$0.00` | `$10.76` (`+14.5%`) | `$36.99` | `$12.17` (`32.91%`) | `$24,345.40` | `$20.32` | `2.23x` |
| `CN-DE-EU-VAT19` | China -> Germany (`19%`) | 1,500 | `€7.50` | `€3,377.16` | `€11.90` (`+58.7%`) | `€39.90` | `€12.43` (`31.16%`) | `€18,649.83` | `€22.63` | `2.26x` |
| `CN-UK-FBA-VAT20` | China -> UK (`20%`) | 1,800 | `£5.80` | `£3,081.80` | `£9.26` (`+59.7%`) | `£34.99` | `£11.38` (`32.52%`) | `£20,480.43` | `£18.96` | `2.15x` |
| `CN-US-AIR-DIM5000` | China -> US Air (`/5000`) | 500 | `$6.20` | `$466.71` | `$13.06` (`+110.7%`) | `$34.99` | `$7.93` (`22.66%`) | `$3,964.74` | `$23.82` | `2.73x` |
| `CN-US-CONSOL-FCL-MPFCAP` | China -> US (`$185k` Cap) | 5,000 | `$37.00` | `$54,330.87` | `$50.41` (`+36.3%`) | `$99.00` | `$16.34` (`16.50%`) | `$81,694.13` | `$77.21` | `3.77x` |

See [`data/worked_import_batch_scenarios_2026.csv`](data/worked_import_batch_scenarios_2026.csv) for all 14 worked batch scenarios, including India East Coast textiles, Vietnam apparel, Australia 10% VoTI GST, and the 5-split LCL vs. 1-consolidated FCL MPF cap comparison (`+$6,956.22` total batch profit recovery).

---

## Quick Start (Python 3 CLI & Self-Test)

Requires Python 3.9+ with **zero external packages**:

```bash
# 1. Verify 100% of formulas and CSV/JSON dataset consistency (313 assertions)
python3 scripts/landed_cost_cli.py --self-test

# 2. Calculate US landed cost with Section 301 stacking, MPF, and Ocean HMF
python3 scripts/landed_cost_cli.py landed \
  --market US --qty 4800 --fob 6.40 --freight 3800 --insurance 180 \
  --mfn 8.5 --sec301 25.0 --brokerage 310 --inland 3040 \
  --retail 29.99 --channel-pct 15 --fulfillment-unit 4.85 --acos 14

# 3. Compare US vs EU vs UK vs AU landed cost side by side
python3 scripts/landed_cost_cli.py compare-markets --qty 1000 --fob 6.40 --mfn 8.5 --sec301 25.0

# 4. Simulate 13-tier NMFC freight class and 96-inch Do-Not-Stack reclass surcharge
python3 scripts/landed_cost_cli.py nmfc --length 48 --width 40 --height 46 --weight 680 --pallets 8 --do-not-stack --base-quote 380
```

---

## Authoritative Official Sources

1. **U.S. International Trade Commission (USITC):** [Harmonized Tariff Schedule of the United States (HTSUS)](https://hts.usitc.gov/)
2. **Office of the U.S. Trade Representative (USTR):** [Section 301 Tariff Actions & Lists 1–4A](https://ustr.gov/issue-areas/enforcement/section-301-investigations/tariff-actions)
3. **Electronic Code of Federal Regulations (eCFR):** [19 CFR § 24.23 — Merchandise Processing Fee (MPF)](https://www.ecfr.gov/current/title-19/chapter-I/part-24/section-24.23)
4. **Electronic Code of Federal Regulations (eCFR):** [19 CFR § 24.24 — Harbor Maintenance Fee (HMF)](https://www.ecfr.gov/current/title-19/chapter-I/part-24/section-24.24)
5. **Electronic Code of Federal Regulations (eCFR):** [19 CFR Part 152 — Customs Valuation of Imported Merchandise](https://www.ecfr.gov/current/title-19/chapter-I/part-152)
6. **U.S. Customs and Border Protection (CBP):** [Trade Remedies & Section 301 Enforcement](https://www.cbp.gov/trade/programs-administration/trade-remedies) and [USMCA Free Trade Agreement Guidance](https://www.cbp.gov/trade/priority-issues/trade-agreements/free-trade-agreements/USMCA)
7. **World Trade Organization (WTO):** [Tariffs & Market Access Overview](https://www.wto.org/english/tratop_e/tariffs_e/tariffs_e.htm)
8. **Federal LTL Dispute Statutes:** [49 U.S.C. § 13710 (180-Day Billing Dispute Window)](https://www.law.cornell.edu/uscode/text/49/13710) and [49 CFR Part 378 — Procedures Governing Overcharge Claims](https://www.ecfr.gov/current/title-49/subtitle-B/chapter-III/subchapter-B/part-378)
9. **EU / UK / AU Customs Authorities:** [European Commission Customs Duty Calculation](https://taxation-customs.ec.europa.eu/customs-4/calculation-customs-duties_en), [UK HMRC Trade Tariff](https://www.gov.uk/trade-tariff), [UK Postponed VAT Accounting (PVA)](https://www.gov.uk/guidance/check-when-you-can-account-for-import-vat-on-your-vat-return), and [Australian Border Force Import GST (VoTI)](https://www.abf.gov.au/importing-exporting-and-manufacturing/importing/cost-of-importing-goods/gst-and-other-taxes)

---

## Interactive Browser Calculators & Companion Open Benchmarks

- **[TradeProfit Studio](https://tradeprofit.windseed.app/):** Local-first browser calculators for [Landed Cost & Duty](https://tradeprofit.windseed.app/tools/landed-cost-duty-calculator), [2026 13-Tier NMFC Freight Class & Container Packing](https://tradeprofit.windseed.app/tools/freight-class-pallet-load), [5-Marketplace Profit & Return Drag](https://tradeprofit.windseed.app/tools/marketplace-fee-profit-calc), and the [2026 US Import Tariffs & NMFC Research Report](https://tradeprofit.windseed.app/guides/us-import-tariffs-section-301-and-nmfc-density-2026-research-report).
- **[FleetTax Studio](https://fleettax.windseed.app/):** Commercial trucking IFTA 58-jurisdiction diesel tax, per-mile cost, and carrier compliance calculators for U.S. drayage and inland LTL fleets.
- **[LedgerKit](https://ledgerkit.windseed.app/):** Browser-local commercial invoicing, purchase-order, and cash-flow bookkeeping tools for importers and B2B wholesalers.
- **[WindSeed Web Tools Directory](https://windseed.app/web-tools):** Complete catalog of privacy-first financial, trade, and operations calculators.

---

## License

Released under the [MIT License](LICENSE). Data is compiled for analytical modeling and education; always confirm binding 10-digit HTS classifications and Chapter 99 exclusions with a licensed customs broker before filing CBP Form 7501.
