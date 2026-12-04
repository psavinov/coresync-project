"""Derived profile signals (I-05.20): computed values, debounce after edits, nightly sweep, never user-editable."""
import datetime as dt

import pytest
from freezegun import freeze_time

from conftest import auth, insert_user
from jobs import derived as derived_jobs
from util import derived_signals
from util.profiles import ensure_profile

NOW = dt.datetime(2026, 12, 4, 12, 0)


@pytest.fixture
def ann(db):
    user = insert_user(db, user_id="u1", email="ann@example.com", date_of_birth=dt.datetime(1990, 12, 5),
                       timezone="Europe/Madrid")
    ensure_profile(db, db.users.find_one({"_id": "u1"}))
    db.value_templates.insert_many([
        {"_id": "family", "category": "relationships", "active": True}, {"_id": "health", "category": "health", "active": True},
        {"_id": "friends", "category": "relationships"}, {"_id": "career", "category": "career"},
    ])
    return user


def values(db, *rows):
    db["values"].insert_many([{"_id": f"v{i}", "user_id": "u1", "title": key or f"own{i}", "color": "#1F9D6B",
                               "weight": weight, "position": i, "template_key": key, **extra}
                              for i, (key, weight, extra) in enumerate(rows)])


def checkins(db, *days, status="done"):
    db.action_logs.insert_many([{"_id": f"l{d}{status}", "user_id": "u1", "action_id": "a1", "status": status,
                                 "occurrence_date": d} for d in days])


def test_compute(db, ann):
    values(db, ("health", 4, {}), ("family", 5, {}), (None, 9, {}), ("friends", 3, {}),
           ("career", 8, {"archived_at": NOW}))
    db.goals.insert_many([{"_id": "g1", "user_id": "u1", "achieved": True}, {"_id": "g2", "user_id": "u1"},
                          {"_id": "g3", "user_id": "u1", "achieved": True, "archived_at": NOW},
                          {"_id": "g4", "user_id": "other", "achieved": True}])
    checkins(db, "2026-12-03", "2026-12-02", "2026-12-01", "2026-11-28")
    checkins(db, "2026-12-04", status="skipped")
    derived = derived_signals.compute(db, "u1", now=NOW)
    assert derived == {
        "top_values": ["family", "health", "friends"],          # by weight; own wording and archived left out
        "focus_areas": ["relationships", "health"],             # relationships 5+3 > health 4
        "age_bracket": "35-44",                                 # 35 today, 36 tomorrow
        "streak_days": 3,                                       # 1–3 Dec; today has no check-in yet
        "goals_achieved": 1,
    }


def test_streak_rules():
    today = dt.date(2026, 12, 4)
    d = lambda n: today - dt.timedelta(days=n)  # noqa: E731
    assert derived_signals.streak({d(0), d(1), d(2)}, today) == 3
    assert derived_signals.streak({d(1), d(2)}, today) == 2          # today still open
    assert derived_signals.streak({d(2), d(3)}, today) == 0          # yesterday missed
    assert derived_signals.streak(set(), today) == 0


def test_edits_mark_the_profile_and_the_job_updates_it_within_the_window(app, client, db, ann):
    with freeze_time(NOW):
        headers = auth("u1")                    # issued on the frozen clock, so it isn't "from the future"
        res = client.post("/users/u1/values", headers=headers,
                          json={"title": "Family", "weight": 5, "color": "#1F9D6B", "custom": False,
                                "template_key": "family"})
        assert res.status_code in (200, 201), res.get_json()
        due = db.profiles.find_one({"_id": "u1"})["derived_due_at"]
        assert due == NOW + dt.timedelta(seconds=derived_signals.DEBOUNCE_SECONDS)
        # A second edit in the burst keeps the first due time (one recompute for the burst).
    with freeze_time(NOW + dt.timedelta(seconds=10)):
        client.post("/users/u1/values", headers=headers, json={"title": "Health", "weight": 4, "color": "#1F9D6B",
                                                               "custom": False, "template_key": "health"})
        assert db.profiles.find_one({"_id": "u1"})["derived_due_at"] == due
        with app.app_context():
            assert derived_jobs.recompute_due_profiles.fn() == 0             # not yet
    with freeze_time(NOW + dt.timedelta(seconds=derived_signals.DEBOUNCE_SECONDS + 1)), app.app_context():
        assert derived_jobs.recompute_due_profiles.fn() == 1
    profile = db.profiles.find_one({"_id": "u1"})
    assert profile["derived"]["top_values"] == ["family", "health"] and "derived_due_at" not in profile


def test_reads_and_failed_writes_dont_mark(client, db, ann):
    headers = auth("u1")
    client.get("/users/u1/values", headers=headers)
    client.post("/users/u1/values", headers=headers, json={"title": ""})            # 400
    client.patch("/users/u1/notification-preferences", headers=headers, json={})    # not a derived input
    assert db.profiles.find_one({"_id": "u1"}).get("derived_due_at") is None


def test_birthday_moves_the_bracket_in_the_nightly_sweep(app, db, ann):
    def sweep(at):
        with freeze_time(at), app.app_context():
            return derived_jobs.recompute_all_profiles.fn()

    assert sweep(NOW) == 1
    assert db.profiles.find_one({"_id": "u1"})["derived"]["age_bracket"] == "35-44"
    db.users.update_one({"_id": "u1"}, {"$set": {"date_of_birth": dt.datetime(1981, 12, 5)}})
    sweep(NOW)
    assert db.profiles.find_one({"_id": "u1"})["derived"]["age_bracket"] == "35-44"   # 44 today
    sweep(NOW + dt.timedelta(days=1))
    assert db.profiles.find_one({"_id": "u1"})["derived"]["age_bracket"] == "45-54"   # 45 tomorrow


def test_derived_is_never_user_editable(client, db, ann):
    res = client.patch("/users/u1/profile", headers=auth("u1"), json={"derived": {"streak_days": 999}})
    assert res.status_code == 400
    assert db.profiles.find_one({"_id": "u1"})["derived"]["streak_days"] == 0


def test_missing_user_or_profile(db):
    assert derived_signals.compute(db, "ghost") is None
    insert_user(db, user_id="np", email="np@example.com")
    assert derived_signals.recompute(db, "np") is None                   # no profile document


def test_profile_edits_still_work_after_a_recompute(client, db, ann):
    """Regression: the job's bookkeeping fields must not make PATCH /profile fail validation."""
    db.profiles.update_one({"_id": "u1"}, {"$set": {"derived_at": NOW, "derived_due_at": NOW}})
    res = client.patch("/users/u1/profile", headers=auth("u1"), json={"bio": "hi"})
    assert res.status_code == 200, res.get_json()
    assert "derived_due_at" not in res.get_json() and "derived_at" not in res.get_json()
    assert client.post("/users/u1/profile/preview", headers=auth("u1"), json={}).status_code == 200


def test_profile_edits_mark_derived_due_but_previews_dont(client, db, ann):
    with freeze_time(NOW):
        headers = auth("u1")
        client.post("/users/u1/profile/preview", headers=headers, json={"bio": "x"})
        assert db.profiles.find_one({"_id": "u1"}).get("derived_due_at") is None
        client.patch("/users/u1/profile", headers=headers, json={"bio": "x"})
        assert db.profiles.find_one({"_id": "u1"})["derived_due_at"] is not None
