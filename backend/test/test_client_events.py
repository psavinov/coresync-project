"""Client events batch endpoint (plans/11 I-14.03)."""
import pytest

from helpers import body

URL = "/api/v1/events"
ANON = "3b1f0c2e-9a7d-4e21-b5c4-0f6d8e2a1b3c"


def send(client, events, **extra):
    payload = {"anonymous_id": ANON, "events": events}
    payload.update(extra)
    return client.post(URL, json=payload)


def test_valid_batch_is_stored_anonymously(client, db):
    resp = send(client, [{"name": "onboarding_step_viewed", "props": {"step": "values"}},
                         {"name": "theme_changed", "props": {"theme": "dark"}}], locale="ru", theme="dark")
    assert resp.status_code == 202
    assert body(resp) == {"accepted": 2, "rejected": []}
    docs = list(db.events.find().sort("name", 1))
    assert [d["name"] for d in docs] == ["onboarding_step_viewed", "theme_changed"]
    assert all(d["actor"] == f"a:{ANON}" and d["salt_id"] is None for d in docs)
    assert docs[0]["locale"] == "ru" and docs[0]["theme"] == "dark"
    assert db.analytics_salts.count_documents({}) == 0


def test_invalid_events_are_rejected_with_a_code(client, db):
    resp = send(client, [
        {"name": "suggestion_accepted", "props": {"kind": "goal", "template_id": "family.dinner"}},
        {"name": "no_such_event"},
        {"name": "user_signed_up", "props": {"method": "password"}},          # server-only
        {"name": "suggestion_shown", "props": {"kind": "goal", "title": "My private goal"}},
        {"name": "report_viewed", "props": {"section": "everything"}},
        "not an object",
    ])
    assert resp.status_code == 202
    assert body(resp) == {"accepted": 1, "rejected": [
        {"index": 1, "code": "event.unknown"}, {"index": 2, "code": "event.server_only"},
        {"index": 3, "code": "event.invalid_props"}, {"index": 4, "code": "event.invalid_props"},
        {"index": 5, "code": "event.invalid"}]}
    assert db.events.count_documents({}) == 1
    assert "My private goal" not in str(list(db.events.find()))


@pytest.mark.parametrize("payload, code", [
    ({"events": "x"}, "batch.invalid"),
    ({"anonymous_id": ANON}, "batch.invalid"),
    ({"anonymous_id": ANON, "events": []}, "batch.empty"),
    ({"anonymous_id": ANON, "events": [{"name": "theme_changed", "props": {"theme": "dark"}}] * 51}, "batch.too_large"),
    ({"anonymous_id": "short", "events": [{"name": "theme_changed", "props": {"theme": "dark"}}]}, "batch.anonymous_id"),
    ({"events": [{"name": "theme_changed", "props": {"theme": "dark"}}]}, "batch.anonymous_id"),
])
def test_malformed_batches(client, db, payload, code):
    resp = client.post(URL, json=payload)
    assert resp.status_code == 400 and body(resp)["code"] == code
    assert db.events.count_documents({}) == 0


def test_unknown_locale_and_theme_are_dropped(client, db):
    send(client, [{"name": "theme_changed", "props": {"theme": "light"}}], locale="<script>", theme="neon")
    doc = db.events.find_one()
    assert doc["locale"] is None and doc["theme"] is None


def test_rate_limited(client, app, db):
    app.config["RATELIMIT_ENABLED"] = True
    try:
        statuses = [send(client, [{"name": "theme_changed", "props": {"theme": "dark"}}]).status_code
                    for _ in range(61)]
    finally:
        app.config["RATELIMIT_ENABLED"] = False
    assert statuses[-1] == 429 and set(statuses[:60]) == {202}


# --- consent (I-14.05) -------------------------------------------------------------------

def test_signed_in_user_is_identified_only_with_consent(client, db, user, headers):
    event = [{"name": "theme_changed", "props": {"theme": "dark"}}]
    client.post(URL, json={"anonymous_id": ANON, "events": event}, headers=headers)
    assert db.events.find_one()["actor"] == f"a:{ANON}"           # token ignored without consent

    assert client.post("/users/u1/consents", json={"kind": "analytics", "granted": True},
                       headers=headers).status_code == 201
    assert db.users.find_one({"_id": "u1"})["analytics_consent"] is True
    db.events.delete_many({})
    client.post(URL, json={"anonymous_id": ANON, "events": event}, headers=headers)
    actor = db.events.find_one()["actor"]
    assert actor.startswith("u:") and "u1" not in actor

    client.post("/users/u1/consents", json={"kind": "analytics", "granted": False}, headers=headers)
    db.events.delete_many({})
    client.post(URL, json={"anonymous_id": ANON, "events": event}, headers=headers)
    assert db.events.find_one()["actor"] == f"a:{ANON}"


def test_invalid_token_falls_back_to_anonymous(client, db):
    client.post(URL, json={"anonymous_id": ANON, "events": [{"name": "theme_changed", "props": {"theme": "dark"}}]},
                headers={"Authorization": "Bearer nonsense"})
    assert db.events.find_one()["actor"] == f"a:{ANON}"


def test_profile_exposes_analytics_consent(client, user, headers):
    from test_auth import basic
    assert body(client.post("/auth/login", headers=basic("user@example.com", "secret123")))["analytics_consent"] is False
