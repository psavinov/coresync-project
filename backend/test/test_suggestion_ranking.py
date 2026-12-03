"""Suggestion events and ranking v1 (I-03.10)."""
import copy

import pytest

from conftest import auth
from suggestions import events, repository
from suggestions.importer import run_import
from suggestions.ranking import rank
from test_suggestions_personal import RAW, add_goal, add_value, ids, suggest, suggest_actions
from conftest import default_role


@pytest.fixture(autouse=True)
def paid_plan(db):
    """These tests cover the feature itself; the plan gate (I-07.14) is tested in test_rbac_wiring.py."""
    default_role(db, "premium")


@pytest.fixture
def catalogue(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    return db


def post(client, batch, user="u1"):
    return client.post(f"/users/{user}/suggestions/events", json={"events": batch}, headers=auth(user))


def ev(template_id, event="shown", kind="goal", **extra):
    return {"kind": kind, "template_id": template_id, "event": event, **extra}


def test_events_are_recorded_and_unknown_templates_skipped(client, catalogue, user):
    resp = post(client, [ev("health.run-10k"), ev("health.run-10k", "accepted", lang="ru"),
                         ev("family", "shown", kind="value"), ev("nope.nothing")])
    assert resp.status_code == 200 and resp.get_json() == {"recorded": 3, "ignored": 1}
    stored = list(catalogue.suggestion_events.find({}, {"_id": 0, "at": 0}))
    assert {"user_id": "u1", "kind": "goal", "template_id": "health.run-10k", "event": "accepted", "lang": "ru"} in stored
    assert all(e["lang"] in ("en", "ru") for e in stored)


@pytest.mark.parametrize("body", [{}, {"events": []}, {"events": "x"}, {"events": [ev("a.b", "liked")]},
                                  {"events": [ev("a.b", kind="habit")]}, {"events": [{"kind": "goal", "event": "shown"}]},
                                  {"events": [ev("a.b")] * 101}, {"events": [5]}])
def test_malformed_batches_are_400(client, catalogue, user, body):
    assert client.post("/users/u1/suggestions/events", json=body, headers=auth("u1")).status_code == 400


def test_events_need_the_owner(client, catalogue, user):
    assert client.post("/users/u2/suggestions/events", json={"events": [ev("health.run-10k")]},
                       headers=auth("u1")).status_code == 403
    assert client.post("/api/v1/users/u1/suggestions/events", json={"events": []}).status_code == 401


def test_bayesian_smoothing_needs_evidence():
    prior = 0.1
    lucky = events.smoothed(accepted=2, shown=2, prior=prior)            # 2/2
    proven = events.smoothed(accepted=300, shown=600, prior=prior)       # 300/600
    assert proven > lucky > events.smoothed(0, 0, prior) == pytest.approx(prior)
    assert events.smoothed(5, 3, prior) == events.smoothed(5, 5, prior)  # accepted never exceeds shown


def _events(db, template_id, shown_users, accepted_users, kind="goal", event_extra=()):
    docs = [{"user_id": u, "kind": kind, "template_id": template_id, "event": "shown", "lang": "en",
             "at": events.utcnow()} for u in shown_users]
    docs += [{**d, "event": "accepted"} for d in docs if d["user_id"] in accepted_users]
    db.suggestion_events.insert_many(docs + list(event_extra))


def test_popularity_job_reorders_suggestions_deterministically(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    assert ids(suggest(client, "v1")) == ["health.walk-8000-steps", "health.run-10k", "health.sleep-7-hours"]
    many = [f"x{i}" for i in range(40)]
    _events(catalogue, "health.sleep-7-hours", many, many[:30])   # 30/40 accepted
    _events(catalogue, "health.run-10k", many[:3], many[:3])      # 3/3: little evidence
    _events(catalogue, "health.run-10k", many[:3], many[:3])      # same users again: counted once
    _events(catalogue, "health.walk-8000-steps", many, [])        # shown to 40, never taken
    changed = events.update_popularity(catalogue)
    assert changed["goal"] >= 3
    order = ids(suggest(client, "v1"))
    assert order == ["health.sleep-7-hours", "health.run-10k", "health.walk-8000-steps"]
    assert ids(suggest(client, "v1")) == order                     # stable
    sleep = catalogue.goal_templates.find_one({"_id": "health.sleep-7-hours"})
    assert sleep["acceptance"] == {"shown": 40, "accepted": 30, "dismissed": 0, "score": pytest.approx(sleep["acceptance"]["score"])}
    assert abs(sleep["popularity"] - sleep["acceptance"]["score"] * 1000) <= 1
    # Running it again changes nothing, and a re-import keeps the counters (they are job-managed).
    assert events.update_popularity(catalogue) == {"value": 0, "goal": 0, "action": 0}
    result = run_import(catalogue, copy.deepcopy(RAW), required_languages=("en",))
    assert result["ok"] and result["summary"]["goals"]["updated"] == 0
    assert catalogue.goal_templates.find_one({"_id": "health.sleep-7-hours"})["popularity"] == sleep["popularity"]


def test_dismissed_suggestions_sink_for_that_user_only(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    assert post(client, [ev("health.walk-8000-steps", "dismissed")]).status_code == 200
    assert ids(suggest(client, "v1"))[-1] == "health.walk-8000-steps"
    add_goal(catalogue, "g1", "Race", "v1", template_id="health.run-10k")
    post(client, [ev("health.run-10k.run-twice-a-week", "dismissed", kind="action")])
    assert ids(suggest_actions(client, "g1", level="mid"))[0] == "health.run-10k.long-run"
    assert ids(suggest_actions(client, "g1", level="mid"))[-1] == "health.run-10k.run-twice-a-week"   # below other levels too


def test_horizon_match_comes_before_popularity(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    assert ids(suggest(client, "v1", horizon="1y"))[0] == "health.run-10k"
    assert suggest(client, "v1", horizon="5y").status_code == 400


def test_rank_tie_breaks():
    docs = [{"_id": "b", "popularity": 5, "order": 2}, {"_id": "a", "popularity": 5, "order": 2},
            {"_id": "c", "popularity": 9, "order": 9}, {"_id": "d", "popularity": 5, "order": 1}]
    assert [d["_id"] for d in rank([(0, d) for d in docs])] == ["c", "d", "a", "b"]
    assert [d["_id"] for d in rank([(0, d) for d in docs], dismissed={"c"})] == ["d", "a", "b", "c"]
    assert [d["_id"] for d in rank([(1, docs[2]), (0, docs[0])])] == ["b", "c"]


def test_suggestion_events_are_erased_with_the_account(catalogue, user, app):
    from util.account_deletion import erase_user_data
    catalogue.suggestion_events.insert_one({"user_id": "u1", "kind": "goal", "template_id": "x.y", "event": "shown"})
    assert erase_user_data(catalogue, "u1", app.config["secret_key"])["suggestion_events"] == 1


def test_popularity_job_is_scheduled_nightly():
    from jobs.scheduler import PERIODIC_JOBS
    from jobs.suggestions import update_suggestion_popularity
    assert (update_suggestion_popularity, {"hour": 3, "minute": 45}) in PERIODIC_JOBS


def test_acceptance_report_is_read_only_and_says_when_there_is_enough_data(catalogue):
    empty = events.acceptance_report(catalogue)
    assert empty["goal"]["shown"] == 0 and not empty["goal"]["ready_to_tune"] and empty["goal"]["best"] == []
    users = [f"u{i}" for i in range(events.PRIOR_WEIGHT)]
    _events(catalogue, "health.run-10k", users, users[:15])
    _events(catalogue, "health.run-10k", users[:3], [], event_extra=[
        {"user_id": "u0", "kind": "goal", "template_id": "health.run-10k", "event": "dismissed", "lang": "en",
         "at": events.utcnow()}])
    before = list(catalogue.goal_templates.find({}, {"popularity": 1, "acceptance": 1}))
    report = events.acceptance_report(catalogue)["goal"]
    assert list(catalogue.goal_templates.find({}, {"popularity": 1, "acceptance": 1})) == before   # nothing written
    assert report["shown_templates"] == 1 and report["seasoned_templates"] == 1 and not report["ready_to_tune"]
    assert report["best"][0]["template_id"] == "health.run-10k" and report["best"][0]["accepted"] == 15
    assert report["most_dismissed"][0]["dismissed"] == 1
    assert report["prior"] == 0.75
