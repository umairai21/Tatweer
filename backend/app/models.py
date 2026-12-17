"""Database tables (SQLModel). Works on SQLite locally and Postgres in production."""

from __future__ import annotations

import datetime as dt
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


DEMO_TOKEN = "demo-liwa"  # fixed link; fake data, never counted in results


class Farm(SQLModel, table=True):
    __tablename__ = "farms"
    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(index=True, unique=True)
    farm_name: str
    contact_name: str
    phone: Optional[str] = None
    lat: float
    lon: float
    palms: int
    irrigation_type: str                      # drip | bubbler | flood
    flow_lpm: Optional[float] = None          # litres per minute per palm
    spacing_m: float = 8.0
    has_ro: bool = False
    ro_output_lph: Optional[float] = None     # RO product litres per hour, for RO hours
    baseline_litres_per_palm: float
    pump_cost_aed_month: Optional[float] = None  # the farmer's own usual cost, for savings in dirhams
    kc_override: Optional[float] = None
    language: str = "en"
    consent_at: datetime
    created_at: datetime = Field(default_factory=utcnow)
    start_date: dt.date                          # UAE date the farm joined (for step-down weeks)


class Consent(SQLModel, table=True):
    """Proof of what the farmer agreed to, and when."""
    __tablename__ = "consents"
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    version: str
    storage: bool
    transfer_abroad: bool
    given_at: datetime = Field(default_factory=utcnow)


class WeatherDaily(SQLModel, table=True):
    __tablename__ = "weather_daily"
    __table_args__ = (UniqueConstraint("farm_id", "date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    date: dt.date
    et0_mm: float
    tmax_c: Optional[float] = None
    wind_max_kmh: Optional[float] = None
    source: str


class AdviceDaily(SQLModel, table=True):
    __tablename__ = "advice_daily"
    __table_args__ = (UniqueConstraint("farm_id", "date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    date: dt.date
    et0_mm: float
    weather_source: str
    net_l: float
    need_l: float
    gross_l: float                 # advised litres per palm (after safety rules)
    lr: float
    efficiency: float
    minutes: Optional[float] = None
    ro_share: Optional[float] = None
    ro_litres: Optional[float] = None
    brine_avoided_l: Optional[float] = None
    explanation: str = ""          # comma-separated translation keys, e.g. "hotter,windier"
    notes: str = ""                # comma-separated note keys
    config_version: str
    created_at: datetime = Field(default_factory=utcnow)


class Log(SQLModel, table=True):
    __tablename__ = "logs"
    __table_args__ = (UniqueConstraint("farm_id", "date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    date: dt.date
    actual_litres_per_palm: float
    created_at: datetime = Field(default_factory=utcnow)


class Reading(SQLModel, table=True):
    __tablename__ = "readings"
    __table_args__ = (UniqueConstraint("farm_id", "date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    date: dt.date
    ec_well: float
    ec_ro: Optional[float] = None
    ec_brine: Optional[float] = None


class Pickup(SQLModel, table=True):
    """A farmer's request to have cut palm fronds collected."""
    __tablename__ = "pickups"
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    preferred_date: dt.date
    scheduled_date: Optional[dt.date] = None   # set by the team
    load_size: str                             # small | medium | large
    phone: str
    note: Optional[str] = None
    status: str = "requested"                  # requested | scheduled | collected | cancelled
    created_at: datetime = Field(default_factory=utcnow)


class RipenessCheck(SQLModel, table=True):
    """Result of one photo check. The photo itself is never stored."""
    __tablename__ = "ripeness_checks"
    id: Optional[int] = Field(default=None, primary_key=True)
    farm_id: int = Field(foreign_key="farms.id", index=True)
    date: dt.date = Field(index=True)
    stage: str
    confidence: str = ""
    created_at: datetime = Field(default_factory=utcnow)
