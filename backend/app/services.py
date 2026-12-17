"""Glue between the database, the weather service and the pure advice formulas."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from .advice.config import DEFAULT_CONFIG, AdviceConfig
from .advice.formulas import (
    SOURCE_LIVE,
    FarmInputs,
    compute_advice,
    daily_saving_litres,
    ec_rising_warning,
)
from .models import DEMO_TOKEN, AdviceDaily, Farm, Log, Reading, WeatherDaily
from .weather import DayWeather, fetch_daily, get_weather_for_advice

DAYS_PER_MONTH = 365 / 12


def save_daily(s: Session, model, farm_id: int, day: date, **values):
    """Create or update the single row a farm has per day.

    Two requests can both find no row and insert one. The database rejects the
    second insert, so we look again and update the row the first one made.
    """
    for retry in (True, False):
        row = s.exec(select(model).where(model.farm_id == farm_id, model.date == day)).first()
        row = row or model(farm_id=farm_id, date=day)
        for k, v in values.items():
            setattr(row, k, v)
        s.add(row)
        try:
            s.commit()
        except IntegrityError:
            s.rollback()
            if not retry:
                raise
        else:
            s.refresh(row)
            return row


# ---- Weather cache backed by the weather_daily table -----------------------------

class DbWeatherStore:
    def __init__(self, session: Session):
        self.s = session

    def _row(self, farm_id: int, day: date) -> Optional[WeatherDaily]:
        return self.s.exec(
            select(WeatherDaily).where(WeatherDaily.farm_id == farm_id, WeatherDaily.date == day)
        ).first()

    @staticmethod
    def _to_day(r: WeatherDaily) -> DayWeather:
        return DayWeather(r.date, r.et0_mm, r.tmax_c, r.wind_max_kmh, r.source)

    def get(self, farm_id, day):
        r = self._row(farm_id, day)
        return self._to_day(r) if r else None

    def put(self, farm_id, w: DayWeather):
        save_daily(self.s, WeatherDaily, farm_id, w.date, et0_mm=w.et0_mm, tmax_c=w.tmax_c,
                   wind_max_kmh=w.wind_max_kmh, source=w.source)

    def last_good(self, farm_id, before):
        r = self.s.exec(
            select(WeatherDaily)
            .where(WeatherDaily.farm_id == farm_id, WeatherDaily.date < before,
                   WeatherDaily.source == SOURCE_LIVE)
            .order_by(col(WeatherDaily.date).desc())
        ).first()
        return self._to_day(r) if r else None


# ---- Helpers ------------------------------------------------------------------------

def latest_reading(s: Session, farm_id: int, on_or_before: date) -> Optional[Reading]:
    return s.exec(
        select(Reading)
        .where(Reading.farm_id == farm_id, Reading.date <= on_or_before)
        .order_by(col(Reading.date).desc())
    ).first()


def latest_ec_ro(s: Session, farm_id: int, on_or_before: date) -> Optional[float]:
    """Last RO salinity the farm gave. The field is optional, so newer readings may lack it."""
    return s.exec(
        select(Reading.ec_ro)
        .where(Reading.farm_id == farm_id, Reading.date <= on_or_before, col(Reading.ec_ro).is_not(None))
        .order_by(col(Reading.date).desc())
    ).first()


def split_keys(v: str) -> list[str]:
    return [k for k in v.split(",") if k]


# ---- Today's advice (computed on request, cached per farm per day) -----------------

def get_today_advice(
    s: Session, farm: Farm, today: date, fetch=fetch_daily, cfg: AdviceConfig = DEFAULT_CONFIG,
    recompute: bool = False,
) -> AdviceDaily:
    cached = s.exec(
        select(AdviceDaily).where(AdviceDaily.farm_id == farm.id, AdviceDaily.date == today)
    ).first()
    # Reuse only advice built on live weather and the current config.
    if not recompute and cached and cached.weather_source == SOURCE_LIVE and cached.config_version == cfg.version:
        return cached

    wx = get_weather_for_advice(farm.id, farm.lat, farm.lon, DbWeatherStore(s), today, fetch, cfg)
    rd = latest_reading(s, farm.id, today)
    a = compute_advice(
        FarmInputs(
            palms=farm.palms,
            irrigation_type=farm.irrigation_type,
            baseline_litres_per_palm=farm.baseline_litres_per_palm,
            has_ro=farm.has_ro,
            spacing_m=farm.spacing_m,
            flow_lpm=farm.flow_lpm,
            kc_override=farm.kc_override,
            ec_well=rd.ec_well if rd else None,
            ec_ro=latest_ec_ro(s, farm.id, today),
            ro_output_lph=farm.ro_output_lph,
            days_since_start=(today - farm.start_date).days,
        ),
        wx,
        cfg,
    )
    return save_daily(
        s, AdviceDaily, farm.id, today,
        et0_mm=a.et0_mm, weather_source=a.weather_source,
        net_l=a.net_l, need_l=a.need_l, gross_l=a.advised_l,
        lr=a.lr, efficiency=a.efficiency, minutes=a.minutes,
        ro_share=a.ro_share, ro_litres=a.ro_litres, brine_avoided_l=a.brine_avoided_l,
        explanation=",".join(a.reasons), notes=",".join(a.notes), config_version=a.config_version,
    )


# ---- Results ----------------------------------------------------------------------------

@dataclass
class Results:
    days_active: int
    days_logged: int
    litres_saved_week: float
    litres_saved_total: float
    litres_used_total: float
    baseline_litres_total: float
    ro_hours_total: Optional[float]
    brine_avoided_total_l: Optional[float]
    aed_saved_week: Optional[float]
    aed_saved_total: Optional[float]
    latest_ec_well: Optional[float]
    ec_warning: bool


def farm_results(s: Session, farm: Farm, today: date, cfg: AdviceConfig = DEFAULT_CONFIG) -> Results:
    logs = s.exec(select(Log).where(Log.farm_id == farm.id, Log.date <= today)).all()
    advice = {a.date: a for a in s.exec(select(AdviceDaily).where(AdviceDaily.farm_id == farm.id))}
    week_start = today - timedelta(days=6)
    base, palms = farm.baseline_litres_per_palm, farm.palms

    saved_week = saved_total = used_total = 0.0
    ro_l = brine_avoided = 0.0
    ratio = (1 - cfg.ro_recovery) / cfg.ro_recovery
    for lg in logs:
        saving = daily_saving_litres(base, lg.actual_litres_per_palm) * palms
        saved_total += saving
        used_total += lg.actual_litres_per_palm * palms
        if lg.date >= week_start:
            saved_week += saving
        a = advice.get(lg.date)
        # RO figures need that day's blend share; skip days without stored advice
        # rather than guess (avoids overstating brine avoided).
        if farm.has_ro and a is not None and a.ro_share is not None:
            share = a.ro_share
            applied = lg.actual_litres_per_palm * palms
            ro_day = share * applied
            if farm.ro_output_lph:
                ro_day = min(ro_day, farm.ro_output_lph * cfg.ro_max_hours_per_day)
            ro_l += ro_day
            brine_avoided += (applied - ro_day) * ratio

    # The usual pumping cost pays for the usual water, so each litre saved has a price.
    aed_per_litre = farm.pump_cost_aed_month and farm.pump_cost_aed_month / (base * palms * DAYS_PER_MONTH)

    readings = s.exec(select(Reading).where(Reading.farm_id == farm.id, Reading.date <= today)).all()
    latest = max(readings, key=lambda r: r.date, default=None)
    return Results(
        days_active=(today - farm.start_date).days + 1,
        days_logged=len(logs),
        litres_saved_week=saved_week,
        litres_saved_total=saved_total,
        litres_used_total=used_total,
        baseline_litres_total=base * palms * len(logs),
        ro_hours_total=(ro_l / farm.ro_output_lph) if farm.has_ro and farm.ro_output_lph else None,
        brine_avoided_total_l=brine_avoided if farm.has_ro else None,
        aed_saved_week=saved_week * aed_per_litre if aed_per_litre else None,
        aed_saved_total=saved_total * aed_per_litre if aed_per_litre else None,
        latest_ec_well=latest.ec_well if latest else None,
        ec_warning=ec_rising_warning([(r.date, r.ec_well) for r in readings], cfg),
    )


# ---- Admin -------------------------------------------------------------------------------

def farm_code(index: int) -> str:
    """0 -> Farm A, 25 -> Farm Z, 26 -> Farm AA, ..."""
    letters = ""
    n = index
    while True:
        letters = chr(ord("A") + n % 26) + letters
        n = n // 26 - 1
        if n < 0:
            return f"Farm {letters}"


def all_farms(s: Session) -> list[Farm]:
    """Real farms only: the demo farm's made-up numbers must not count as results."""
    return list(s.exec(select(Farm).where(Farm.token != DEMO_TOKEN).order_by(col(Farm.id))))


def csv_text(v: str) -> str:
    """Stop spreadsheets from running a name such as '=1+1' as a formula."""
    return "'" + v if v[0] in "=+-@" else v


CSV_FIELDS = [
    "farm", "palms", "irrigation_type", "has_ro", "start_date", "days_active", "days_logged",
    "baseline_litres_per_palm", "litres_used_total", "litres_saved_total", "litres_saved_week",
    "saving_pct", "latest_ec_well", "ec_warning", "brine_avoided_total_l", "ro_hours_total",
]


def export_csv(s: Session, today: date, anonymize: bool = True) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_FIELDS)
    w.writeheader()
    for farm in all_farms(s):
        r = farm_results(s, farm, today)
        w.writerow({
            "farm": farm_code(farm.id - 1) if anonymize else csv_text(farm.farm_name),
            "palms": farm.palms,
            "irrigation_type": farm.irrigation_type,
            "has_ro": farm.has_ro,
            "start_date": farm.start_date.isoformat(),
            "days_active": r.days_active,
            "days_logged": r.days_logged,
            "baseline_litres_per_palm": round(farm.baseline_litres_per_palm, 1),
            "litres_used_total": round(r.litres_used_total),
            "litres_saved_total": round(r.litres_saved_total),
            "litres_saved_week": round(r.litres_saved_week),
            "saving_pct": round(100 * r.litres_saved_total / r.baseline_litres_total, 1)
            if r.baseline_litres_total else "",
            "latest_ec_well": r.latest_ec_well if r.latest_ec_well is not None else "",
            "ec_warning": r.ec_warning,
            "brine_avoided_total_l": round(r.brine_avoided_total_l)
            if r.brine_avoided_total_l is not None else "",
            "ro_hours_total": round(r.ro_hours_total, 1) if r.ro_hours_total is not None else "",
        })
    return buf.getvalue()
