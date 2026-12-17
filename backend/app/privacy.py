"""Data protection: copy, deletion and retention of farm data. See docs/PRIVACY.md."""

from __future__ import annotations

from datetime import date, timedelta

from sqlmodel import Session, select

from . import settings
from .models import (
    DEMO_TOKEN, AdviceDaily, Consent, Farm, Log, Pickup, Reading, RipenessCheck, WeatherDaily,
)

# Change this whenever the privacy notice or the consent wording changes.
CONSENT_VERSION = "2026-12-18"

# Every table that holds rows for one farm. Add new farm tables here.
FARM_TABLES = {
    "consents": Consent,
    "weather": WeatherDaily,
    "advice": AdviceDaily,
    "water_logs": Log,
    "salt_readings": Reading,
    "frond_pickups": Pickup,
    "ripeness_checks": RipenessCheck,
}


def export_farm(s: Session, farm: Farm) -> dict:
    """Everything stored about one farm, without internal ids or the private token."""
    out: dict = {"farm": farm.model_dump(mode="json", exclude={"id", "token"})}
    for name, model in FARM_TABLES.items():
        rows = s.exec(select(model).where(model.farm_id == farm.id)).all()
        out[name] = [r.model_dump(mode="json", exclude={"id", "farm_id"}) for r in rows]
    return out


def delete_farm(s: Session, farm: Farm) -> None:
    for model in FARM_TABLES.values():
        for row in s.exec(select(model).where(model.farm_id == farm.id)):
            s.delete(row)
    s.flush()  # children first: Postgres enforces the foreign keys
    s.delete(farm)
    s.commit()


def purge_inactive(s: Session, today: date) -> int:
    """Delete farms with nothing recorded for RETENTION_DAYS."""
    cutoff = today - timedelta(days=settings.RETENTION_DAYS)
    active = [
        Farm.id.in_(select(day.class_.farm_id).where(day >= cutoff))
        for day in (Log.date, Reading.date, RipenessCheck.date, Pickup.preferred_date)
    ]
    old = s.exec(
        select(Farm).where(Farm.start_date < cutoff, Farm.token != DEMO_TOKEN, *(~a for a in active))
    ).all()
    for farm in old:
        delete_farm(s, farm)
    return len(old)
