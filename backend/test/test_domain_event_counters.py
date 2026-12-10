"""Live business counters (OB-11): domain events, check-ins, social actions, privacy requests."""
import datetime

import pytest
from freezegun import freeze_time
from prometheus_client import CollectorRegistry

import metrics
from analytics import track
from analytics.events import EVENTS
from conftest import auth
from helpers import action_doc, body
from metrics import definitions as d
from test_social_blocks import member, ref
from test_users import SIGNUP, captcha_ok  # noqa: F401  (fixture)


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def events(registry, event):
    return value(registry, "coresync_domain_events_total", event=event)


def test_domain_event_list_is_the_server_events_plus_the_operational_ones():
    server = {name for name, spec in EVENTS.items() if spec["source"] == "server"}
    assert set(d.DOMAIN_EVENTS) == server | set(d.OPERATIONAL_EVENTS)
    assert not {n for n, s in EVENTS.items() if s["source"] == "client"} & set(d.DOMAIN_EVENTS)   # UI events: not here


def test_series_budget():
    names = ("coresync_domain_events_total", "coresync_check_ins_total", "coresync_social_actions_total",
             "coresync_privacy_requests_total")
    series = 0
    for name in names:
        size = 1
        for values in d.BY_NAME[name].labels.values():
            size *= len(values)
        series += size
    assert series <= 60, series


def test_labels_are_only_closed_lists():
    for name in ("coresync_domain_events_total", "coresync_check_ins_total", "coresync_social_actions_total",
                 "coresync_privacy_requests_total"):
        assert set(d.BY_NAME[name].labels) <= {"event", "status", "action", "kind", "outcome"}


def test_unknown_event_name_and_props_never_become_labels(app, db, registry):
    with app.test_request_context():
        assert track("theme_changed", {"theme": "dark"}) is not None       # a client event, not in the list
        with pytest.raises(Exception):
            track("made_up_event", {"email": "a@b.c"}, user_id="u1")
    assert events(registry, "other") == 2
    samples = {s.labels["event"] for m in registry.collect() if m.name == "coresync_domain_events" for s in m.samples}
    assert samples <= set(d.DOMAIN_EVENTS) | {"other"}
    assert "made_up_event" not in samples and "theme_changed" not in samples


def test_signup_counts_once_with_analytics_consent_off(client, db, registry, captcha_ok):   # noqa: F811
    assert client.post("/users", json=dict(SIGNUP)).status_code == 200
    user = db.users.find_one({"email": "new@example.com"})
    assert not user.get("analytics_consent")
    assert events(registry, "user_signed_up") == 1


def test_a_rejected_request_does_not_count(client, db, registry, captcha_ok):   # noqa: F811
    assert client.post("/users", json={**SIGNUP, "email": "not-an-email"}).status_code >= 400
    assert events(registry, "user_signed_up") == 0


@freeze_time("2024-05-20 12:00:00")
def test_check_ins_by_status(client, db, headers, registry):
    action = action_doc(_id="a2", repeat=True, repeat_rule="weekly", start_date=datetime.datetime(2024, 5, 1, 8),
                        end_date=datetime.datetime(2024, 6, 30, 9))
    db.actions.insert_one(action)
    post = lambda day, status: client.post("/users/u1/actions/a2/logs", headers=headers,   # noqa: E731
                                           json={"date": day, "status": status})
    assert post("2024-05-15", "done").status_code == 201
    assert post("2024-05-08", "skipped").status_code == 201
    assert post("2024-05-16", "done").status_code == 400                       # not scheduled: nothing counted
    assert value(registry, "coresync_check_ins_total", status="done") == 1
    assert value(registry, "coresync_check_ins_total", status="skipped") == 1
    assert events(registry, "check_in_recorded") == 2


def test_social_invite_block_and_report_counters(app, client, db, registry):
    from social.matching import recompute_for
    for uid in ("me", "them", "other"):
        member(db, uid)
    with app.app_context():
        recompute_for(db, "me")
    assert value(registry, "coresync_social_actions_total", action="match_computed") == 1
    res = client.post("/social/reports", headers=auth("me"), json={
        "target_ref": ref(app, "me", "other", "user"), "context": "card", "reason": "spam"})
    assert res.status_code in (200, 201), res.get_data(as_text=True)
    assert value(registry, "coresync_social_actions_total", action="report_filed") == 1
    again = client.post("/social/reports", headers=auth("me"), json={
        "target_ref": ref(app, "me", "other", "user"), "context": "card", "reason": "spam"})
    assert again.status_code == 200                                              # duplicate: not counted twice
    assert value(registry, "coresync_social_actions_total", action="report_filed") == 1
    res = client.post("/social/blocks", headers=auth("me"), json={"user_ref": ref(app, "me", "them")})
    assert res.status_code == 201
    client.post("/social/blocks", headers=auth("me"), json={"user_ref": ref(app, "me", "them", "user")})
    assert value(registry, "coresync_social_actions_total", action="user_blocked") == 1


def test_invite_accept_and_decline_counters(app, db, registry):
    from social.invites import accept, send_invite
    for uid in ("a", "b", "c"):
        member(db, uid)
    with app.app_context():
        first = send_invite(db, "a", "b", preset_id="p")
        second = send_invite(db, "a", "c", preset_id="p")
        assert accept(db, first) is not None
        assert accept(db, first) is None                                         # already handled: not counted again
    assert value(registry, "coresync_social_actions_total", action="invite_sent") == 2
    assert value(registry, "coresync_social_actions_total", action="invite_accepted") == 1
    assert events(registry, "invite_sent") == 2 and events(registry, "invite_accepted") == 1
    assert second is not None


def test_support_ticket_counter(app, db, registry):
    from support.service import create_ticket
    with app.app_context():
        create_ticket(db, email="x@example.com", subject="Hi", body="Help")
    assert events(registry, "support_ticket_opened") == 1


def test_export_counts_completed_and_deletion_counts_erasure(client, db, headers, registry):
    resp = client.get("/users/u1/export", headers=headers)
    assert resp.status_code == 200
    assert value(registry, "coresync_privacy_requests_total", kind="export", outcome="completed") == 1
    assert events(registry, "data_exported") == 1
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200, body(resp)
    assert value(registry, "coresync_privacy_requests_total", kind="erasure", outcome="completed") == 1
    assert events(registry, "account_deleted") == 1


def test_failed_deletion_counts_failed_and_still_errors(client, db, headers, registry, monkeypatch):
    import controller.user_controller as uc
    monkeypatch.setattr(uc, "erase_user_data", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 500                                              # unchanged: the error still surfaces
    assert value(registry, "coresync_privacy_requests_total", kind="erasure", outcome="failed") == 1
    assert value(registry, "coresync_privacy_requests_total", kind="erasure", outcome="completed") == 0
