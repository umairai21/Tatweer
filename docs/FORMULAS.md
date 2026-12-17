# Advice formulas

Code: `backend/app/advice/formulas.py`. Constants: `backend/app/advice/config.py`.
Every number the app advises comes from these formulas. No free text or AI decides a number.

Units: ET in mm/day, volumes in litres per palm per day, EC in dS/m, flow in L/min.

## Step 1: daily water loss

| Formula | Notes |
|---|---|
| `ET0` | Open-Meteo daily `et0_fao_evapotranspiration`, timezone `Asia/Dubai` (FAO-56 Penman-Monteith). |
| `ETc = Kc * ET0` | `Kc` from config, or a per-farm override. |
| `net_L = ETc * spacing² * cover_factor` | 1 mm over 1 m² = 1 litre. |

## Step 2: leaching (salt)

| Formula | Notes |
|---|---|
| `LR = ECw / (5 * ECe_threshold - ECw)` | FAO-29 style leaching requirement. ECw is the blended EC if the farm has RO, otherwise the well EC, otherwise the config default. Clamped to `[0, lr_max]`. If the denominator is ≤ 0, LR = `lr_max`. |
| `gross_L = net_L / ((1 - LR) * efficiency)` | Efficiency depends on irrigation type. |
| `pump_minutes = gross_L / flow` | Only when the flow rate is known and > 0. |

## Step 3: RO blending (farms with RO only)

| Formula | Notes |
|---|---|
| `f = (EC_well - EC_target) / (EC_well - EC_RO)` | Share of RO water. Clamped to `[0, 1]`. `f = 0` if `EC_well ≤ EC_target` (RO not needed) or `EC_well ≤ EC_RO` (bad reading, RO can't help). |
| `EC_blend = f * EC_RO + (1 - f) * EC_well` | Used as ECw in Step 2. |
| `RO_L = f * advised_L` | Uses the advised (safe) volume, not the raw need. See DECISIONS.md. |
| `brine_L = RO_L * (1 - r) / r` | `r` = RO recovery. |
| `brine_avoided_L = (advised_L - RO_L) * (1 - r) / r` | Compared with running 100% RO. |

**Unit capacity.** When the RO output is known, the farm's daily RO water can't exceed `ro_output_lph * ro_max_hours_per_day`. `limit_ro_share` finds the largest `f` that fits and adds the note `ro_limited`. Less RO water means saltier water and more leaching, so `f` is found by bisection.

## Step 4: safety rules

1. If `need ≥ baseline`, advise `need` (note `above_baseline` if higher).
2. Otherwise, advise `min(baseline, max(target_fraction * need, floor))`, where
   `floor = baseline * max(0, 1 - max_weekly_cut * week)` and `week = days_since_start // 7 + 1`.
   Week 1 is at most 15% below baseline, week 2 at most 30% below, and so on, until advice reaches the need.
3. Always: `advised ≥ min_fraction_of_need * need`.

Weather fallback, in order: live ET0, then the farm's last successful ET0, then the monthly average table.

## Step 5: savings

`saving = baseline - actual` per palm, counted only on days the farmer pressed **Done**. Farm total = sum × palms.
A day where the farmer used more than baseline counts as a negative saving.

In dirhams: `saved litres × monthly pumping cost / (baseline × palms × 365/12)`. The farmer gives the cost; without it we show no money. This is an estimate: it assumes pumping cost falls in step with the water pumped, so fixed charges make the real saving smaller.

## Constants and their status

`SOURCED`: from the source in brackets, listed below. `ASSUMPTION`: no single published value; used only until the farmer gives a reading. `VERIFY`: still to be checked against FAO-56, FAO-29 or ICBA.

| Constant | Value | Unit | Status | Source / note |
|---|---|---|---|---|
| `kc_default` | 0.95 | – | SOURCED | FAO-56 Table 12, date palms [1]. UAE trials on three varieties also found `ETc = 0.95 × canopy cover × ET0` [2]. |
| `cover_factor` | 0.45 | – | SOURCED, rounded up | Share of the palm's ground that its canopy shades. See [Canopy cover](#canopy-cover). |
| `default_spacing_m` | 8 | m | – | From the brief. |
| `ece_threshold_ds_m` | 4.0 | dS/m | SOURCED | FAO-29 Table 4, date palm, 100% yield [3]. |
| `default_ec_water_ds_m` | 4.0 | dS/m | ASSUMPTION | Used when there is no well reading. Liwa farm managers reported about 2,000 to 22,000 TDS [6], roughly 3 to 34 dS/m at 640 mg/L per dS/m, so no value is typical. |
| `lr_max` | 0.3 | – | VERIFY | Brief, "for example 0.3". |
| `efficiency` drip / bubbler / flood | 0.9 / 0.8 / 0.6 | – | VERIFY | Brief. |
| `ec_target_ds_m` | 2.7 | dS/m | SOURCED | FAO-29 Table 4, date palm, 100% yield [3]. |
| `default_ec_ro_ds_m` | 0.5 | dS/m | ASSUMPTION | Used when the RO output is not measured. We found no measured value for farm units in the UAE. |
| `ro_recovery` | 0.65 | – | VERIFY | Brief: 30–40% rejected as brine. |
| `ro_max_hours_per_day` | 24 | h | – | Physical limit. Lower it if units need rest. |
| `target_fraction_of_need` | 1.0 | – | VERIFY | Full need. |
| `min_fraction_of_need` | 0.65 | – | VERIFY | Brief. Southern Iraq study: 45% of need gave ~30% less yield; 65–85% much safer. |
| `max_weekly_cut_vs_baseline` | 0.15 | – | VERIFY | Brief. |
| `monthly_et0_mm` | 3.84 … 10.29 | mm/day | VERIFY | Open-Meteo archive, Liwa (23.13 N, 53.79 E), 2015–2024 monthly means. |
| `explain_temp_delta_c` | 1.0 | °C | UI | Display only. |
| `explain_wind_delta_kmh` | 5.0 | km/h | UI | Display only. |

Bump `CONFIG_VERSION` in `config.py` whenever any value changes. It is stored on every advice row.

### Canopy cover

- Trial palms near Dubai, 8 × 8 m apart and watered at 5 dS/m, shaded 0.26 to 0.34 of their ground [2].
- Ten commercial farms in Abu Dhabi had a median water use of 70 kL per palm per year [5]. We read only the abstract of this paper. At 8 × 8 m and Liwa's mean ET0 of 7.1 mm/day, that equals a cover of 0.44: `70,000 / 365 / (0.95 × 64 × 7.1)`.

We use 0.45, because a lower default could under-water larger palms.

**Check against the trials.** For Lulu palms at 5 dS/m, the study recommends 210 L per palm per day on average over the year [4]. With the trials' average cover (0.30), our formula gives 206 L (drip). With our default of 0.45, it gives 309 L.

### Sources

1. Allen et al. (1998), [FAO Irrigation and Drainage Paper 56, Chapter 6](https://www.fao.org/4/x0490e/x0490e0b.htm).
2. Al-Muaini et al. (2019), [three date palm varieties](https://www.biosaline.org/sites/default/files/publicationsfile/al_muaini_et_al._three_date_cv_agwat_222_2019.pdf), Agricultural Water Management 222, 213–220.
3. Ayers and Westcot, [FAO Irrigation and Drainage Paper 29, Rev. 1](https://www.fao.org/4/t0234e/t0234e03.htm).
4. Al-Muaini et al. (2019), [Lulu date palms](https://www.biosaline.org/sites/default/files/publicationsfile/al-muaini_dakheel_2019_-_date_palm.pdf), Agricultural Water Management 211, 123–131.
5. Al-Muaini et al. (2019), [commercial farms, abstract](https://ideas.repec.org/a/eee/agiwat/v223y2019ic47.html), Agricultural Water Management 223, 105702.
6. Fragaszy and McDonnell (2016), [Groundwater governance in Liwa](https://gw-mena.iwmi.org/wp-content/uploads/sites/3/2017/04/Rep.15-Groundwater-governance-in-Liwa-oasis-report_final_cover.pdf), IWMI, pages 40–41.
