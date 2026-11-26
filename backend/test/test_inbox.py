"""In-app notification inbox model and repository (I-08.02)."""
import datetime as dt
import importlib

import mongomock
import pytest
from pydantic import ValidationError

from db.indexes import INBOX_INDEXES, create_indexes
from notifications import repository as repo
from notifications.model import InboxNotification
from util.ulid import new_ulid, ulid_time_ms


def note(**extra):
    return InboxNotification(user_id="u1", type="reminder.due", data={"action_id": "a1"},
                             i18n={"code": "REMINDER_DUE", "params": {"summary": "Call mom"}}, **extra)


def test_duplicate_dedupe_key_is_ignored(db):
    first = repo.insert(db, note(dedupe_key="reminder:a1:2024-05-01"))
    assert first and first["_id"] and len(first["_id"]) == 26
    assert repo.insert(db, note(dedupe_key="reminder:a1:2024-05-01")) is None
    assert repo.insert(db, InboxNotification(user_id="u2", type="reminder.due", i18n={"code": "REMINDER_DUE"},
                                             dedupe_key="reminder:a1:2024-05-01")) is not None   # per user
    repo.insert(db, note())
    repo.insert(db, note())                                   # no key: never deduplicated
    assert db.notifications.count_documents({"user_id": "u1"}) == 3


def test_paging_unread_and_read(db):
    ids = [repo.insert(db, note())["_id"] for _ in range(5)]
    assert ids == sorted(ids)                                 # ULIDs sort by creation
    page = repo.page(db, "u1", limit=2)
    assert [d["_id"] for d in page] == ids[:-3:-1]
    assert [d["_id"] for d in repo.page(db, "u1", before=page[-1]["_id"], limit=10)] == ids[2::-1]
    assert repo.unread_count(db, "u1") == 5
    read = repo.mark_read(db, "u1", ids[0], now=dt.datetime(2024, 5, 1))
    assert read["read_at"] == dt.datetime(2024, 5, 1)
    assert repo.mark_read(db, "u1", ids[0], now=dt.datetime(2024, 6, 1))["read_at"] == dt.datetime(2024, 5, 1)
    assert repo.mark_read(db, "u2", ids[1]) is None
    assert [d["_id"] for d in repo.page(db, "u1", unread=True)] == ids[:0:-1]
    assert repo.mark_all_read(db, "u1") == 4 and repo.unread_count(db, "u1") == 0
    repo.mark_delivered(db, ids[1], "sse")
    assert "sse_at" in db.notifications.find_one({"_id": ids[1]})["delivered"]


def test_model_validation_and_indexes(db):
    with pytest.raises(ValidationError):
        InboxNotification(user_id="u1", type="spam", i18n={"code": "X1"})
    with pytest.raises(ValidationError):
        InboxNotification(user_id="u1", type="system.notice", i18n={"code": "lower case"})
    info = db.notifications.index_information()
    assert info["ttl_created_90d"]["expireAfterSeconds"] == 90 * 24 * 3600
    assert info["uniq_user_dedupe"]["unique"] is True


def test_ulids_are_monotonic_and_decode():
    a, b, c = new_ulid(), new_ulid(), new_ulid()
    assert a < b < c and len(a) == 26
    fixed = new_ulid(1_700_000_000_000)
    assert ulid_time_ms(fixed) == 1_700_000_000_000 and fixed < a
    assert new_ulid(1_700_000_000_001)[:10] > fixed[:10]


def test_migration_moves_leftover_skips_out_of_the_way():
    m = importlib.import_module("migrations.versions.0021_inbox_indexes")
    db = mongomock.MongoClient().get_database("inbox_mig")
    db.notifications.create_index([("user_id", 1), ("action_id", 1)], unique=True)
    db.notifications.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 1,
                                 "expire_at": dt.datetime(2099, 1, 1)})
    m.up(db)
    assert db.notifications.count_documents({}) == 0 and db.reminder_skips.count_documents({"action_id": "a1"}) == 1
    assert set(db.notifications.index_information()) == {"_id_"} | {o["name"] for _, _, o in INBOX_INDEXES}
    m.down(db)
    create_indexes(db, INBOX_INDEXES)
