"""Create (or reset) one demo farm in Liwa with 3 weeks of history.

    python -m app.seed               # create or reset the demo farm
    python -m app.seed --if-missing  # create only if absent (used on server start)

The demo farm always has the token `demo-liwa`, so its link is stable:
    /f/demo-liwa
All data is clearly fake and the farm is named "Demo Farm (Liwa)".
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from .db import engine, init_db
from .models import AdviceDaily, Farm, Log, Reading, WeatherDaily
from .services import get_today_advice
from .weather import WeatherError, uae_today

DEMO_TOKEN = "demo-liwa"
HISTORY_DAYS = 21
# Fake "Done" logs: the farmer follows the step-down from a 400 L baseline.
DEMO_LOGS = [345] * 7 + [300] * 7 + [270] * 6
# Fake weekly well readings, slowly rising (shows the trend chart).
DEMO_READINGS = [(0, 6.0, 0.4, 11.5), (7, 6.1, 0.4, 11.8), (14, 6.2, 0.5, 12.0), (21, 6.4, 0.5, 12.4)]


def _no_weather(lat, lon):
    raise WeatherError("seed uses the fallback table for past days")


def seed(if_missing: bool = False) -> str:
    init_db()
    today = uae_today()
    start = today - timedelta(days=HISTORY_DAYS)
    with Session(engine) as s:
        old = s.exec(select(Farm).where(Farm.token == DEMO_TOKEN)).first()
        if old and if_missing:
            return DEMO_TOKEN
        if old:
            for model in (AdviceDaily, Log, Reading, WeatherDaily):
                for row in s.exec(select(model).where(model.farm_id == old.id)):
                    s.delete(row)
            s.commit()  # children first: Postgres enforces the foreign keys
            s.delete(old)
            s.commit()

        farm = Farm(
            token=DEMO_TOKEN,
            farm_name="Demo Farm (Liwa)",
            contact_name="Demo",
            lat=23.13,
            lon=53.79,
            palms=120,
            irrigation_type="drip",
            flow_lpm=8.0,
            spacing_m=8.0,
            has_ro=True,
            ro_output_lph=600.0,
            baseline_litres_per_palm=400.0,
            consent_at=datetime.now(timezone.utc),
            start_date=start,
        )
        s.add(farm)
        s.commit()
        s.refresh(farm)

        for offset, ec_well, ec_ro, ec_brine in DEMO_READINGS:
            s.add(Reading(farm_id=farm.id, date=start + timedelta(days=offset),
                          ec_well=ec_well, ec_ro=ec_ro, ec_brine=ec_brine))
        s.commit()

        for i, litres in enumerate(DEMO_LOGS):
            day = start + timedelta(days=i)
            get_today_advice(s, farm, day, _no_weather)   # stores that day's advice
            s.add(Log(farm_id=farm.id, date=day, actual_litres_per_palm=litres))
        s.commit()
    return DEMO_TOKEN


if __name__ == "__main__":
    token = seed(if_missing="--if-missing" in sys.argv)
    print(f"Demo farm ready. Token: {token}  ->  open /f/{token} in the app")
