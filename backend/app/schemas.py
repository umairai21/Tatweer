"""API request and response shapes."""

from __future__ import annotations

import datetime as dt
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

IrrigationType = Literal["drip", "bubbler", "flood"]

# Anything above this is a typing mistake, not irrigation (litres per palm per day).
MAX_LITRES_PER_PALM = 5_000


class FarmContact(BaseModel):
    """The details a farmer can correct later."""
    model_config = ConfigDict(str_strip_whitespace=True)

    farm_name: str = Field(min_length=1, max_length=100)
    contact_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, pattern=r"^\+?[0-9 ()-]{6,30}$")
    # Box around the UAE: the app's constants are only meant for farms here.
    lat: float = Field(ge=22.5, le=26.5)
    lon: float = Field(ge=51.0, le=56.6)

    @field_validator("lat", "lon")
    @classmethod
    def _coarse(cls, v: float) -> float:
        """About 1 km: enough for the weather grid, and we hold no exact position."""
        return round(v, 2)


class FarmCreate(FarmContact):
    palms: int = Field(ge=1, le=100_000)
    irrigation_type: IrrigationType
    flow_lpm: Optional[float] = Field(default=None, gt=0, le=1000)
    spacing_m: float = Field(default=8.0, ge=1, le=30)
    has_ro: bool = False
    ro_output_lph: Optional[float] = Field(default=None, gt=0, le=1_000_000)
    baseline_value: float = Field(gt=0, le=MAX_LITRES_PER_PALM)
    baseline_unit: Literal["litres", "minutes"] = "litres"
    kc_override: Optional[float] = Field(default=None, gt=0, le=2)
    language: Literal["en", "ar"] = "en"
    consent: bool             # store and use the farm data
    consent_transfer: bool    # keep it on servers outside the UAE

    @model_validator(mode="after")
    def _check(self):
        if not (self.consent and self.consent_transfer):
            raise ValueError("consent is required")
        if self.baseline_unit == "minutes" and not self.flow_lpm:
            raise ValueError("flow_lpm is required when the baseline is given in minutes")
        if self.baseline_unit == "minutes" and self.baseline_value * self.flow_lpm > MAX_LITRES_PER_PALM:
            raise ValueError("baseline is too high")
        return self


class PumpCost(BaseModel):
    aed_per_month: Optional[float] = Field(gt=0, le=1_000_000)  # null removes it


class FarmOut(BaseModel):
    token: str
    farm_name: str
    contact_name: str
    phone: Optional[str]
    lat: float
    lon: float
    palms: int
    irrigation_type: str
    flow_lpm: Optional[float]
    spacing_m: float
    has_ro: bool
    ro_output_lph: Optional[float]
    baseline_litres_per_palm: float
    kc_override: Optional[float]
    language: str
    start_date: dt.date


class TodayOut(BaseModel):
    date: dt.date
    litres_per_palm: float
    minutes_per_palm: Optional[float]
    farm_total_litres: float
    baseline_litres_per_palm: float
    need_litres_per_palm: float
    ro_percent: Optional[float]          # share of RO water in the mix, 0..100
    well_percent: Optional[float]
    ro_litres_per_palm: Optional[float]
    brine_avoided_litres_farm: Optional[float]
    reasons: list[str]                   # translation keys for the "why" line
    notes: list[str]                     # translation keys for warnings/notes
    weather_source: str
    et0_mm: float
    logged_litres_per_palm: Optional[float]
    config_version: str


class LogIn(BaseModel):
    actual_litres_per_palm: Optional[float] = Field(default=None, ge=0, le=MAX_LITRES_PER_PALM)
    actual_minutes_per_palm: Optional[float] = Field(default=None, ge=0, le=1_440)
    date: Optional[dt.date] = None

    @model_validator(mode="after")
    def _one(self):
        if (self.actual_litres_per_palm is None) == (self.actual_minutes_per_palm is None):
            raise ValueError("give exactly one of actual_litres_per_palm or actual_minutes_per_palm")
        return self


class LogOut(BaseModel):
    date: dt.date
    actual_litres_per_palm: float


class ReadingIn(BaseModel):
    ec_well: float = Field(gt=0, le=100)
    ec_ro: Optional[float] = Field(default=None, ge=0, le=100)
    ec_brine: Optional[float] = Field(default=None, ge=0, le=200)
    date: Optional[dt.date] = None


class ReadingOut(BaseModel):
    date: dt.date
    ec_well: float
    ec_ro: Optional[float]
    ec_brine: Optional[float]


class ReadingsOut(BaseModel):
    readings: list[ReadingOut]
    ec_warning: bool


class ResultsOut(BaseModel):
    days_active: int
    days_logged: int
    litres_saved_week: float
    litres_saved_total: float
    pump_cost_aed_month: Optional[float]
    aed_saved_week: Optional[float]      # null until the farmer gives a pumping cost
    aed_saved_total: Optional[float]
    ro_hours_total: Optional[float]
    brine_avoided_total_l: Optional[float]
    latest_ec_well: Optional[float]
    ec_warning: bool


class AdminFarmRow(BaseModel):
    code: str
    farm_name: str
    token: str
    palms: int
    has_ro: bool
    days_active: int
    days_logged: int
    litres_saved_total: float
    latest_ec_well: Optional[float]
    ec_warning: bool


# ---- Frond pickup ----------------------------------------------------------------

LoadSize = Literal["small", "medium", "large"]


class PickupIn(BaseModel):
    preferred_date: dt.date
    load_size: LoadSize
    phone: str = Field(pattern=r"^\+?[0-9][0-9 \-]{5,18}[0-9]$")
    note: Optional[str] = Field(default=None, max_length=300)


class PickupOut(BaseModel):
    # No phone here: anyone with the farm link can read this.
    id: int
    preferred_date: dt.date
    scheduled_date: Optional[dt.date]
    load_size: str
    note: Optional[str]
    status: str


class AdminPickupOut(PickupOut):
    farm_name: str
    contact_name: str
    phone: str
    lat: float
    lon: float


class AdminPickupUpdate(BaseModel):
    status: Literal["scheduled", "collected", "cancelled"]
    scheduled_date: Optional[dt.date] = None

    @model_validator(mode="after")
    def _date(self):
        if self.status == "scheduled" and self.scheduled_date is None:
            raise ValueError("scheduled_date is required when scheduling")
        return self


# ---- Ripeness ----------------------------------------------------------------------

class RipenessStatus(BaseModel):
    photo_enabled: bool


class RipenessOut(BaseModel):
    stage: str
    confidence: str
    mixed: bool
