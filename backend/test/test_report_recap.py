"""Weekly recap and focus goals (RP-05): cards from stored snapshots only; focus follow-up; notification numbers."""
import datetime as dt

from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc
from report import recap, store


def seed(db):
    db.values.insert_many([value_doc(_id="v1", title="Health", weight=5), value_doc(_id="v2", title="Career", weight=2)])
    db.goals.insert_many([goal_doc(_id="g1", value_id="v1", title="Run 5k"), goal_doc(_id="g2", value_id="v2", title="Ship"),
                          goal_doc(_id="g3", value_id="v1", title="Sleep early")])
    daily = dict(repeat=True, repeat_rule="daily", start_date=dt.datetime(2026, 5, 1, 8), end_date=None)
    db.actions.insert_many([action_doc(_id="a1", goal_id="g1", value_id="v1", **daily),
                            action_doc(_id="a2", goal_id="g2", value_id="v2", **daily)])


def log(db, action, day, status="done"):
    db.action_logs.insert_one({"_id": f"{action}-{day}", "user_id": "u1", "action_id": action,
                               "occurrence_date": day, "status": status})


def snap(db, when, trigger="manual", extra=None):
    with freeze_time(f"{when} 12:00:00"):
        return store.create_snapshot(db, "u1", dt.date.fromisoformat(when), trigger=trigger, extra=extra)


def cards_of(db, doc):
    return {c["code"]: c["params"] for c in recap.build(*store.recap_context(db, "u1", doc["_id"]))}


def test_first_recap_is_week_and_next(db, user):
    seed(db)
    for d in range(1, 8):
        log(db, "a2", f"2026-06-{d:02d}")
    first = snap(db, "2026-06-07")
    cards = cards_of(db, first)
    assert list(cards) == ["WEEK", "NEXT"] or list(cards) == ["WEEK"]
    assert cards["WEEK"] == {"alignment": first["metrics"]["alignment"], "delta": None, "done": 7, "expected": 14}


def test_week_with_focus_mover_wins(db, user):
    seed(db)
    for d in range(1, 8):
        log(db, "a2", f"2026-06-{d:02d}")
    review = snap(db, "2026-06-07", trigger="review", extra={"review": {"focus_goal_ids": ["g1", "g3", "gone"]}})
    for d in range(8, 15):
        log(db, "a1", f"2026-06-{d:02d}")                    # the focus goal moved; Health gains points
    db.goals.update_one({"_id": "g3"}, {"$set": {"achieved": True}})
    week = snap(db, "2026-06-14")
    cards = cards_of(db, week)
    assert cards["WEEK"]["delta"] == week["metrics"]["alignment"] - review["metrics"]["alignment"]
    assert cards["MOVER"]["value_id"] in ("v1", "v2") and cards["MOVER"]["delta"] != 0
    focus = cards["FOCUS"]
    assert [g["goal_id"] for g in focus["goals"]] == ["g1", "g3"]                 # the deleted one is skipped
    assert focus["goals"][0] == {"goal_id": "g1", "title": "Run 5k", "achieved": False, "done": 7, "expected": 7,
                                 "has_actions": True}
    assert focus["goals"][1]["has_actions"] is False and focus["goals"][1]["achieved"] is True
    assert focus["moved"] == 2 and focus["total"] == 2
    assert cards["WINS"]["achieved"] == ["Sleep early"] and cards["WINS"]["streak"] >= 7
    # the recap is built from stored snapshots only: editing live data changes nothing
    db.goals.delete_many({})
    db.action_logs.delete_many({})
    assert cards_of(db, week) == cards


def test_steady_week_and_no_focus(db, user):
    seed(db)
    first = snap(db, "2026-06-07")
    second = snap(db, "2026-06-08")
    cards = cards_of(db, second)
    assert cards["MOVER"] == {"steady": True} and "FOCUS" not in cards and "WINS" not in cards
    assert first


def test_personal_best_needs_four_earlier_snapshots_of_the_same_algorithm(db, user):
    from rbac.assignments import grant
    grant(db, "u1", "advanced", granted_by="t")                     # free keeps only 4 visible
    seed(db)
    docs = [snap(db, f"2026-06-0{d}") for d in range(1, 5)]
    for d in range(5, 10):
        log(db, "a1", f"2026-06-{d:02d}")
        log(db, "a2", f"2026-06-{d:02d}")
    better = snap(db, "2026-06-09")
    assert better["metrics"]["follow_through"] > max(d["metrics"]["follow_through"] or 0 for d in docs)
    best = cards_of(db, better)["WINS"]["best"]
    assert best in ("alignment", "follow_through")
    db.reports.update_many({"_id": {"$ne": better["_id"]}}, {"$set": {"algorithm_version": "1.0"}})
    assert cards_of(db, better).get("WINS", {}).get("best") is None


def test_recap_api_404s_and_focus_endpoint(client, db, headers, other_user):
    seed(db)
    with freeze_time("2026-06-07 12:00:00"):
        resp = client.post("/users/u1/reports", headers=headers, json={"trigger": "review", "focus_goal_ids": ["g1", "g2"]})
        assert resp.status_code == 201
        rid = body(resp)["id"]
        out = body(client.get(f"/users/u1/reports/{rid}/recap", headers=headers))
        assert out["id"] == rid and out["cards"][0]["code"] == "WEEK"
        assert client.get("/users/u1/reports/nope/recap", headers=headers).status_code == 404
        assert client.get(f"/users/{other_user['_id']}/reports/{rid}/recap", headers=headers).status_code in (403, 404)
        db.goals.update_one({"_id": "g2"}, {"$set": {"archived_at": dt.datetime(2026, 6, 7)}})
        focus = body(client.get("/users/u1/focus", headers=headers))
        assert [g["_id"] for g in focus["goals"]] == ["g1"] and focus["goals"][0]["title"] == "Run 5k"
        db.reports.update_one({"_id": rid}, {"$set": {"hidden_at": dt.datetime(2026, 6, 7)}})
        assert client.get(f"/users/u1/reports/{rid}/recap", headers=headers).status_code == 404
        assert body(client.get("/users/u1/focus", headers=headers)) == {"since": None, "goals": []}
    db.reports.update_one({"_id": rid}, {"$set": {"hidden_at": None}})
    with freeze_time("2026-06-25 12:00:00"):                                 # older than 14 days: no focus strip
        assert body(client.get("/users/u1/focus", headers=headers))["goals"] == []


def test_weekly_notification_carries_the_numbers(app, db, user, bus):
    seed(db)
    log(db, "a1", "2026-06-07")
    with app.app_context():
        doc = snap(db, "2026-06-07", trigger="weekly")
    with freeze_time("2026-06-07 12:00:01"):                 # the inbox TTL index would expire it at real time
        note = db.notifications.find_one({"user_id": "u1"})
    params = note["i18n"]["params"]
    assert params["alignment"] == doc["metrics"]["alignment"]
    assert params["done"] == doc["metrics"]["follow_through_counts"]["done"]
    assert params["expected"] == doc["metrics"]["follow_through_counts"]["expected"]


def test_recap_and_focus_follow_their_rollout_flag(client, db, headers):
    """RI-002: on for free and paid by default; the `report_recap` flag turns both endpoints off (404)."""
    seed(db)
    rid = body(client.post("/users/u1/reports", headers=headers))["id"]
    assert client.get(f"/users/u1/reports/{rid}/recap", headers=headers).status_code == 200
    assert client.get("/users/u1/focus", headers=headers).status_code == 200
    db.flags.update_one({"_id": "report_recap"}, {"$set": {"enabled": False}})
    from flags.service import bump_version
    bump_version(db)
    assert client.get(f"/users/u1/reports/{rid}/recap", headers=headers).status_code == 404
    assert client.get("/users/u1/focus", headers=headers).status_code == 404


def test_no_change_or_mover_right_after_the_calculation_changed(db, user):
    seed(db)
    first = snap(db, "2026-06-07")
    db.reports.update_one({"_id": first["_id"]}, {"$set": {"algorithm_version": "2.0", "metrics.alignment": 10}})
    cards = cards_of(db, snap(db, "2026-06-14"))
    assert cards["WEEK"]["delta"] is None and "MOVER" not in cards


def test_migration_gives_library_actions_their_templates_length(db):
    import importlib
    m = importlib.import_module("migrations.versions.0071_durations_from_templates")
    db.action_templates.insert_many([{"_id": "run", "duration_minutes": 45}, {"_id": "call"}])
    start = dt.datetime(2026, 5, 1, 8)
    db.actions.insert_many([
        {"_id": "unset", "template_id": "run", "start_date": start, "end_date": None, "repeat": True},
        {"_id": "own", "template_id": "run", "start_date": start, "duration_minutes": 20},
        {"_id": "old", "template_id": "run", "start_date": start, "end_date": dt.datetime(2026, 8, 1, 9), "repeat": True},
        {"_id": "nolen", "template_id": "call", "start_date": start}, {"_id": "mine", "start_date": start}])
    m.up(db)
    m.up(db)
    assert {a["_id"]: a.get("duration_minutes") for a in db.actions.find()} == {
        "unset": 45, "own": 20, "old": None, "nolen": None, "mine": None}
    m.down(db)
