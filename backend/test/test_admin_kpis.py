"""Admin KPI API (I-14.07): metrics_daily as JSON and CSV, admin-only."""
import csv
import datetime
import io

import pytest

from analytics.dashboard import COLUMNS, date_range
from analytics.metrics import aggregate
from conftest import auth, insert_user, make_admin

API = "/api/v1/admin/metrics"


@pytest.fixture
def metrics(db):
    day = datetime.datetime(2026, 11, 20)
    db.users.insert_one({"_id": "k1", "email": "k1@example.com", "analytics_consent": True})
    db.analytics_salts.insert_one({"_id": "s1", "secret": "x", "created_at": day})
    db.events.insert_many([
        {"_id": "e1", "name": "user_signed_up", "actor": "u:a", "ts": day, "props": {"method": "password"}},
        {"_id": "e2", "name": "check_in_recorded", "actor": "u:a", "ts": day + datetime.timedelta(hours=2),
         "props": {"status": "done"}},
        {"_id": "e3", "name": "check_in_recorded", "actor": "u:a", "ts": day + datetime.timedelta(days=1),
         "props": {"status": "skipped"}},
    ])
    aggregate(db, datetime.date(2026, 11, 19), datetime.date(2026, 11, 22), now=datetime.datetime(2026, 12, 3))


def test_json_rows_for_a_range(client, db, metrics):
    admin = make_admin(db)
    res = client.get(f"{API}?from=2026-11-19&to=2026-11-22", headers=admin)
    assert res.status_code == 200 and res.headers["Cache-Control"] == "no-store"
    data = res.get_json()
    assert [c["key"] for c in data["columns"]] == [name for name, _, _ in COLUMNS]
    rows = {r["date"]: r for r in data["items"]}
    assert list(rows) == ["2026-11-19", "2026-11-20", "2026-11-21", "2026-11-22"]
    assert rows["2026-11-20"]["signups"] == 1 and rows["2026-11-20"]["dau"] == 1
    assert rows["2026-11-20"]["follow_through_users_7d"] == 1
    assert rows["2026-11-21"]["follow_through_rate_7d"] == 0.5 and rows["2026-11-21"]["retention_d1"] is None
    assert rows["2026-11-20"]["retention_d1"] == 1.0


def test_csv_export(client, db, metrics):
    admin = make_admin(db)
    res = client.get(f"{API}.csv?from=2026-11-19&to=2026-11-22", headers=admin)
    assert res.status_code == 200 and res.mimetype == "text/csv"
    assert 'filename="coresync-kpis-2026-11-19-2026-11-22.csv"' in res.headers["Content-Disposition"]
    table = list(csv.reader(io.StringIO(res.get_data(as_text=True))))
    assert table[0][:3] == ["date", "complete", "signups"] and len(table) == 5
    nov20 = dict(zip(table[0], table[2]))
    assert nov20["date"] == "2026-11-20" and nov20["signups"] == "1" and nov20["nps_score"] == ""
    bad = client.get(f"{API}.csv?from=2026-11-22&to=2026-11-01", headers=admin)
    assert bad.status_code == 400 and bad.get_json()["code"] == "VALIDATION_ERROR"


def test_date_range_rules():
    today = datetime.date(2026, 12, 3)
    assert date_range({}, today) == (datetime.date(2026, 11, 4), today)
    assert date_range({"days": "7"}, today) == (datetime.date(2026, 11, 27), today)
    for bad in ({"from": "2025-01-01"}, {"from": "nope"}, {"from": "2026-12-05"}):
        with pytest.raises(ValueError):
            date_range(bad, today)


def test_only_admin_access(client, db, user, headers):
    from rbac.assignments import grant
    insert_user(db, user_id="m4", email="m4@example.com", email_verified=True, mfa={"enabled": True})
    grant(db, "m4", "moderator", granted_by="t")
    for h in (headers, auth("m4", mfa=True)):
        assert client.get(API, headers=h).status_code == 403
        res = client.get(f"{API}.csv", headers=h)
        assert res.status_code == 403 and res.mimetype == "application/json"
    assert client.get(API).status_code == 401
