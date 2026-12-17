"""Weather fetch, cache and fallback tests. No real network: httpx MockTransport."""

from datetime import date

import httpx
import pytest

from app import weather as w
from app.advice.config import AdviceConfig
from app.advice.formulas import SOURCE_LAST_GOOD, SOURCE_LIVE, SOURCE_MONTHLY

TODAY = date(2026, 12, 14)
YDAY = date(2026, 12, 13)

GOOD_JSON = {
    "daily": {
        "time": ["2026-12-13", "2026-12-14"],
        "et0_fao_evapotranspiration": [3.5, 4.1],
        "temperature_2m_max": [26.0, 28.4],
        "wind_speed_10m_max": [12.0, 19.5],
    }
}


def client_returning(status=200, body=None, exc=None, calls=None):
    def handler(request: httpx.Request):
        if calls is not None:
            calls.append(request)
        if exc:
            raise exc
        return httpx.Response(status, json=body if body is not None else GOOD_JSON)
    return httpx.Client(transport=httpx.MockTransport(handler))


def fetcher(client):
    return lambda lat, lon: w.fetch_daily(lat, lon, client)


def failing_fetch(lat, lon):
    raise w.WeatherError("down")


def test_backup_address_is_used_when_the_first_refuses(monkeypatch):
    monkeypatch.setattr(w.settings, "WEATHER_BACKUP_URL", "https://backup.test/weather")
    hosts = []

    def handler(request):
        hosts.append(request.url.host)
        return httpx.Response(429) if len(hosts) == 1 else httpx.Response(200, json=GOOD_JSON)

    days = w.fetch_daily(23.13, 53.79, httpx.Client(transport=httpx.MockTransport(handler)))
    assert days and hosts == ["api.open-meteo.com", "backup.test"]


# ---- fetch_daily ----------------------------------------------------------------

def test_fetch_parses_days_and_sends_right_params():
    calls = []
    days = w.fetch_daily(23.13, 53.79, client_returning(calls=calls))
    assert [d.date for d in days] == [YDAY, TODAY]
    assert days[1].et0_mm == 4.1 and days[1].tmax_c == 28.4 and days[1].wind_max_kmh == 19.5
    q = calls[0].url.params
    assert q["timezone"] == "Asia/Dubai"
    assert "et0_fao_evapotranspiration" in q["daily"]


def test_fetch_skips_days_with_null_et0():
    body = {"daily": {**GOOD_JSON["daily"], "et0_fao_evapotranspiration": [3.5, None]}}
    days = w.fetch_daily(0, 0, client_returning(body=body))
    assert [d.date for d in days] == [YDAY]


def test_fetch_missing_optional_fields_ok():
    body = {"daily": {"time": ["2026-12-14"], "et0_fao_evapotranspiration": [4.0]}}
    (d,) = w.fetch_daily(0, 0, client_returning(body=body))
    assert d.tmax_c is None and d.wind_max_kmh is None


@pytest.mark.parametrize("kwargs", [
    {"status": 500},
    {"body": {"error": True, "reason": "bad"}},
    {"exc": httpx.ConnectTimeout("timeout")},
])
def test_fetch_failures_raise_weather_error(kwargs):
    with pytest.raises(w.WeatherError):
        w.fetch_daily(0, 0, client_returning(**kwargs))


# ---- get_weather_for_advice -------------------------------------------------------

def test_live_weather_with_yesterday_for_explanation():
    store = w.InMemoryWeatherStore()
    wx = w.get_weather_for_advice("f1", 23.1, 53.8, store, TODAY, fetcher(client_returning()))
    assert wx.source == SOURCE_LIVE
    assert wx.et0_mm == 4.1
    assert wx.tmax_c_yesterday == 26.0 and wx.wind_max_kmh_yesterday == 12.0


def test_cached_per_farm_per_day_no_second_fetch():
    store, calls = w.InMemoryWeatherStore(), []
    f = fetcher(client_returning(calls=calls))
    w.get_weather_for_advice("f1", 23.1, 53.8, store, TODAY, f)
    w.get_weather_for_advice("f1", 23.1, 53.8, store, TODAY, f)
    assert len(calls) == 1
    w.get_weather_for_advice("f2", 23.1, 53.8, store, TODAY, f)   # other farm fetches
    assert len(calls) == 2


def test_failure_falls_back_to_last_good():
    store = w.InMemoryWeatherStore()
    store.put("f1", w.DayWeather(date(2026, 12, 10), 3.9, 25.0, 10.0))
    wx = w.get_weather_for_advice("f1", 0, 0, store, TODAY, failing_fetch)
    assert (wx.et0_mm, wx.source) == (3.9, SOURCE_LAST_GOOD)


def test_failure_with_no_history_uses_monthly_table():
    cfg = AdviceConfig()
    wx = w.get_weather_for_advice("f1", 0, 0, w.InMemoryWeatherStore(), TODAY, failing_fetch, cfg)
    assert (wx.et0_mm, wx.source) == (cfg.monthly_et0_mm[12], SOURCE_MONTHLY)


def test_last_good_ignores_other_farms_and_future_days():
    store = w.InMemoryWeatherStore()
    store.put("other", w.DayWeather(date(2026, 12, 12), 9.9, None, None))
    store.put("f1", w.DayWeather(date(2026, 12, 20), 8.8, None, None))
    assert store.last_good("f1", TODAY) is None


def test_fallback_not_cached_so_next_request_retries():
    store, calls = w.InMemoryWeatherStore(), []
    w.get_weather_for_advice("f1", 0, 0, store, TODAY, failing_fetch)
    wx = w.get_weather_for_advice("f1", 0, 0, store, TODAY, fetcher(client_returning(calls=calls)))
    assert len(calls) == 1 and wx.source == SOURCE_LIVE


def test_uae_today_is_a_date():
    assert isinstance(w.uae_today(), date)
