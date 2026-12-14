"""API request and response shapes."""

from __future__ import annotations

import datetime as dt
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

IrrigationType = Literal["drip", "bubbler", "flood"]


class FarmCreate(BaseModel):
    farm_name: str = Field(min_length=1, max_length=100)
    contact_name: str = Field(min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=30)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    palms: int = Field(ge=1, le=100_000)
    irrigation_type: IrrigationType
    flow_lpm: Optional[float] = Field(default=None, gt=0, le=1000)
    spacing_m: float = Field(default=8.0, gt=0, le=30)
    has_ro: bool = False
    ro_output_lph: Optional[float] = Field(default=None, gt=0)
    baseline_value: float = Field(gt=0)
    baseline_unit: Literal["litres", "minutes"] = "litres"
    kc_override: Optional[float] = Field(default=None, gt=0, le=2)
    language: Literal["en", "ar"] = "en"
    consent: bool

    @model_validator(mode="after")
    def _check(self):
        if not self.consent:
            raise ValueError("consent is required")
        if self.baseline_unit == "minutes" and not self.flow_lpm:
            raise ValueError("flow_lpm is required when the baseline is given in minutes")
        return self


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
    actual_litres_per_palm: Optional[float] = Field(default=None, ge=0, le=10_000)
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
