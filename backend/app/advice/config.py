"""
Every constant used by the advice logic lives here. Nothing else in the code
may hard-code a number that changes the advice.

Tags:
  VERIFY       value must be checked against FAO-56 / FAO-29 / ICBA (or other
               cited) sources by a human before we rely on it.
  PLACEHOLDER  value was picked only so the app runs; there is no source yet.
               The team MUST replace it and record the justification in
               docs/FORMULAS.md.
  UI           display-only threshold; does not change any number we advise.

Bump CONFIG_VERSION whenever any value below changes. It is stored on every
advice row so we can later explain which constants produced which advice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CONFIG_VERSION = "2026-12-16.1"


@dataclass(frozen=True)
class AdviceConfig:
    version: str = CONFIG_VERSION

    # ---- Step 1: daily water loss -----------------------------------------
    # Crop coefficient for mature date palm (unitless). Can be overridden per farm.
    # VERIFY PLACEHOLDER: FAO-56 gives date palm Kc of about 0.9 to 1.0. A UAE field
    # pilot (Al-Muaini et al., ICBA, 2014 data, Lulu cultivar) measured actual
    # palm water use at less than half the FAO-56 guideline. That is one small
    # study, so the team must pick and justify this value. 0.9 is the low end of
    # the FAO-56 range and is only a starting point.
    kc_default: float = 0.9

    # Fraction of the palm's ground area (spacing x spacing) that is actually
    # wetted/shaded (unitless, 0..1).
    # VERIFY PLACEHOLDER: no source yet.
    cover_factor: float = 0.5

    # Default palm spacing (metres, square grid). From the brief: 8 x 8.
    default_spacing_m: float = 8.0

    # ---- Step 2: leaching for salt ------------------------------------------
    # Soil salinity (ECe, dS/m) that date palm tolerates without yield loss.
    # VERIFY: brief states "about 4 dS/m" (check FAO-29 salt tolerance tables).
    ece_threshold_ds_m: float = 4.0

    # Salinity of applied water (dS/m) used when the farm has no reading yet.
    # VERIFY PLACEHOLDER: no source yet; replace with a typical Liwa well value.
    default_ec_water_ds_m: float = 4.0

    # Upper clamp on the leaching requirement (unitless, 0..1), so bad EC inputs
    # cannot blow up the advised volume. From the brief: "for example 0.3".
    # VERIFY
    lr_max: float = 0.3

    # Application efficiency by irrigation type (unitless, 0..1).
    # VERIFY: values from the brief (drip 0.9, bubbler 0.8, flood 0.6).
    efficiency: dict[str, float] = field(
        default_factory=lambda: {"drip": 0.9, "bubbler": 0.8, "flood": 0.6}
    )

    # ---- Step 3: RO blending ------------------------------------------------
    # Irrigation water salinity (dS/m) for full date yield; target of the blend.
    # VERIFY: brief states "about 2.7 dS/m" (check FAO-29).
    ec_target_ds_m: float = 2.7

    # RO product salinity (dS/m) used when the farmer has not measured it.
    # VERIFY PLACEHOLDER: no source yet.
    default_ec_ro_ds_m: float = 0.5

    # RO recovery: fraction of feed water that comes out as product (0..1).
    # VERIFY: brief states "about 0.65" (30 to 40% rejected as brine).
    ro_recovery: float = 0.65

    # Most hours an RO unit can run in one day. 24 is the physical limit; lower it
    # if units need rest or cleaning time.
    ro_max_hours_per_day: float = 24.0

    # ---- Step 4: safety rules -------------------------------------------------
    # Fraction of the computed gross need we aim for (unitless). 1.0 = full need.
    # Kept configurable so deficit irrigation can be studied later; the
    # min_fraction_of_need clamp below always applies.
    # VERIFY
    target_fraction_of_need: float = 1.0

    # Never advise less than this share of the computed gross need.
    # From the brief (default 0.65). Southern Iraq study: palms on 45% of need
    # yielded about 30% less; 65 to 85% was much safer. VERIFY
    min_fraction_of_need: float = 0.65

    # Max cut below the farm's baseline per week of using the app
    # (fraction of baseline). From the brief (default 0.15). VERIFY
    max_weekly_cut_vs_baseline: float = 0.15

    # ---- Weather fallback ------------------------------------------------------
    # Mean daily ET0 (mm/day) by month for Liwa (23.13 N, 53.79 E), used only
    # when live weather fails and the farm has no earlier successful ET0.
    # Source: Open-Meteo historical archive, daily et0_fao_evapotranspiration,
    # 2015-01-01 to 2024-12-31, averaged per calendar month (computed 2026-12-14).
    # VERIFY against a local station (e.g. NCM) if available.
    monthly_et0_mm: dict[int, float] = field(
        default_factory=lambda: {
            1: 3.84, 2: 5.01, 3: 6.70, 4: 8.38, 5: 9.83, 6: 10.29,
            7: 9.46, 8: 8.88, 9: 7.77, 10: 6.51, 11: 4.89, 12: 3.78,
        }
    )

    # ---- Salinity trend warning -----------------------------------------------
    # Warn when well EC rose more than this fraction over the window. From the
    # brief (5% over 4 weeks). Warning only; does not change advised litres.
    ec_warning_rise_fraction: float = 0.05
    ec_warning_window_days: int = 28

    # ---- Explanation line (UI only) -----------------------------------------
    # UI: change in max temperature (deg C) vs yesterday that counts as "hotter"/"cooler".
    explain_temp_delta_c: float = 1.0
    # UI: change in max wind (km/h) vs yesterday that counts as "windier"/"calmer".
    explain_wind_delta_kmh: float = 5.0


DEFAULT_CONFIG = AdviceConfig()
