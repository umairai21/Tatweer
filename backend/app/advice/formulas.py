"""
Pure advice formulas. No I/O, no database, no network: everything is a
function of its inputs plus an AdviceConfig. See docs/FORMULAS.md.

Units: mm/day for ET, litres per palm per day for volumes, dS/m for EC,
litres per minute for flow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Optional

from .config import DEFAULT_CONFIG, AdviceConfig

IRRIGATION_TYPES = ("drip", "bubbler", "flood")

# Weather sources, in order of preference.
SOURCE_LIVE = "live"
SOURCE_LAST_GOOD = "last_good"
SOURCE_MONTHLY = "monthly_average"


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


# ---- Step 1: daily water loss ------------------------------------------------

def crop_et_mm(et0_mm: float, kc: float) -> float:
    """ETc = Kc * ET0 (mm/day). Negative inputs are treated as 0."""
    return max(0.0, kc) * max(0.0, et0_mm)


def net_litres_per_palm(etc_mm: float, spacing_m: float, cover_factor: float) -> float:
    """net_L = ETc_mm * (spacing^2) * cover_factor. 1 mm over 1 m2 = 1 litre."""
    if spacing_m <= 0:
        raise ValueError("spacing_m must be > 0")
    return max(0.0, etc_mm) * spacing_m * spacing_m * _clamp(cover_factor, 0.0, 1.0)


# ---- Step 2: leaching ----------------------------------------------------------

def leaching_requirement(ec_water: float, ece_threshold: float, lr_max: float) -> float:
    """LR = ECw / (5 * ECe_threshold - ECw), clamped to [0, lr_max].

    If the denominator is <= 0 (water saltier than 5x the threshold) the
    formula breaks down; we return lr_max rather than a negative or infinite value.
    """
    if ec_water <= 0:
        return 0.0
    denom = 5.0 * ece_threshold - ec_water
    if denom <= 0:
        return lr_max
    return _clamp(ec_water / denom, 0.0, lr_max)


def gross_litres(net_l: float, lr: float, efficiency: float) -> float:
    """gross_L = net_L / ((1 - LR) * efficiency)."""
    if not 0 < efficiency <= 1:
        raise ValueError("efficiency must be in (0, 1]")
    if not 0 <= lr < 1:
        raise ValueError("lr must be in [0, 1)")
    return net_l / ((1.0 - lr) * efficiency)


def pump_minutes(litres: float, flow_lpm: Optional[float]) -> Optional[float]:
    """Minutes per palm, or None when the flow rate is unknown or not positive."""
    if flow_lpm is None or flow_lpm <= 0:
        return None
    return litres / flow_lpm


def baseline_litres_from_minutes(minutes: float, flow_lpm: float) -> float:
    """Convert a baseline given in pump minutes to litres per palm."""
    if flow_lpm <= 0:
        raise ValueError("flow_lpm must be > 0 to convert minutes to litres")
    return minutes * flow_lpm


# ---- Step 3: RO blending -------------------------------------------------------

def ro_blend_share(ec_well: float, ec_ro: float, ec_target: float) -> float:
    """f = (EC_well - EC_target) / (EC_well - EC_RO), clamped to [0, 1].

    f = 0 when the well water is already at or below the target, and also when
    the RO output is not less salty than the well (RO cannot help; bad input).
    """
    if ec_well <= ec_target:
        return 0.0
    if ec_well <= ec_ro:
        return 0.0
    return _clamp((ec_well - ec_target) / (ec_well - ec_ro), 0.0, 1.0)


def blended_ec(share_ro: float, ec_well: float, ec_ro: float) -> float:
    """Salinity of the mix (linear mixing of EC)."""
    return share_ro * ec_ro + (1.0 - share_ro) * ec_well


@dataclass(frozen=True)
class RoVolumes:
    ro_litres: float        # RO product water needed
    brine_litres: float     # brine produced making that RO water
    brine_avoided_litres: float  # vs. running 100% RO for the same volume


def ro_volumes(applied_l: float, share_ro: float, recovery: float) -> RoVolumes:
    """RO water = f * applied. Brine = RO * (1 - r) / r.
    Brine avoided vs 100% RO = (applied - RO) * (1 - r) / r."""
    if not 0 < recovery <= 1:
        raise ValueError("recovery must be in (0, 1]")
    ratio = (1.0 - recovery) / recovery
    ro = share_ro * applied_l
    return RoVolumes(ro, ro * ratio, (applied_l - ro) * ratio)


def limit_ro_share(share: float, capacity_l: float, farm_litres: Callable[[float], float]) -> float:
    """Largest share (up to `share`) whose RO water fits in the unit's daily output.

    `farm_litres(share)` is the farm's total for that share. It depends on the share,
    because less RO water means saltier water and more leaching, so we search for it.
    """
    if share * farm_litres(share) <= capacity_l:
        return share
    lo, hi = 0.0, share
    for _ in range(40):
        mid = (lo + hi) / 2
        if mid * farm_litres(mid) <= capacity_l:
            lo = mid
        else:
            hi = mid
    return lo


# ---- Step 4: safety rules --------------------------------------------------------

def week_index(days_since_start: int) -> int:
    """Day 0..6 -> week 1, day 7..13 -> week 2, ..."""
    return max(0, days_since_start) // 7 + 1


def step_down_floor(baseline_l: float, days_since_start: int, max_weekly_cut: float) -> float:
    """Lowest amount allowed this week: baseline * (1 - cut * week), never < 0.

    Week 1 may be at most `cut` below baseline, week 2 at most 2*cut, and so on.
    """
    return baseline_l * max(0.0, 1.0 - max_weekly_cut * week_index(days_since_start))


def apply_safety(
    need_l: float,
    baseline_l: float,
    days_since_start: int,
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> tuple[float, tuple[str, ...]]:
    """Turn the computed gross need into the advised litres per palm.

    Returns (advised_litres, notes). Rules:
      1. If need >= baseline, advise the need (note 'above_baseline' if higher).
      2. Otherwise aim for target_fraction_of_need * need, but never drop below
         this week's step-down floor (note 'stepping_down' when the floor binds),
         and never go above the baseline.
      3. Always: advised >= min_fraction_of_need * need.
    """
    if baseline_l <= 0:
        raise ValueError("baseline_l must be > 0")
    notes: list[str] = []
    if need_l >= baseline_l:
        advised = need_l
        if need_l > baseline_l:
            notes.append("above_baseline")
    else:
        target = need_l * cfg.target_fraction_of_need
        floor = step_down_floor(baseline_l, days_since_start, cfg.max_weekly_cut_vs_baseline)
        advised = min(baseline_l, max(target, floor))
        if floor > target:
            notes.append("stepping_down")
    minimum = need_l * cfg.min_fraction_of_need
    if advised < minimum:
        advised = minimum
        notes.append("min_need_applied")
    return advised, tuple(notes)


# ---- Weather fallback and explanation -------------------------------------------

def resolve_et0(
    live_et0: Optional[float],
    last_good_et0: Optional[float],
    month: int,
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> tuple[float, str]:
    """Pick ET0: live, else the farm's last successful value, else monthly average."""
    if live_et0 is not None and live_et0 >= 0:
        return live_et0, SOURCE_LIVE
    if last_good_et0 is not None and last_good_et0 >= 0:
        return last_good_et0, SOURCE_LAST_GOOD
    return cfg.monthly_et0_mm[month], SOURCE_MONTHLY


def explanation_reasons(
    tmax_today: Optional[float],
    tmax_yesterday: Optional[float],
    wind_today: Optional[float],
    wind_yesterday: Optional[float],
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> tuple[str, ...]:
    """Translation keys for the 'why' line, e.g. ('hotter', 'windier').
    Returns ('similar',) when nothing changed enough, () when data is missing."""
    reasons: list[str] = []
    have_any = False
    if tmax_today is not None and tmax_yesterday is not None:
        have_any = True
        d = tmax_today - tmax_yesterday
        if d >= cfg.explain_temp_delta_c:
            reasons.append("hotter")
        elif d <= -cfg.explain_temp_delta_c:
            reasons.append("cooler")
    if wind_today is not None and wind_yesterday is not None:
        have_any = True
        d = wind_today - wind_yesterday
        if d >= cfg.explain_wind_delta_kmh:
            reasons.append("windier")
        elif d <= -cfg.explain_wind_delta_kmh:
            reasons.append("calmer")
    if have_any and not reasons:
        reasons.append("similar")
    return tuple(reasons)


# ---- Step 5: savings ---------------------------------------------------------------

def daily_saving_litres(baseline_l: float, actual_l: Optional[float]) -> Optional[float]:
    """baseline - actual, per palm. None (not counted) when the day was not logged.
    Can be negative if the farmer applied more than their baseline."""
    if actual_l is None:
        return None
    return baseline_l - actual_l


def total_saving_litres(baseline_l: float, actuals: list[Optional[float]], palms: int) -> float:
    """Farm-wide litres saved over the logged days only."""
    return sum(s for a in actuals if (s := daily_saving_litres(baseline_l, a)) is not None) * palms


# ---- Salinity trend ----------------------------------------------------------------

def ec_rising_warning(
    readings: list[tuple[date, float]],
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> bool:
    """True if the latest well EC is more than ec_warning_rise_fraction above the
    oldest reading within ec_warning_window_days before it.
    `readings` is a list of (date, ec_well) in any order."""
    if len(readings) < 2:
        return False
    rs = sorted(readings)
    latest_day, latest_ec = rs[-1]
    window = [ec for d, ec in rs[:-1] if (latest_day - d).days <= cfg.ec_warning_window_days]
    if not window or window[0] <= 0:
        return False
    return latest_ec > window[0] * (1.0 + cfg.ec_warning_rise_fraction)


# ---- Orchestration ------------------------------------------------------------------

@dataclass(frozen=True)
class FarmInputs:
    palms: int
    irrigation_type: str
    baseline_litres_per_palm: float
    has_ro: bool = False
    spacing_m: Optional[float] = None
    flow_lpm: Optional[float] = None
    kc_override: Optional[float] = None
    ec_well: Optional[float] = None      # latest reading, dS/m
    ec_ro: Optional[float] = None        # latest reading, dS/m
    ro_output_lph: Optional[float] = None  # RO product, litres per hour
    days_since_start: int = 0


@dataclass(frozen=True)
class WeatherInputs:
    et0_mm: float
    source: str = SOURCE_LIVE
    tmax_c: Optional[float] = None
    wind_max_kmh: Optional[float] = None
    tmax_c_yesterday: Optional[float] = None
    wind_max_kmh_yesterday: Optional[float] = None


@dataclass(frozen=True)
class Advice:
    et0_mm: float
    weather_source: str
    kc: float
    etc_mm: float
    net_l: float              # per palm
    ec_applied: float         # EC of water applied (blend if RO)
    lr: float
    efficiency: float
    need_l: float             # computed gross need per palm
    advised_l: float          # what we tell the farmer, per palm
    baseline_l: float
    minutes: Optional[float]  # per palm, None if flow unknown
    farm_total_l: float
    ro_share: Optional[float]         # None if farm has no RO
    ro_litres: Optional[float]        # per palm
    brine_litres: Optional[float]     # per palm
    brine_avoided_l: Optional[float]  # per palm
    reasons: tuple[str, ...]
    notes: tuple[str, ...]
    config_version: str


def compute_advice(
    farm: FarmInputs,
    weather: WeatherInputs,
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> Advice:
    if farm.irrigation_type not in cfg.efficiency:
        raise ValueError(f"unknown irrigation_type: {farm.irrigation_type}")
    if farm.palms <= 0:
        raise ValueError("palms must be > 0")

    notes: list[str] = []
    if weather.source != SOURCE_LIVE:
        notes.append(f"weather_{weather.source}")

    kc = farm.kc_override if farm.kc_override is not None else cfg.kc_default
    spacing = farm.spacing_m if farm.spacing_m and farm.spacing_m > 0 else cfg.default_spacing_m
    etc = crop_et_mm(weather.et0_mm, kc)
    net = net_litres_per_palm(etc, spacing, cfg.cover_factor)

    if farm.ec_well is None:
        notes.append("no_ec_reading")
        ec_well = cfg.default_ec_water_ds_m
    else:
        ec_well = farm.ec_well

    eff = cfg.efficiency[farm.irrigation_type]

    def plan(ec: float) -> tuple[float, float, float, tuple[str, ...]]:
        """(leaching, need, advised, safety notes) for water of this salinity."""
        lr = leaching_requirement(ec, cfg.ece_threshold_ds_m, cfg.lr_max)
        need = gross_litres(net, lr, eff)
        return lr, need, *apply_safety(need, farm.baseline_litres_per_palm, farm.days_since_start, cfg)

    ro_share: Optional[float] = None
    ec_applied = ec_well
    if farm.has_ro:
        ec_ro = farm.ec_ro if farm.ec_ro is not None else cfg.default_ec_ro_ds_m
        ro_share = ro_blend_share(ec_well, ec_ro, cfg.ec_target_ds_m)
        if ec_well <= cfg.ec_target_ds_m:
            notes.append("ro_not_needed")
        elif ec_well <= ec_ro:
            notes.append("ro_ineffective")
        if farm.ro_output_lph:
            wanted = ro_share
            ro_share = limit_ro_share(
                wanted,
                farm.ro_output_lph * cfg.ro_max_hours_per_day,
                lambda f: plan(blended_ec(f, ec_well, ec_ro))[2] * farm.palms,
            )
            if ro_share < wanted:
                notes.append("ro_limited")
        ec_applied = blended_ec(ro_share, ec_well, ec_ro)

    lr, need, advised, safety_notes = plan(ec_applied)
    notes.extend(safety_notes)

    ro_l = brine_l = avoided_l = None
    if ro_share is not None:
        v = ro_volumes(advised, ro_share, cfg.ro_recovery)
        ro_l, brine_l, avoided_l = v.ro_litres, v.brine_litres, v.brine_avoided_litres

    return Advice(
        et0_mm=weather.et0_mm,
        weather_source=weather.source,
        kc=kc,
        etc_mm=etc,
        net_l=net,
        ec_applied=ec_applied,
        lr=lr,
        efficiency=eff,
        need_l=need,
        advised_l=advised,
        baseline_l=farm.baseline_litres_per_palm,
        minutes=pump_minutes(advised, farm.flow_lpm),
        farm_total_l=advised * farm.palms,
        ro_share=ro_share,
        ro_litres=ro_l,
        brine_litres=brine_l,
        brine_avoided_l=avoided_l,
        reasons=explanation_reasons(
            weather.tmax_c, weather.tmax_c_yesterday,
            weather.wind_max_kmh, weather.wind_max_kmh_yesterday, cfg,
        ),
        notes=tuple(notes),
        config_version=cfg.version,
    )
