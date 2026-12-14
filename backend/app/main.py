"""Liwa Farm Assistant API.

Farms are identified by a private random token in the URL (no passwords).
The team endpoints need the X-Admin-Password header (env ADMIN_PASSWORD).

Run locally:  uvicorn app.main:app --reload   (docs at /docs)
"""

from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, col, select

from . import services, settings
from .advice.formulas import baseline_litres_from_minutes
from .db import get_session, init_db
from .models import Farm, Log, Reading
from .schemas import (
    AdminFarmRow, FarmCreate, FarmOut, LogIn, LogOut, ReadingIn, ReadingOut,
    ReadingsOut, ResultsOut, TodayOut,
)
from .weather import fetch_daily, uae_today


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Liwa Farm Assistant API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---- Dependencies (overridden in tests) ------------------------------------------

def get_today() -> date:
    return uae_today()


def get_fetcher():
    return fetch_daily


def get_farm(token: str, s: Session = Depends(get_session)) -> Farm:
    farm = s.exec(select(Farm).where(Farm.token == token)).first()
    if not farm:
        raise HTTPException(404, "farm not found")
    return farm


def require_admin(x_admin_password: Optional[str] = Header(default=None)) -> None:
    if not settings.ADMIN_PASSWORD:
        raise HTTPException(503, "team page disabled: ADMIN_PASSWORD not set")
    if not x_admin_password or not secrets.compare_digest(x_admin_password, settings.ADMIN_PASSWORD):
        raise HTTPException(401, "wrong admin password")


def check_day(farm: Farm, day: Optional[date], today: date) -> date:
    day = day or today
    if day > today or day < farm.start_date:
        raise HTTPException(422, "date must be between the farm's start date and today")
    return day


def _r(x: Optional[float], nd: int = 1) -> Optional[float]:
    return None if x is None else round(x, nd)


# ---- Health ----------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"ok": True}


# ---- Farms -------------------------------------------------------------------------------

@app.post("/api/farms", response_model=FarmOut, status_code=201)
def create_farm(body: FarmCreate, s: Session = Depends(get_session), today: date = Depends(get_today)):
    baseline = (
        baseline_litres_from_minutes(body.baseline_value, body.flow_lpm)
        if body.baseline_unit == "minutes" else body.baseline_value
    )
    farm = Farm(
        token=secrets.token_urlsafe(16),
        **body.model_dump(exclude={"baseline_value", "baseline_unit", "consent"}),
        baseline_litres_per_palm=baseline,
        consent_at=datetime.now(timezone.utc),
        start_date=today,
    )
    s.add(farm)
    s.commit()
    s.refresh(farm)
    return FarmOut.model_validate(farm, from_attributes=True)


@app.get("/api/farms/{token}", response_model=FarmOut)
def read_farm(farm: Farm = Depends(get_farm)):
    return FarmOut.model_validate(farm, from_attributes=True)


@app.get("/api/farms/{token}/today", response_model=TodayOut)
def today_advice(
    farm: Farm = Depends(get_farm),
    s: Session = Depends(get_session),
    today: date = Depends(get_today),
    fetch=Depends(get_fetcher),
):
    a = services.get_today_advice(s, farm, today, fetch)
    log = s.exec(select(Log).where(Log.farm_id == farm.id, Log.date == today)).first()
    ro_pct = None if a.ro_share is None else 100 * a.ro_share
    return TodayOut(
        date=today,
        litres_per_palm=round(a.gross_l, 1),
        minutes_per_palm=_r(a.minutes),
        farm_total_litres=round(a.gross_l * farm.palms),
        baseline_litres_per_palm=round(farm.baseline_litres_per_palm, 1),
        need_litres_per_palm=round(a.need_l, 1),
        ro_percent=_r(ro_pct, 0),
        well_percent=None if ro_pct is None else round(100 - ro_pct, 0),
        ro_litres_per_palm=_r(a.ro_litres),
        brine_avoided_litres_farm=None if a.brine_avoided_l is None
        else round(a.brine_avoided_l * farm.palms),
        reasons=services.split_keys(a.explanation),
        notes=services.split_keys(a.notes),
        weather_source=a.weather_source,
        et0_mm=round(a.et0_mm, 2),
        logged_litres_per_palm=log.actual_litres_per_palm if log else None,
        config_version=a.config_version,
    )


@app.post("/api/farms/{token}/logs", response_model=LogOut)
def log_done(
    body: LogIn,
    farm: Farm = Depends(get_farm),
    s: Session = Depends(get_session),
    today: date = Depends(get_today),
):
    day = check_day(farm, body.date, today)
    if body.actual_minutes_per_palm is not None:
        if not farm.flow_lpm:
            raise HTTPException(422, "this farm has no flow rate; log litres instead")
        litres = baseline_litres_from_minutes(body.actual_minutes_per_palm, farm.flow_lpm)
    else:
        litres = body.actual_litres_per_palm
    row = s.exec(select(Log).where(Log.farm_id == farm.id, Log.date == day)).first()
    row = row or Log(farm_id=farm.id, date=day, actual_litres_per_palm=0)
    row.actual_litres_per_palm = litres
    s.add(row)
    s.commit()
    return LogOut(date=day, actual_litres_per_palm=round(litres, 1))


@app.post("/api/farms/{token}/readings", response_model=ReadingOut)
def add_reading(
    body: ReadingIn,
    farm: Farm = Depends(get_farm),
    s: Session = Depends(get_session),
    today: date = Depends(get_today),
):
    day = check_day(farm, body.date, today)
    row = s.exec(select(Reading).where(Reading.farm_id == farm.id, Reading.date == day)).first()
    row = row or Reading(farm_id=farm.id, date=day, ec_well=0)
    row.ec_well, row.ec_ro, row.ec_brine = body.ec_well, body.ec_ro, body.ec_brine
    s.add(row)
    s.commit()
    # New salinity changes leaching and RO blend: recompute advice from that day on.
    services.invalidate_advice(s, farm.id, day)
    return ReadingOut(date=day, ec_well=body.ec_well, ec_ro=body.ec_ro, ec_brine=body.ec_brine)


@app.get("/api/farms/{token}/readings", response_model=ReadingsOut)
def list_readings(farm: Farm = Depends(get_farm), s: Session = Depends(get_session)):
    rows = s.exec(select(Reading).where(Reading.farm_id == farm.id).order_by(col(Reading.date))).all()
    return ReadingsOut(
        readings=[ReadingOut(date=r.date, ec_well=r.ec_well, ec_ro=r.ec_ro, ec_brine=r.ec_brine)
                  for r in rows],
        ec_warning=services.ec_rising_warning([(r.date, r.ec_well) for r in rows]),
    )


@app.get("/api/farms/{token}/results", response_model=ResultsOut)
def results(farm: Farm = Depends(get_farm), s: Session = Depends(get_session),
            today: date = Depends(get_today)):
    r = services.farm_results(s, farm, today)
    return ResultsOut(
        days_active=r.days_active,
        days_logged=r.days_logged,
        litres_saved_week=round(r.litres_saved_week),
        litres_saved_total=round(r.litres_saved_total),
        ro_hours_total=_r(r.ro_hours_total),
        brine_avoided_total_l=None if r.brine_avoided_total_l is None
        else round(r.brine_avoided_total_l),
        latest_ec_well=r.latest_ec_well,
        ec_warning=r.ec_warning,
    )


# ---- Team / admin ---------------------------------------------------------------------------

@app.get("/api/admin/farms", response_model=list[AdminFarmRow], dependencies=[Depends(require_admin)])
def admin_farms(s: Session = Depends(get_session), today: date = Depends(get_today)):
    out = []
    for i, farm in enumerate(services.all_farms(s)):
        r = services.farm_results(s, farm, today)
        out.append(AdminFarmRow(
            code=services.farm_code(i), farm_name=farm.farm_name, token=farm.token,
            palms=farm.palms, has_ro=farm.has_ro, days_active=r.days_active,
            days_logged=r.days_logged, litres_saved_total=round(r.litres_saved_total),
            latest_ec_well=r.latest_ec_well, ec_warning=r.ec_warning,
        ))
    return out


@app.get("/api/admin/export.csv", dependencies=[Depends(require_admin)])
def admin_export(anonymize: bool = True, s: Session = Depends(get_session),
                 today: date = Depends(get_today)):
    return Response(
        services.export_csv(s, today, anonymize),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="liwa-farms-{today}.csv"'},
    )
