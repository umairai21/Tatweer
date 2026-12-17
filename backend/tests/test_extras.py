"""Frond pickups and the photo ripeness check (the AI services are faked)."""

from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest
from sqlmodel import Session

from app import main, privacy, ripeness, security, seed, settings
from tests.test_api import ADMIN, DAY0, env, make_farm  # noqa: F401  (env is a fixture)

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 50
BOOKING = {"preferred_date": DAY0.isoformat(), "load_size": "medium", "phone": "+971 50 123 4567"}


def book(env, token, **over):
    return env.client.post(f"/api/farms/{token}/pickups", json={**BOOKING, **over})


def test_pickup_full_flow(env):
    token = make_farm(env)
    r = book(env, token, note="near the gate")
    assert r.status_code == 201 and r.json()["status"] == "requested"
    assert "phone" not in r.json()                       # not exposed on the farm link
    assert book(env, token).status_code == 409           # one open pickup at a time

    row = env.client.get("/api/admin/pickups", headers=ADMIN).json()[0]
    assert row["phone"] == BOOKING["phone"] and row["farm_name"] == "Al Nakheel Farm"
    url = f"/api/admin/pickups/{row['id']}"
    assert env.client.patch(url, headers=ADMIN, json={"status": "scheduled"}).status_code == 422
    day = (DAY0 + timedelta(days=2)).isoformat()
    env.client.patch(url, headers=ADMIN, json={"status": "scheduled", "scheduled_date": day})
    mine = env.client.get(f"/api/farms/{token}/pickups").json()[0]
    assert mine["status"] == "scheduled" and mine["scheduled_date"] == day

    assert env.client.patch(url, headers=ADMIN, json={"status": "collected"}).status_code == 200
    assert env.client.patch(url, headers=ADMIN, json={"status": "cancelled"}).status_code == 409
    assert book(env, token).status_code == 201           # can book again


def test_pickup_cancel_only_own(env):
    a, b = make_farm(env), make_farm(env)
    pid = book(env, a).json()["id"]
    assert env.client.post(f"/api/farms/{b}/pickups/{pid}/cancel").status_code == 404
    assert env.client.post(f"/api/farms/{a}/pickups/{pid}/cancel").json()["status"] == "cancelled"
    assert env.client.post(f"/api/farms/{a}/pickups/{pid}/cancel").status_code == 409


@pytest.mark.parametrize("over", [
    {"preferred_date": (DAY0 - timedelta(days=1)).isoformat()},
    {"preferred_date": (DAY0 + timedelta(days=61)).isoformat()},
    {"load_size": "huge"},
    {"phone": "call me"},
])
def test_pickup_rejects_bad_input(env, over):
    assert book(env, make_farm(env), **over).status_code == 422


def test_team_cannot_confirm_a_past_day(env):
    token = make_farm(env)
    url = f"/api/admin/pickups/{book(env, token).json()['id']}"
    past = (DAY0 - timedelta(days=1)).isoformat()
    assert env.client.patch(url, headers=ADMIN, json={"status": "scheduled", "scheduled_date": past}).status_code == 422
    assert env.client.get(f"/api/farms/{token}/pickups").json()[0]["status"] == "requested"


def test_pickup_id_out_of_range(env):
    token = make_farm(env)
    assert env.client.post(f"/api/farms/{token}/pickups/{2**70}/cancel").status_code == 422


def test_farm_with_a_pickup_is_not_deleted_as_inactive(env):
    token = make_farm(env)
    book(env, token, preferred_date=(DAY0 + timedelta(days=30)).isoformat())
    with Session(main.engine) as s:
        day = DAY0 + timedelta(days=settings.RETENTION_DAYS + 1)
        assert privacy.purge_inactive(s, day) == 0
        assert privacy.purge_inactive(s, day + timedelta(days=30)) == 1


def test_admin_pickups_need_password(env):
    assert env.client.get("/api/admin/pickups").status_code == 401
    assert env.client.patch("/api/admin/pickups/1", json={"status": "collected"}).status_code == 401


def photo(env, token, data=JPEG):
    return env.client.post(f"/api/farms/{token}/ripeness", files={"photo": ("d.jpg", data, "image/jpeg")})


@pytest.fixture
def ai(env, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    state = SimpleNamespace(calls=[], fail=False)

    def fake(data, media_type):
        state.calls.append(media_type)
        if state.fail:
            raise ripeness.RipenessError("down")
        return ripeness.RipenessResult(stage="rutab", confidence="high", mixed=True)

    main.app.dependency_overrides[main.get_classifier] = lambda: fake
    return state


def test_photo_check(env, ai):
    r = photo(env, make_farm(env))
    assert r.json() == {"stage": "rutab", "confidence": "high", "mixed": True}
    assert ai.calls == ["image/jpeg"]


def test_photo_check_off_without_key(env, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_PROFILE", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert env.client.get("/api/ripeness/status").json() == {"photo_enabled": False}
    assert photo(env, make_farm(env)).status_code == 503


def test_photo_rejects_bad_files(env, ai):
    token = make_farm(env)
    assert photo(env, token, b"not an image").status_code == 415
    assert photo(env, token, JPEG + b"0" * ripeness.MAX_PHOTO_BYTES).status_code == 413
    assert ai.calls == []


def test_photo_daily_limits_count_failures(env, ai, monkeypatch):
    monkeypatch.setattr(settings, "RIPENESS_DAILY_PER_FARM", 2)
    monkeypatch.setattr(settings, "RIPENESS_DAILY_TOTAL", 3)
    a, b = make_farm(env), make_farm(env)
    ai.fail = True
    assert photo(env, a).status_code == 502
    ai.fail = False
    assert photo(env, a).status_code == 200
    assert photo(env, a).status_code == 429              # farm limit
    assert photo(env, b).status_code == 200
    assert photo(env, b).status_code == 429              # total limit
    env.today = DAY0 + timedelta(days=1)
    assert photo(env, a).status_code == 200


def test_photo_uploads_are_limited_per_minute(env, ai, monkeypatch):
    monkeypatch.setattr(main, "PHOTOS_PER_MINUTE", 1)
    token = make_farm(env)
    assert photo(env, token).status_code == 200
    assert photo(env, token).status_code == 429


def test_normal_photo_passes_the_request_size_limit(env, ai):
    big = JPEG + b"0" * (500 * 1024)                     # a shrunk phone photo is about this size
    assert photo(env, make_farm(env), big).status_code == 200
    # Only the photo route gets the larger limit.
    r = env.client.post("/api/farms", content=b"x" * (security.MAX_BODY_BYTES + 1))
    assert r.status_code == 413


def test_demo_farm_cannot_ask_for_pickup(env, monkeypatch):
    monkeypatch.setattr(seed, "uae_today", lambda: DAY0)
    token = seed.seed()
    assert book(env, token).status_code == 403
    assert env.client.get("/api/admin/pickups", headers=ADMIN).json() == []


def test_pickups_and_photo_checks_are_exported_and_deleted(env, ai):
    token = make_farm(env)
    book(env, token)
    photo(env, token)
    data = env.client.get(f"/api/farms/{token}/export").json()
    assert data["frond_pickups"][0]["load_size"] == "medium"
    assert data["ripeness_checks"][0]["stage"] == "rutab"
    assert env.client.delete(f"/api/farms/{token}").status_code == 204
    assert env.client.get("/api/admin/pickups", headers=ADMIN).json() == []


# ---- Gemini (Google's replies are faked) ---------------------------------------------------

def gemini_reply(status=200, text='{"stage": "khalal", "confidence": "medium", "mixed": false}',
                 finish="STOP"):
    body = {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": finish}]}
    return httpx.Response(status, json=body if status == 200 else {"error": {"message": "x"}})


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "g-test")
    for other in ("GROQ_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(other, raising=False)
    state = SimpleNamespace(reply=gemini_reply(), replies=[], urls=[], sent=None)

    def fake_post(url, json, headers, timeout):
        state.sent = SimpleNamespace(url=url, json=json, headers=headers)
        state.urls.append(url)
        return state.replies.pop(0) if state.replies else state.reply

    monkeypatch.setattr(ripeness.httpx, "post", fake_post)
    return state


def test_gemini_is_used_when_its_key_is_set(gemini):
    r = ripeness.classify_photo(JPEG, "image/jpeg")
    assert (r.stage, r.confidence, r.mixed) == ("khalal", "medium", False)
    assert "gemini-flash-latest:generateContent" in gemini.sent.url
    assert gemini.sent.headers["x-goog-api-key"] == "g-test"
    assert "g-test" not in gemini.sent.url                   # key never in the URL (logs)
    part = gemini.sent.json["contents"][0]["parts"][0]["inlineData"]
    assert part["mimeType"] == "image/jpeg"


def test_gemini_model_can_be_changed(gemini, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-other-flash")
    ripeness.classify_photo(JPEG, "image/jpeg")
    assert "/gemini-other-flash:generateContent" in gemini.sent.url


@pytest.mark.parametrize("reply", [
    gemini_reply(429),                                     # free quota used up
    gemini_reply(400),                                     # bad key or model name
    gemini_reply(text="not json"),
    gemini_reply(text='{"stage": "ripe", "confidence": "high", "mixed": false}'),
    gemini_reply(finish="SAFETY"),
    httpx.Response(200, json={"promptFeedback": {"blockReason": "OTHER"}}),
])
def test_gemini_failures_become_a_retry_message(gemini, reply):
    gemini.reply = reply
    with pytest.raises(ripeness.RipenessError):
        ripeness.classify_photo(JPEG, "image/jpeg")


def test_photo_check_through_the_api_with_gemini(env, gemini):
    assert env.client.get("/api/ripeness/status").json() == {"photo_enabled": True}
    assert photo(env, make_farm(env)).json() == {"stage": "khalal", "confidence": "medium", "mixed": False}
    gemini.reply = gemini_reply(429)
    assert photo(env, make_farm(env)).status_code == 502


@pytest.mark.parametrize("status", [503, 429])
def test_gemini_busy_tries_the_backup_model_once(gemini, status):
    gemini.replies = [gemini_reply(status)]
    assert ripeness.classify_photo(JPEG, "image/jpeg").stage == "khalal"
    assert [u.split("/models/")[1] for u in gemini.urls] == [
        "gemini-flash-latest:generateContent", "gemini-flash-lite-latest:generateContent"]


def test_gemini_bad_key_does_not_try_the_backup(gemini):
    gemini.reply = gemini_reply(400)
    with pytest.raises(ripeness.RipenessError):
        ripeness.classify_photo(JPEG, "image/jpeg")
    assert len(gemini.urls) == 1


# ---- Groq, and trying services in turn (replies are faked) ---------------------------------

def groq_reply(status=200, text='{"stage": "tamr", "confidence": "high", "mixed": false}'):
    body = {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}
    return httpx.Response(status, json=body if status == 200 else {"error": {"message": "x"}})


def test_order_of_services(monkeypatch):
    for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(k, raising=False)
    assert ripeness.providers() == [] and not ripeness.enabled()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "a")
    monkeypatch.setenv("GROQ_API_KEY", "q")
    assert ripeness.providers() == ["groq", "claude"]
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    assert ripeness.providers() == ["gemini", "groq", "claude"]


def test_groq_alone(gemini, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setenv("GROQ_API_KEY", "q-test")
    gemini.reply = groq_reply(text='<think>brown, wrinkled</think> {"stage": "tamr", "confidence": "high", "mixed": false}')
    assert ripeness.classify_photo(JPEG, "image/jpeg").stage == "tamr"
    sent = gemini.sent
    assert sent.url == ripeness.GROQ_URL and sent.headers["Authorization"] == "Bearer q-test"
    assert sent.json["model"] == ripeness.GROQ_DEFAULT_MODEL
    assert sent.json["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_groq_is_used_when_gemini_is_busy(gemini, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "q-test")
    gemini.replies = [gemini_reply(503), gemini_reply(503), groq_reply()]
    assert ripeness.classify_photo(JPEG, "image/jpeg").stage == "tamr"
    assert len(gemini.urls) == 3 and gemini.urls[-1] == ripeness.GROQ_URL


@pytest.mark.parametrize("reply", [groq_reply(429), groq_reply(404), groq_reply(text="ripe"),
                                   groq_reply(text='{"stage": "ripe", "confidence": "high", "mixed": false}')])
def test_groq_failures(gemini, monkeypatch, reply):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setenv("GROQ_API_KEY", "q-test")
    gemini.reply = reply
    with pytest.raises(ripeness.RipenessError):
        ripeness.classify_photo(JPEG, "image/jpeg")
