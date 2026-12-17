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

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, col, select

from . import privacy, services, settings
from .advice.formulas import baseline_litres_from_minutes
from .db import engine, get_session, init_db
from .models import DEMO_TOKEN, Consent, Farm, Log, Reading
from .schemas import (
    MAX_LITRES_PER_PALM, AdminFarmRow, FarmContact, FarmCreate, FarmOut, LogIn, LogOut,
    PumpCost, ReadingIn, ReadingOut, ReadingsOut, ResultsOut, TodayOut,
)
from .security import ProtectionMiddleware, client_ip, limiter, log
from .weather import fetch_daily_shared, uae_today

SIGNUPS_PER_HOUR = 20
ADMIN_FAILURES, ADMIN_WINDOW_S = 5, 15 * 60


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with Session(engine) as s:
        log.info("retention: deleted %d inactive farms", privacy.purge_inactive(s, uae_today()))
    yield


app = FastAPI(title="Liwa Farm Assistant API", lifespan=lifespan, redoc_url=None)
# The last middleware added runs first. CORS wraps the rest, so the web app can
# also read error and limit responses.
app.add_middleware(ProtectionMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Admin-Password"],
)


# ---- Dependencies (overridden in tests) ------------------------------------------

def get_today() -> date:
    return uae_today()


def get_fetcher():
    return fetch_daily_shared


def get_farm(token: str, s: Session = Depends(get_session)) -> Farm:
    farm = s.exec(select(Farm).where(Farm.token == token)).first()
    if not farm:
        raise HTTPException(404, "farm not found")
    return farm


def get_own_farm(farm: Farm = Depends(get_farm)) -> Farm:
    if farm.token == DEMO_TOKEN:
        raise HTTPException(403, "the demo farm cannot be changed or deleted")
    return farm


def limit(key: tuple, times: int, window_s: int, count: bool = True) -> None:
    if wait := limiter.hit(key, times, window_s, count):
        raise HTTPException(429, "too many requests", headers={"Retry-After": str(wait)})


def require_admin(request: Request, x_admin_password: Optional[str] = Header(default=None)) -> None:
    if not settings.ADMIN_PASSWORD:
        raise HTTPException(503, "team page disabled: ADMIN_PASSWORD not set")
    failures = ("admin", client_ip(request.scope)), ADMIN_FAILURES, ADMIN_WINDOW_S
    limit(*failures, count=False)
    if not secrets.compare_digest((x_admin_password or "").encode(), settings.ADMIN_PASSWORD.encode()):
        limit(*failures)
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
def create_farm(request: Request, body: FarmCreate, s: Session = Depends(get_session),
                today: date = Depends(get_today)):
    limit(("signup", client_ip(request.scope)), SIGNUPS_PER_HOUR, 3600)
    baseline = (
        baseline_litres_from_minutes(body.baseline_value, body.flow_lpm)
        if body.baseline_unit == "minutes" else body.baseline_value
    )
    farm = Farm(
        token=secrets.token_urlsafe(16),
        **body.model_dump(exclude={"baseline_value", "baseline_unit", "consent", "consent_transfer"}),
        baseline_litres_per_palm=baseline,
        consent_at=datetime.now(timezone.utc),
        start_date=today,
    )
    s.add(farm)
    s.flush()
    s.add(Consent(farm_id=farm.id, version=privacy.CONSENT_VERSION,
                  storage=body.consent, transfer_abroad=body.consent_transfer))
    s.commit()
    s.refresh(farm)
    return FarmOut.model_validate(farm, from_attributes=True)


@app.get("/api/farms/{token}", response_model=FarmOut)
def read_farm(farm: Farm = Depends(get_farm)):
    return FarmOut.model_validate(farm, from_attributes=True)


@app.patch("/api/farms/{token}", response_model=FarmOut)
def correct_farm(body: FarmContact, farm: Farm = Depends(get_own_farm), s: Session = Depends(get_session)):
    farm.sqlmodel_update(body.model_dump())
    s.add(farm)
    s.commit()
    s.refresh(farm)
    return FarmOut.model_validate(farm, from_attributes=True)


@app.put("/api/farms/{token}/pump-cost", response_model=PumpCost)
def set_pump_cost(body: PumpCost, farm: Farm = Depends(get_own_farm), s: Session = Depends(get_session)):
    farm.pump_cost_aed_month = body.aed_per_month
    s.add(farm)
    s.commit()
    return body


@app.delete("/api/farms/{token}", status_code=204)
def delete_farm(farm: Farm = Depends(get_own_farm), s: Session = Depends(get_session)):
    """Withdraw consent: removes the farm and everything stored about it."""
    privacy.delete_farm(s, farm)


@app.get("/api/farms/{token}/export")
def export_farm(farm: Farm = Depends(get_farm), s: Session = Depends(get_session)):
    return privacy.export_farm(s, farm)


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
    if litres > MAX_LITRES_PER_PALM:
        raise HTTPException(422, "amount is too high")
    services.save_daily(s, Log, farm.id, day, actual_litres_per_palm=litres)
    return LogOut(date=day, actual_litres_per_palm=round(litres, 1))


@app.post("/api/farms/{token}/readings", response_model=ReadingOut)
def add_reading(
    body: ReadingIn,
    farm: Farm = Depends(get_farm),
    s: Session = Depends(get_session),
    today: date = Depends(get_today),
    fetch=Depends(get_fetcher),
):
    day = check_day(farm, body.date, today)
    services.save_daily(s, Reading, farm.id, day, ec_well=body.ec_well, ec_ro=body.ec_ro,
                        ec_brine=body.ec_brine)
    # New salinity changes leaching and the RO mix. Past days keep the advice that
    # the farmer already followed.
    services.get_today_advice(s, farm, today, fetch, recompute=True)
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
        pump_cost_aed_month=farm.pump_cost_aed_month,
        aed_saved_week=_r(r.aed_saved_week),
        aed_saved_total=_r(r.aed_saved_total),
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
    for farm in services.all_farms(s):
        r = services.farm_results(s, farm, today)
        out.append(AdminFarmRow(
            code=services.farm_code(farm.id - 1), farm_name=farm.farm_name, token=farm.token,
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
