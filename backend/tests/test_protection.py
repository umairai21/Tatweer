"""Regression tests: simultaneous requests, input limits, privacy and traffic control."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlmodel import Session, select

from app import main, privacy, security, seed, settings
from app import weather as w
from app.db import engine

from .test_api import ADMIN, DAY0, FARM, env, make_farm  # noqa: F401  (env is a fixture)

RO = {"has_ro": True, "ro_output_lph": 2000}


def url(token, path=""):
    return f"/api/farms/{token}{path}"


# ---- Simultaneous requests ------------------------------------------------------------

@pytest.mark.parametrize("method,path,body", [
    ("GET", "/today", None),
    ("POST", "/logs", {"actual_litres_per_palm": 300}),
    ("POST", "/readings", {"ec_well": 5}),
])
def test_simultaneous_requests_all_succeed(env, method, path, body):
    for _ in range(5):
        token = make_farm(env)
        with ThreadPoolExecutor(6) as pool:
            codes = list(pool.map(
                lambda _: env.client.request(method, url(token, path), json=body).status_code, range(6)))
        assert codes == [200] * 6


# ---- RO -------------------------------------------------------------------------------

def test_reading_after_log_keeps_ro_results(env):
    token = make_farm(env, **RO)
    env.client.get(url(token, "/today"))
    env.client.post(url(token, "/logs"), json={"actual_litres_per_palm": 350})
    env.client.post(url(token, "/readings"), json={"ec_well": 6.0, "ec_ro": 0.5})
    assert env.client.get(url(token, "/results")).json()["ro_hours_total"] > 0


def test_backdated_reading_keeps_past_advice(env):
    token = make_farm(env, **RO)
    env.client.get(url(token, "/today"))
    env.client.post(url(token, "/logs"), json={"actual_litres_per_palm": 350})
    before = env.client.get(url(token, "/results")).json()["brine_avoided_total_l"]
    env.today += timedelta(days=3)
    env.client.post(url(token, "/readings"), json={"ec_well": 9, "date": DAY0.isoformat()})
    assert env.client.get(url(token, "/results")).json()["brine_avoided_total_l"] == before


def test_ro_share_never_needs_more_than_a_day(env):
    token = make_farm(env, has_ro=True, ro_output_lph=600)
    env.client.post(url(token, "/readings"), json={"ec_well": 8, "ec_ro": 0.5})
    t = env.client.get(url(token, "/today")).json()
    assert "ro_limited" in t["notes"]
    assert 23.5 < t["ro_litres_per_palm"] * FARM["palms"] / 600 <= 24.1
    env.client.post(url(token, "/logs"), json={"actual_litres_per_palm": 1000})
    assert env.client.get(url(token, "/results")).json()["ro_hours_total"] <= 24


def test_last_ro_salinity_is_kept(env):
    token = make_farm(env, **RO)
    env.client.post(url(token, "/readings"), json={"ec_well": 8, "ec_ro": 2.0})
    before = env.client.get(url(token, "/today")).json()["ro_percent"]
    env.today += timedelta(days=7)
    env.client.post(url(token, "/readings"), json={"ec_well": 8})
    assert env.client.get(url(token, "/today")).json()["ro_percent"] == before


# ---- Input limits -----------------------------------------------------------------------

@pytest.mark.parametrize("bad", [
    {"baseline_value": 40_000},
    {"baseline_value": 1000, "baseline_unit": "minutes", "flow_lpm": 8},
    {"farm_name": "   "},
    {"lat": 48.8, "lon": 2.3},
    {"phone": "<script>"},
    {"consent_transfer": False},
])
def test_bad_sign_up_rejected(env, bad):
    assert env.client.post("/api/farms", json={**FARM, **bad}).status_code == 422


def test_log_limit_applies_to_minutes(env):
    token = make_farm(env)
    body = {"actual_minutes_per_palm": 1400}
    assert env.client.post(url(token, "/logs"), json=body).status_code == 422


# ---- Privacy -------------------------------------------------------------------------------

def test_location_is_stored_coarsely(env):
    token = make_farm(env, lat=23.12999, lon=53.78123)
    f = env.client.get(url(token)).json()
    assert (f["lat"], f["lon"]) == (23.13, 53.78)


def test_export_correct_and_delete(env):
    token = make_farm(env)
    env.client.get(url(token, "/today"))
    env.client.post(url(token, "/logs"), json={"actual_litres_per_palm": 300})
    env.client.post(url(token, "/readings"), json={"ec_well": 5})
    data = env.client.get(url(token, "/export")).json()
    assert data["consents"][0]["version"] == privacy.CONSENT_VERSION
    assert all(data[k] for k in ("weather", "advice", "water_logs", "salt_readings"))
    assert "token" not in data["farm"]

    fixed = {"farm_name": "New", "contact_name": "Ali", "phone": "+971 50 000 0000", "lat": 23.2, "lon": 53.9}
    assert env.client.patch(url(token), json=fixed).json()["farm_name"] == "New"

    assert env.client.delete(url(token)).status_code == 204
    assert env.client.get(url(token)).status_code == 404
    with Session(engine) as s:
        for model in privacy.FARM_TABLES.values():
            assert s.exec(select(model)).all() == []


def test_inactive_farms_are_deleted(env):
    quiet, active = make_farm(env), make_farm(env)
    later = DAY0 + timedelta(days=settings.RETENTION_DAYS + 1)
    env.today = later
    env.client.post(url(active, "/logs"), json={"actual_litres_per_palm": 300})
    with Session(engine) as s:
        assert privacy.purge_inactive(s, later) == 1
    assert env.client.get(url(quiet)).status_code == 404
    assert env.client.get(url(active)).status_code == 200


def test_demo_farm_protected_and_not_counted(env, monkeypatch):
    monkeypatch.setattr(seed, "uae_today", lambda: DAY0)
    demo = url(seed.seed())
    assert env.client.delete(demo).status_code == 403
    assert env.client.put(demo + "/pump-cost", json={"aed_per_month": 1}).status_code == 403
    assert env.client.get("/api/admin/farms", headers=ADMIN).json() == []
    assert len(env.client.get("/api/admin/export.csv", headers=ADMIN).text.splitlines()) == 1


def test_export_does_not_contain_formulas(env):
    make_farm(env, farm_name="=1+1")
    text = env.client.get("/api/admin/export.csv?anonymize=false", headers=ADMIN).text
    assert "'=1+1" in text


# ---- Traffic control and errors -----------------------------------------------------------

def test_wrong_admin_passwords_are_blocked(env):
    codes = [env.client.get("/api/admin/farms", headers={"X-Admin-Password": "x"}).status_code
             for _ in range(main.ADMIN_FAILURES + 1)]
    assert codes == [401] * main.ADMIN_FAILURES + [429]
    assert env.client.get("/api/admin/farms", headers=ADMIN).status_code == 429


def test_sign_up_limit(env):
    for _ in range(main.SIGNUPS_PER_HOUR):
        make_farm(env)
    r = env.client.post("/api/farms", json=FARM)
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0


def test_request_limit_skips_health_check(env, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_PER_MINUTE", 3)
    assert [env.client.get("/api/farms/x").status_code for _ in range(4)] == [404, 404, 404, 429]
    assert env.client.get("/api/health").status_code == 200


def test_large_request_rejected(env):
    r = env.client.post("/api/farms", content=b"x" * (security.MAX_BODY_BYTES + 1))
    assert r.status_code == 413


def test_crash_is_readable_by_the_web_app_and_hides_the_token(env, monkeypatch, caplog):
    token = make_farm(env)
    monkeypatch.setattr(main.services, "farm_results", lambda *a: 1 / 0)
    caplog.set_level("INFO", "uvicorn.error")
    r = env.client.get(url(token, "/results"), headers={"Origin": "http://localhost:5173"})
    assert (r.status_code, r.json()) == (500, {"detail": "server error"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "unhandled error" in caplog.text
    assert token not in " ".join(rec.getMessage() for rec in caplog.records if rec.name == "uvicorn.error")


def test_weather_outage_is_not_retried_at_once(monkeypatch):
    calls = []

    def down(lat, lon):
        calls.append(1)
        raise w.WeatherError("down")

    monkeypatch.setattr(w, "fetch_daily", down)
    monkeypatch.setattr(w, "_retry_after", 0.0)
    for _ in range(3):
        with pytest.raises(w.WeatherError):
            w.fetch_daily_shared(23.13, 53.79)
    assert len(calls) == 1


def test_pasted_settings_lose_stray_line_breaks():
    """A value pasted into Render with a line break at the end must still work."""
    import os
    import subprocess
    import sys
    env = {**os.environ, "DATABASE_URL": "postgresql://u:p@host:5432/postgres\n",
           "ADMIN_PASSWORD": " a-long-team-password \n"}
    out = subprocess.run(
        [sys.executable, "-c", "from app import settings; print(repr(settings.DATABASE_URL), repr(settings.ADMIN_PASSWORD))"],
        env=env, capture_output=True, text=True, check=True).stdout
    assert out.strip() == "'postgresql+psycopg://u:p@host:5432/postgres' 'a-long-team-password'"
