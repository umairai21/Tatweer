"""Unit tests for the advice formulas. Fixed ET0, no network."""

from dataclasses import replace

import pytest

from app.advice.config import AdviceConfig
from app.advice import formulas as f

CFG = AdviceConfig()


# ---- Step 1 ---------------------------------------------------------------------

def test_crop_et():
    assert f.crop_et_mm(8.0, 0.9) == pytest.approx(7.2)
    assert f.crop_et_mm(-1.0, 0.9) == 0.0


def test_net_litres_one_mm_per_m2_is_one_litre():
    assert f.net_litres_per_palm(1.0, 1.0, 1.0) == pytest.approx(1.0)
    assert f.net_litres_per_palm(7.2, 8.0, 0.5) == pytest.approx(230.4)


def test_net_litres_rejects_zero_spacing():
    with pytest.raises(ValueError):
        f.net_litres_per_palm(5.0, 0.0, 0.5)


# ---- Step 2 ---------------------------------------------------------------------

def test_leaching_requirement_formula():
    assert f.leaching_requirement(4.0, 4.0, 0.3) == pytest.approx(0.25)
    assert f.leaching_requirement(2.0, 4.0, 0.3) == pytest.approx(2.0 / 18.0)


def test_leaching_clamped_to_max():
    assert f.leaching_requirement(10.0, 4.0, 0.3) == 0.3   # 10/10 = 1.0 -> 0.3


def test_leaching_denominator_zero_or_negative_returns_max():
    assert f.leaching_requirement(20.0, 4.0, 0.3) == 0.3
    assert f.leaching_requirement(50.0, 4.0, 0.3) == 0.3


def test_leaching_zero_or_negative_ec_is_zero():
    assert f.leaching_requirement(0.0, 4.0, 0.3) == 0.0
    assert f.leaching_requirement(-2.0, 4.0, 0.3) == 0.0


def test_gross_litres():
    assert f.gross_litres(230.4, 0.25, 0.9) == pytest.approx(230.4 / 0.675)
    assert f.gross_litres(100.0, 0.0, 1.0) == pytest.approx(100.0)


@pytest.mark.parametrize("lr,eff", [(0.1, 0.0), (0.1, 1.5), (1.0, 0.9), (-0.1, 0.9)])
def test_gross_litres_rejects_bad_inputs(lr, eff):
    with pytest.raises(ValueError):
        f.gross_litres(100.0, lr, eff)


def test_pump_minutes():
    assert f.pump_minutes(120.0, 8.0) == pytest.approx(15.0)


@pytest.mark.parametrize("flow", [None, 0.0, -3.0])
def test_pump_minutes_unknown_or_zero_flow(flow):
    assert f.pump_minutes(120.0, flow) is None


def test_baseline_from_minutes():
    assert f.baseline_litres_from_minutes(30, 10) == 300
    with pytest.raises(ValueError):
        f.baseline_litres_from_minutes(30, 0)


# ---- Step 3 ---------------------------------------------------------------------

def test_ro_blend_share_formula():
    # (6 - 2.7) / (6 - 0.5) = 0.6
    assert f.ro_blend_share(6.0, 0.5, 2.7) == pytest.approx(0.6)


def test_ro_blend_share_well_below_or_at_target_is_zero():
    assert f.ro_blend_share(2.0, 0.5, 2.7) == 0.0
    assert f.ro_blend_share(2.7, 0.5, 2.7) == 0.0


def test_ro_blend_share_bad_ro_reading_is_zero():
    assert f.ro_blend_share(5.0, 5.0, 2.7) == 0.0
    assert f.ro_blend_share(5.0, 7.0, 2.7) == 0.0


def test_ro_blend_share_clamped_to_one():
    # RO output above target: even 100% RO cannot reach target -> f capped at 1
    assert f.ro_blend_share(6.0, 3.0, 2.7) == pytest.approx(1.0)


def test_blend_hits_target():
    share = f.ro_blend_share(6.0, 0.5, 2.7)
    assert f.blended_ec(share, 6.0, 0.5) == pytest.approx(2.7)


def test_ro_volumes():
    v = f.ro_volumes(100.0, 0.6, 0.65)
    ratio = 0.35 / 0.65
    assert v.ro_litres == pytest.approx(60.0)
    assert v.brine_litres == pytest.approx(60.0 * ratio)
    assert v.brine_avoided_litres == pytest.approx(40.0 * ratio)


def test_ro_volumes_rejects_bad_recovery():
    with pytest.raises(ValueError):
        f.ro_volumes(100.0, 0.5, 0.0)


# ---- Step 4: safety -------------------------------------------------------------

def test_week_index():
    assert [f.week_index(d) for d in (0, 6, 7, 13, 14)] == [1, 1, 2, 2, 3]
    assert f.week_index(-5) == 1


def test_step_down_floor():
    assert f.step_down_floor(400, 0, 0.15) == pytest.approx(340)
    assert f.step_down_floor(400, 7, 0.15) == pytest.approx(280)
    assert f.step_down_floor(400, 1000, 0.15) == 0.0


def test_safety_first_week_cut_at_most_15_percent():
    advised, notes = f.apply_safety(200.0, 400.0, 0, CFG)
    assert advised == pytest.approx(340.0)
    assert "stepping_down" in notes


def test_safety_steps_down_week_by_week_until_need():
    seen = [f.apply_safety(200.0, 400.0, d, CFG)[0] for d in (0, 7, 14, 21)]
    assert seen == pytest.approx([340.0, 280.0, 220.0, 200.0])


def test_safety_need_above_baseline_shows_need():
    advised, notes = f.apply_safety(500.0, 400.0, 30, CFG)
    assert advised == 500.0
    assert notes == ("above_baseline",)


def test_safety_need_equal_baseline_no_note():
    assert f.apply_safety(400.0, 400.0, 0, CFG) == (400.0, ())


def test_safety_never_below_min_fraction_of_need():
    deficit = replace(CFG, target_fraction_of_need=0.4)
    advised, notes = f.apply_safety(200.0, 400.0, 100, deficit)
    assert advised == pytest.approx(130.0)   # 0.65 * 200
    assert "min_need_applied" in notes


def test_safety_rejects_missing_baseline():
    with pytest.raises(ValueError):
        f.apply_safety(200.0, 0.0, 0, CFG)


# ---- Weather fallback & explanation ---------------------------------------------

def test_resolve_et0_live():
    assert f.resolve_et0(7.5, 6.0, 6, CFG) == (7.5, f.SOURCE_LIVE)


def test_resolve_et0_missing_weather_uses_last_good():
    assert f.resolve_et0(None, 6.0, 6, CFG) == (6.0, f.SOURCE_LAST_GOOD)


def test_resolve_et0_missing_everything_uses_monthly_table():
    assert f.resolve_et0(None, None, 6, CFG) == (CFG.monthly_et0_mm[6], f.SOURCE_MONTHLY)


def test_monthly_table_complete():
    assert sorted(CFG.monthly_et0_mm) == list(range(1, 13))


def test_explanation_hotter_windier():
    assert f.explanation_reasons(44, 41, 30, 20, CFG) == ("hotter", "windier")


def test_explanation_cooler_calmer():
    assert f.explanation_reasons(38, 41, 10, 20, CFG) == ("cooler", "calmer")


def test_explanation_similar_and_missing():
    assert f.explanation_reasons(41, 41.5, 20, 22, CFG) == ("similar",)
    assert f.explanation_reasons(None, 41, None, None, CFG) == ()


# ---- Step 5: savings --------------------------------------------------------------

def test_daily_saving():
    assert f.daily_saving_litres(400, 340) == 60
    assert f.daily_saving_litres(400, 450) == -50
    assert f.daily_saving_litres(400, None) is None


def test_total_saving_counts_only_logged_days():
    assert f.total_saving_litres(400, [340, None, 300, None], palms=10) == (60 + 100) * 10


# ---- Full pipeline ----------------------------------------------------------------

BASE_FARM = f.FarmInputs(palms=100, irrigation_type="drip", baseline_litres_per_palm=400,
                         spacing_m=8, flow_lpm=8)
BASE_WX = f.WeatherInputs(et0_mm=8.0)


def test_compute_advice_worked_example():
    a = f.compute_advice(BASE_FARM, BASE_WX, CFG)
    # ETc 7.6, net 218.88, no EC reading -> default 4.0 -> LR 0.25, drip 0.9
    assert a.net_l == pytest.approx(218.88)
    assert a.lr == pytest.approx(0.25)
    assert a.need_l == pytest.approx(218.88 / 0.675)
    assert a.advised_l == pytest.approx(340)  # week 1: at most 15% below the usual 400 L
    assert a.minutes == pytest.approx(a.advised_l / 8)
    assert a.farm_total_l == pytest.approx(a.advised_l * 100)
    assert "no_ec_reading" in a.notes
    assert a.ro_share is None and a.brine_avoided_l is None
    assert a.config_version == CFG.version


def test_compute_advice_no_flow_hides_minutes():
    a = f.compute_advice(replace(BASE_FARM, flow_lpm=None), BASE_WX, CFG)
    assert a.minutes is None


def test_compute_advice_kc_override():
    a = f.compute_advice(replace(BASE_FARM, kc_override=0.45), BASE_WX, CFG)
    assert a.kc == 0.45
    assert a.net_l == pytest.approx(8.0 * 0.45 * 64 * CFG.cover_factor)


def test_compute_advice_default_spacing():
    a = f.compute_advice(replace(BASE_FARM, spacing_m=None), BASE_WX, CFG)
    assert a.net_l == pytest.approx(218.88)


def test_need_matches_uae_trial():
    # Al-Muaini et al. 2019: 210 L a day on average for palms at 8 x 8 m and 5 dS/m.
    # Their canopies covered about 0.30 of the ground (see docs/FORMULAS.md).
    et0 = sum(CFG.monthly_et0_mm.values()) / 12
    a = f.compute_advice(replace(BASE_FARM, ec_well=5.0), f.WeatherInputs(et0_mm=et0),
                         replace(CFG, cover_factor=0.30))
    assert a.need_l == pytest.approx(210, rel=0.05)


def test_compute_advice_ro_blend_uses_blended_ec_for_lr():
    farm = replace(BASE_FARM, has_ro=True, ec_well=6.0, ec_ro=0.5)
    a = f.compute_advice(farm, BASE_WX, CFG)
    assert a.ro_share == pytest.approx(0.6)
    assert a.ec_applied == pytest.approx(2.7)
    assert a.lr == pytest.approx(2.7 / (20 - 2.7))
    assert a.ro_litres == pytest.approx(0.6 * a.advised_l)
    assert a.brine_avoided_l == pytest.approx(0.4 * a.advised_l * 0.35 / 0.65)


def test_compute_advice_ro_not_needed_when_well_below_target():
    farm = replace(BASE_FARM, has_ro=True, ec_well=2.0)
    a = f.compute_advice(farm, BASE_WX, CFG)
    assert a.ro_share == 0.0
    assert a.ro_litres == 0.0
    assert "ro_not_needed" in a.notes


def test_compute_advice_weather_fallback_noted():
    wx = f.WeatherInputs(et0_mm=CFG.monthly_et0_mm[7], source=f.SOURCE_MONTHLY)
    a = f.compute_advice(BASE_FARM, wx, CFG)
    assert "weather_monthly_average" in a.notes


def test_compute_advice_zero_et0_still_safe():
    # Need is 0, so we step down from baseline but never below the weekly floor.
    a = f.compute_advice(BASE_FARM, f.WeatherInputs(et0_mm=0.0), CFG)
    assert a.advised_l == pytest.approx(340.0)


def test_compute_advice_rejects_bad_farm():
    with pytest.raises(ValueError):
        f.compute_advice(replace(BASE_FARM, irrigation_type="sprinkler"), BASE_WX, CFG)
    with pytest.raises(ValueError):
        f.compute_advice(replace(BASE_FARM, palms=0), BASE_WX, CFG)


# ---- Salinity trend ---------------------------------------------------------------

from datetime import date as _d


def test_ec_warning_rise_over_5_percent_in_4_weeks():
    assert f.ec_rising_warning([(_d(2026, 11, 20), 6.0), (_d(2026, 12, 14), 6.4)], CFG)


def test_ec_warning_small_rise_no_warning():
    assert not f.ec_rising_warning([(_d(2026, 11, 20), 6.0), (_d(2026, 12, 14), 6.2)], CFG)


def test_ec_warning_ignores_readings_older_than_window():
    rs = [(_d(2026, 10, 1), 5.0), (_d(2026, 12, 1), 6.3), (_d(2026, 12, 14), 6.4)]
    assert not f.ec_rising_warning(rs, CFG)


def test_ec_warning_needs_two_readings():
    assert not f.ec_rising_warning([], CFG)
    assert not f.ec_rising_warning([(_d(2026, 12, 14), 9.0)], CFG)
