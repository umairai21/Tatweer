"""API tests: temp SQLite, fake weather, controllable 'today'."""

import csv
import io
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel

from app import main
from app.db import engine
from app.security import limiter
from app.weather import DayWeather, WeatherError

DAY0 = date(2026, 12, 14)
ADMIN = {"X-Admin-Password": "test-password"}

FARM = {
    "farm_name": "Al Nakheel Farm",
    "contact_name": "Saeed",
    "lat": 23.13,
    "lon": 53.79,
    "palms": 100,
    "irrigation_type": "drip",
    "flow_lpm": 8,
    "spacing_m": 8,
    "has_ro": False,
    "baseline_value": 400,
    "baseline_unit": "litres",
    "consent": True,
    "consent_transfer": True,
}


class Env:
    def __init__(self):
        self.today = DAY0
        self.et0 = 8.0
        self.fail = False
        self.fetches = 0

    def fetch(self, lat, lon):
        self.fetches += 1
        if self.fail:
            raise WeatherError("down")
        return [
            DayWeather(self.today - timedelta(days=1), self.et0, 30.0, 10.0),
            DayWeather(self.today, self.et0, 33.0, 20.0),
        ]


@pytest.fixture
def env():
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    limiter.reset()
    e = Env()
    main.app.dependency_overrides[main.get_today] = lambda: e.today
    main.app.dependency_overrides[main.get_fetcher] = lambda: e.fetch
    with TestClient(main.app) as c:
        e.client = c
        yield e
    main.app.dependency_overrides.clear()


def make_farm(env, **over):
    r = env.client.post("/api/farms", json={**FARM, **over})
    assert r.status_code == 201, r.text
    return r.json()["token"]


# ---- Farms ------------------------------------------------------------------------------

def test_create_and_read_farm(env):
    token = make_farm(env)
    assert len(token) >= 20
    r = env.client.get(f"/api/farms/{token}").json()
    assert r["baseline_litres_per_palm"] == 400
    assert r["start_date"] == DAY0.isoformat()
    assert "id" not in r


def test_create_requires_consent(env):
    r = env.client.post("/api/farms", json={**FARM, "consent": False})
    assert r.status_code == 422


def test_baseline_in_minutes_converted_with_flow(env):
    token = make_farm(env, baseline_value=50, baseline_unit="minutes", flow_lpm=8)
    assert env.client.get(f"/api/farms/{token}").json()["baseline_litres_per_palm"] == 400


def test_baseline_minutes_without_flow_rejected(env):
    r = env.client.post("/api/farms", json={**FARM, "baseline_unit": "minutes", "flow_lpm": None})
    assert r.status_code == 422


def test_unknown_token_404(env):
    assert env.client.get("/api/farms/nope/today").status_code == 404


# ---- Today -----------------------------------------------------------------------------

def test_today_advice(env):
    token = make_farm(env)
    t = env.client.get(f"/api/farms/{token}/today").json()
    # ET0 8, Kc 0.95, 64 m2, cover 0.45 -> 218.9 net; default EC 4 -> LR 0.25; drip 0.9
    # -> need 324.3. Week 1 stays within 15% of the usual 400 -> 340.
    assert t["need_litres_per_palm"] == pytest.approx(324.3, abs=0.1)
    assert t["litres_per_palm"] == 340
    assert t["minutes_per_palm"] == 42.5
    assert t["farm_total_litres"] == 34000
    assert t["baseline_litres_per_palm"] == 400
    assert t["reasons"] == ["hotter", "windier"]
    assert "no_ec_reading" in t["notes"]
    assert t["weather_source"] == "live"
    assert t["ro_percent"] is None
    assert t["logged_litres_per_palm"] is None


def test_today_cached_no_refetch(env):
    token = make_farm(env)
    env.client.get(f"/api/farms/{token}/today")
    env.client.get(f"/api/farms/{token}/today")
    assert env.fetches == 1


def test_today_without_flow_hides_minutes(env):
    token = make_farm(env, flow_lpm=None)
    assert env.client.get(f"/api/farms/{token}/today").json()["minutes_per_palm"] is None


def test_weather_down_uses_monthly_average_then_recovers(env):
    token = make_farm(env)
    env.fail = True
    t = env.client.get(f"/api/farms/{token}/today").json()
    assert t["weather_source"] == "monthly_average"
    assert "weather_monthly_average" in t["notes"]
    env.fail = False
    t = env.client.get(f"/api/farms/{token}/today").json()
    assert t["weather_source"] == "live"


def test_weather_down_uses_last_good_day(env):
    token = make_farm(env)
    env.client.get(f"/api/farms/{token}/today")            # caches live for DAY0
    env.today = DAY0 + timedelta(days=1)
    env.fail = True
    t = env.client.get(f"/api/farms/{token}/today").json()
    assert t["weather_source"] == "last_good"
    assert t["et0_mm"] == 8.0


def test_ro_farm_gets_blend(env):
    token = make_farm(env, has_ro=True, ro_output_lph=2000)
    env.client.post(f"/api/farms/{token}/readings", json={"ec_well": 6.0, "ec_ro": 0.5})
    t = env.client.get(f"/api/farms/{token}/today").json()
    assert t["ro_percent"] == 60 and t["well_percent"] == 40
    assert t["brine_avoided_litres_farm"] > 0


def test_new_reading_recomputes_today(env):
    token = make_farm(env)
    before = env.client.get(f"/api/farms/{token}/today").json()
    env.client.post(f"/api/farms/{token}/readings", json={"ec_well": 1.0})
    after = env.client.get(f"/api/farms/{token}/today").json()
    assert "no_ec_reading" not in after["notes"]
    assert after["need_litres_per_palm"] < before["need_litres_per_palm"]   # less leaching


# ---- Done log ---------------------------------------------------------------------------

def test_log_done_litres_and_upsert(env):
    token = make_farm(env)
    assert env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 350}).status_code == 200
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 340})
    t = env.client.get(f"/api/farms/{token}/today").json()
    assert t["logged_litres_per_palm"] == 340
    assert env.client.get(f"/api/farms/{token}/results").json()["days_logged"] == 1


def test_log_done_minutes(env):
    token = make_farm(env)
    r = env.client.post(f"/api/farms/{token}/logs", json={"actual_minutes_per_palm": 40}).json()
    assert r["actual_litres_per_palm"] == 320


def test_log_needs_exactly_one_value(env):
    token = make_farm(env)
    assert env.client.post(f"/api/farms/{token}/logs", json={}).status_code == 422
    both = {"actual_litres_per_palm": 1, "actual_minutes_per_palm": 1}
    assert env.client.post(f"/api/farms/{token}/logs", json=both).status_code == 422


def test_log_rejects_future_or_before_start(env):
    token = make_farm(env)
    for d in (DAY0 + timedelta(days=1), DAY0 - timedelta(days=1)):
        r = env.client.post(f"/api/farms/{token}/logs",
                            json={"actual_litres_per_palm": 300, "date": d.isoformat()})
        assert r.status_code == 422


# ---- Readings & results ------------------------------------------------------------------

def test_readings_list_and_warning(env):
    token = make_farm(env)
    env.client.post(f"/api/farms/{token}/readings", json={"ec_well": 6.0})
    env.today = DAY0 + timedelta(days=21)
    env.client.post(f"/api/farms/{token}/readings", json={"ec_well": 6.5, "ec_brine": 12})
    r = env.client.get(f"/api/farms/{token}/readings").json()
    assert [x["ec_well"] for x in r["readings"]] == [6.0, 6.5]
    assert r["ec_warning"] is True


def test_results_savings_only_logged_days(env):
    token = make_farm(env)
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 340})   # day 0
    env.today = DAY0 + timedelta(days=10)
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 300})   # day 10
    r = env.client.get(f"/api/farms/{token}/results").json()
    assert r["days_logged"] == 2
    assert r["days_active"] == 11
    assert r["litres_saved_total"] == (60 + 100) * 100
    assert r["litres_saved_week"] == 100 * 100
    assert r["brine_avoided_total_l"] is None


def test_results_ro_hours_and_brine(env):
    token = make_farm(env, has_ro=True, ro_output_lph=2000)
    env.client.post(f"/api/farms/{token}/readings", json={"ec_well": 6.0, "ec_ro": 0.5})
    env.client.get(f"/api/farms/{token}/today")                   # 60% RO
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 350})
    r = env.client.get(f"/api/farms/{token}/results").json()
    applied = 350 * 100
    assert r["ro_hours_total"] == pytest.approx(0.6 * applied / 2000, abs=0.1)
    assert r["brine_avoided_total_l"] == pytest.approx(0.4 * applied * 0.35 / 0.65, abs=1)


def test_results_savings_in_dirhams(env):
    token = make_farm(env)
    cost, results = f"/api/farms/{token}/pump-cost", f"/api/farms/{token}/results"
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 300})
    assert env.client.get(results).json()["aed_saved_total"] is None

    # 365 AED a month is 12 AED a day. Using a quarter less water saves 3 AED.
    assert env.client.put(cost, json={"aed_per_month": 365}).status_code == 200
    r = env.client.get(results).json()
    assert (r["pump_cost_aed_month"], r["aed_saved_week"], r["aed_saved_total"]) == (365, 3, 3)

    # Using more than usual costs money, like it does in litres.
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 500})
    assert env.client.get(results).json()["aed_saved_total"] == -3

    for bad in ({"aed_per_month": 0}, {"aed_per_month": -5}, {"aed_per_month": 2_000_000}, {}):
        assert env.client.put(cost, json=bad).status_code == 422
    env.client.put(cost, json={"aed_per_month": None})
    assert env.client.get(results).json()["aed_saved_total"] is None


# ---- Admin ---------------------------------------------------------------------------------

def test_admin_needs_password(env):
    assert env.client.get("/api/admin/farms").status_code == 401
    assert env.client.get("/api/admin/farms", headers={"X-Admin-Password": "x"}).status_code == 401


def test_admin_list(env):
    make_farm(env)
    make_farm(env, farm_name="Second")
    rows = env.client.get("/api/admin/farms", headers=ADMIN).json()
    assert [r["code"] for r in rows] == ["Farm A", "Farm B"]


def test_csv_export_anonymized_by_default(env):
    token = make_farm(env)
    env.client.post(f"/api/farms/{token}/logs", json={"actual_litres_per_palm": 340})
    r = env.client.get("/api/admin/export.csv", headers=ADMIN)
    assert r.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(r.text)))
    assert rows[0]["farm"] == "Farm A"
    assert "Al Nakheel" not in r.text and "Saeed" not in r.text
    assert rows[0]["litres_saved_total"] == "6000"
    assert rows[0]["saving_pct"] == "15.0"
    named = env.client.get("/api/admin/export.csv?anonymize=false", headers=ADMIN).text
    assert "Al Nakheel Farm" in named


def test_farm_code_sequence():
    from app.services import farm_code
    assert [farm_code(i) for i in (0, 1, 25, 26, 27)] == \
        ["Farm A", "Farm B", "Farm Z", "Farm AA", "Farm AB"]


def test_seed_creates_demo_and_if_missing_keeps_it(env, monkeypatch):
    from app import seed
    monkeypatch.setattr(seed, "uae_today", lambda: DAY0)
    seed.seed()
    r = env.client.get("/api/farms/demo-liwa/results").json()
    assert r["days_logged"] == len(seed.DEMO_LOGS)
    env.client.post("/api/farms/demo-liwa/logs", json={"actual_litres_per_palm": 200})
    seed.seed(if_missing=True)                       # must not wipe
    assert env.client.get("/api/farms/demo-liwa/results").json()["days_logged"] == len(seed.DEMO_LOGS) + 1
    seed.seed()                                      # full reset
    assert env.client.get("/api/farms/demo-liwa/results").json()["days_logged"] == len(seed.DEMO_LOGS)
