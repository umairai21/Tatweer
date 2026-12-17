"""
Weather for the advice logic: fetch from Open-Meteo, cache per farm per day,
and fall back when the fetch fails.

Order used by get_weather_for_advice():
  1. Today's live weather already cached for this farm -> use it (no network).
  2. Fetch from Open-Meteo (yesterday + today) -> cache both, use today.
  3. Fetch failed -> the farm's last successful ET0, else the monthly average
     table in config. Fallbacks are NOT cached, so the next request retries.

Run `python -m app.weather [lat lon]` to try a live fetch.
"""

from __future__ import annotations

import logging
import sys
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Protocol

import httpx

from . import settings
from .advice.config import DEFAULT_CONFIG, AdviceConfig
from .advice.formulas import SOURCE_LIVE, WeatherInputs, resolve_et0

log = logging.getLogger("uvicorn.error")

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_S = 8.0
RETRY_PAUSE_S = 60.0

# UAE has no daylight saving, so a fixed UTC+4 offset is exact (and avoids
# needing tzdata on Windows).
UAE_TZ = timezone(timedelta(hours=4))


def uae_today() -> date:
    return datetime.now(UAE_TZ).date()


@dataclass(frozen=True)
class DayWeather:
    date: date
    et0_mm: float
    tmax_c: Optional[float]
    wind_max_kmh: Optional[float]
    source: str = SOURCE_LIVE


class WeatherError(Exception):
    """Open-Meteo could not be reached or returned unusable data."""


# ---- Fetch ---------------------------------------------------------------------

def fetch_daily(lat: float, lon: float, client: Optional[httpx.Client] = None) -> list[DayWeather]:
    """Yesterday and today for one location. Raises WeatherError on any failure.

    Open-Meteo limits requests per address, and a free host shares its address with
    other apps. WEATHER_BACKUP_URL is the same service reached through another address.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "et0_fao_evapotranspiration,temperature_2m_max,wind_speed_10m_max",
        "timezone": "Asia/Dubai",
        "wind_speed_unit": "kmh",
        "past_days": 1,
        "forecast_days": 1,
    }
    own = client is None
    client = client or httpx.Client(timeout=TIMEOUT_S)
    try:
        for url in filter(None, (OPEN_METEO_URL, settings.WEATHER_BACKUP_URL)):
            try:
                r = client.get(url, params=params)
            except httpx.HTTPError as e:
                log.error("weather service not reachable: %s", type(e).__name__)
                continue
            if r.status_code == 200:
                break
            log.error("weather service error %s: %s", r.status_code, r.text[:200])
        else:
            raise WeatherError("no weather service answered")
        daily = r.json()["daily"]
        days = []
        for i, d in enumerate(daily["time"]):
            et0 = daily["et0_fao_evapotranspiration"][i]
            if et0 is None:
                continue
            days.append(DayWeather(
                date=date.fromisoformat(d),
                et0_mm=float(et0),
                tmax_c=_opt(daily.get("temperature_2m_max"), i),
                wind_max_kmh=_opt(daily.get("wind_speed_10m_max"), i),
            ))
        return days
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise WeatherError(str(e)) from e
    finally:
        if own:
            client.close()


def _opt(values, i) -> Optional[float]:
    if not values or i >= len(values) or values[i] is None:
        return None
    return float(values[i])


_retry_after = 0.0  # time.monotonic() before which Open-Meteo is not called again


def fetch_daily_shared(lat: float, lon: float) -> list[DayWeather]:
    """fetch_daily with a pause after a failure, so an outage does not make every
    visitor wait for the timeout."""
    global _retry_after
    if time.monotonic() < _retry_after:
        raise WeatherError("paused after a recent failure")
    try:
        return fetch_daily(lat, lon)
    except WeatherError:
        _retry_after = time.monotonic() + RETRY_PAUSE_S
        raise


# ---- Cache -----------------------------------------------------------------------

class WeatherStore(Protocol):
    """Per-farm, per-day cache. Step 3 replaces the in-memory version with the
    `weather_daily` table."""

    def get(self, farm_id: str, day: date) -> Optional[DayWeather]: ...
    def put(self, farm_id: str, w: DayWeather) -> None: ...
    def last_good(self, farm_id: str, before: date) -> Optional[DayWeather]: ...


class InMemoryWeatherStore:
    def __init__(self) -> None:
        self._rows: dict[tuple[str, date], DayWeather] = {}

    def get(self, farm_id: str, day: date) -> Optional[DayWeather]:
        return self._rows.get((farm_id, day))

    def put(self, farm_id: str, w: DayWeather) -> None:
        self._rows[(farm_id, w.date)] = w

    def last_good(self, farm_id: str, before: date) -> Optional[DayWeather]:
        live = [w for (fid, d), w in self._rows.items()
                if fid == farm_id and d < before and w.source == SOURCE_LIVE]
        return max(live, key=lambda w: w.date, default=None)


# ---- Main entry point ----------------------------------------------------------------

def get_weather_for_advice(
    farm_id: str,
    lat: float,
    lon: float,
    store: WeatherStore,
    today: Optional[date] = None,
    fetch=fetch_daily,
    cfg: AdviceConfig = DEFAULT_CONFIG,
) -> WeatherInputs:
    today = today or uae_today()
    yesterday = today - timedelta(days=1)

    cached = store.get(farm_id, today)
    if cached is None or cached.source != SOURCE_LIVE:
        try:
            for w in fetch(lat, lon):
                store.put(farm_id, w)
        except WeatherError:
            pass
        cached = store.get(farm_id, today)

    y = store.get(farm_id, yesterday)
    if cached is not None and cached.source == SOURCE_LIVE:
        return WeatherInputs(
            et0_mm=cached.et0_mm,
            source=SOURCE_LIVE,
            tmax_c=cached.tmax_c,
            wind_max_kmh=cached.wind_max_kmh,
            tmax_c_yesterday=y.tmax_c if y else None,
            wind_max_kmh_yesterday=y.wind_max_kmh if y else None,
        )

    last = store.last_good(farm_id, today)
    et0, source = resolve_et0(None, last.et0_mm if last else None, today.month, cfg)
    return WeatherInputs(et0_mm=et0, source=source)


if __name__ == "__main__":
    from .advice.formulas import FarmInputs, compute_advice

    lat, lon = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) == 3 else (23.13, 53.79)
    wx = get_weather_for_advice("demo", lat, lon, InMemoryWeatherStore())
    print(f"Weather ({lat}, {lon}) on {uae_today()}: {wx}")
    farm = FarmInputs(palms=100, irrigation_type="drip", baseline_litres_per_palm=400,
                      spacing_m=8, flow_lpm=8)
    a = compute_advice(farm, wx)
    print(f"Demo farm (100 palms, drip, usual 400 L): advise {a.advised_l:.0f} L/palm, "
          f"{a.minutes:.0f} min, farm total {a.farm_total_l:.0f} L, "
          f"why={a.reasons}, notes={a.notes}")
