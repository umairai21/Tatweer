"""Liwa Farm Assistant API.

Farms are identified by a private random token in the URL (no passwords).
The team endpoints need the X-Admin-Password header (env ADMIN_PASSWORD).

Run locally:  uvicorn app.main:app --reload   (docs at /docs)
"""

from __future__ import annotations

import secrets
import threading
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, Path, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, col, func, select

from . import privacy, ripeness, services, settings
from .advice.formulas import baseline_litres_from_minutes
from .db import engine, get_session, init_db
from .models import DEMO_TOKEN, Consent, Farm, Log, Pickup, Reading, RipenessCheck
from .schemas import (
    MAX_LITRES_PER_PALM, AdminFarmRow, AdminPickupOut, AdminPickupUpdate, FarmContact, FarmCreate,
    FarmOut, LogIn, LogOut, PickupIn, PickupOut, PumpCost, ReadingIn, ReadingOut, ReadingsOut,
    ResultsOut, RipenessOut, RipenessStatus, TodayOut,
)
from .security import ProtectionMiddleware, client_ip, limiter, log
from .weather import fetch_daily_shared, uae_today

SIGNUPS_PER_HOUR = 20
ADMIN_FAILURES, ADMIN_WINDOW_S = 5, 15 * 60
PHOTOS_PER_MINUTE = 30
# Held while checking a limit and saving the row it counts, so requests sent at the
# same moment can't all pass the check. Enough for the single process we run.
count_lock = threading.Lock()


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


def get_classifier():
    return ripeness.classify_photo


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


# ---- Palm frond pickup ------------------------------------------------------------------

OPEN_PICKUP = ("requested", "scheduled")
PICKUP_MAX_DAYS_AHEAD = 60
PickupId = Annotated[int, Path(ge=1, le=2**31 - 1)]


def check_pickup_day(day: date, today: date) -> None:
    if not today <= day <= today + timedelta(days=PICKUP_MAX_DAYS_AHEAD):
        raise HTTPException(422, f"date must be within the next {PICKUP_MAX_DAYS_AHEAD} days")


def _pickup_out(p: Pickup) -> PickupOut:
    return PickupOut.model_validate(p, from_attributes=True)


@app.get("/api/farms/{token}/pickups", response_model=list[PickupOut])
def list_pickups(farm: Farm = Depends(get_farm), s: Session = Depends(get_session)):
    rows = s.exec(select(Pickup).where(Pickup.farm_id == farm.id).order_by(col(Pickup.id).desc())).all()
    return [_pickup_out(p) for p in rows]


@app.post("/api/farms/{token}/pickups", response_model=PickupOut, status_code=201)
def book_pickup(body: PickupIn, farm: Farm = Depends(get_own_farm), s: Session = Depends(get_session),
                today: date = Depends(get_today)):
    check_pickup_day(body.preferred_date, today)
    with count_lock:
        if s.exec(select(Pickup).where(Pickup.farm_id == farm.id, col(Pickup.status).in_(OPEN_PICKUP))).first():
            raise HTTPException(409, "this farm already has an open pickup")
        row = Pickup(farm_id=farm.id, **body.model_dump())
        s.add(row)
        s.commit()
    s.refresh(row)
    return _pickup_out(row)


@app.post("/api/farms/{token}/pickups/{pickup_id}/cancel", response_model=PickupOut)
def cancel_pickup(pickup_id: PickupId, farm: Farm = Depends(get_own_farm), s: Session = Depends(get_session)):
    row = s.get(Pickup, pickup_id)
    if not row or row.farm_id != farm.id:
        raise HTTPException(404, "pickup not found")
    if row.status not in OPEN_PICKUP:
        raise HTTPException(409, "this pickup is already closed")
    row.status = "cancelled"
    s.add(row)
    s.commit()
    s.refresh(row)
    return _pickup_out(row)


# ---- Date ripeness -------------------------------------------------------------------------

@app.get("/api/ripeness/status", response_model=RipenessStatus)
def ripeness_status():
    return RipenessStatus(photo_enabled=ripeness.enabled())


@app.post("/api/farms/{token}/ripeness", response_model=RipenessOut)
def check_ripeness(request: Request, photo: UploadFile = File(), farm: Farm = Depends(get_farm),
                   s: Session = Depends(get_session), today: date = Depends(get_today),
                   classify=Depends(get_classifier)):
    if not ripeness.enabled():
        raise HTTPException(503, "photo check is not set up")
    limit(("photo", client_ip(request.scope)), PHOTOS_PER_MINUTE, 60)
    data = photo.file.read(ripeness.MAX_PHOTO_BYTES + 1)
    if len(data) > ripeness.MAX_PHOTO_BYTES:
        raise HTTPException(413, "photo is too large")
    media_type = ripeness.image_type(data)
    if media_type is None:
        raise HTTPException(415, "photo must be JPEG, PNG or WebP")

    count = select(func.count()).select_from(RipenessCheck).where(RipenessCheck.date == today)
    with count_lock:
        if (s.exec(count.where(RipenessCheck.farm_id == farm.id)).one() >= settings.RIPENESS_DAILY_PER_FARM
                or s.exec(count).one() >= settings.RIPENESS_DAILY_TOTAL):
            raise HTTPException(429, "daily photo limit reached")
        # Saved before the call, so failed attempts also use up the limit.
        row = RipenessCheck(farm_id=farm.id, date=today, stage="failed")
        s.add(row)
        s.commit()
    try:
        result = classify(data, media_type)
    except ripeness.RipenessError:
        raise HTTPException(502, "photo check failed, try again")
    row.stage, row.confidence = result.stage, result.confidence
    s.add(row)
    s.commit()
    return RipenessOut(stage=result.stage, confidence=result.confidence, mixed=result.mixed)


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


def _admin_pickup(p: Pickup, farm: Farm) -> AdminPickupOut:
    return AdminPickupOut(**_pickup_out(p).model_dump(), farm_name=farm.farm_name,
                          contact_name=farm.contact_name, phone=p.phone, lat=farm.lat, lon=farm.lon)


@app.get("/api/admin/pickups", response_model=list[AdminPickupOut], dependencies=[Depends(require_admin)])
def admin_pickups(s: Session = Depends(get_session)):
    rows = s.exec(select(Pickup, Farm).join(Farm, col(Farm.id) == col(Pickup.farm_id))
                  .order_by(col(Pickup.id).desc())).all()
    return [_admin_pickup(p, farm) for p, farm in rows]


@app.patch("/api/admin/pickups/{pickup_id}", response_model=AdminPickupOut,
           dependencies=[Depends(require_admin)])
def admin_update_pickup(pickup_id: PickupId, body: AdminPickupUpdate, s: Session = Depends(get_session),
                        today: date = Depends(get_today)):
    row = s.get(Pickup, pickup_id)
    if not row:
        raise HTTPException(404, "pickup not found")
    if row.status not in OPEN_PICKUP:
        raise HTTPException(409, "this pickup is already closed")
    if body.status == "scheduled":
        check_pickup_day(body.scheduled_date, today)
        row.scheduled_date = body.scheduled_date
    row.status = body.status
    s.add(row)
    s.commit()
    s.refresh(row)
    return _admin_pickup(row, s.get(Farm, row.farm_id))
