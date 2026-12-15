"""Migrations framework (plans/11 I-12.06)."""
import datetime
import threading
import time
import types

import mongomock
import pytest

from migrations import MigrationRunner, discover, pending_migrations
from migrations import __main__ as cli
from migrations.runner import LOCKS, Migration, MigrationLock, batched


def make(version, calls, down=True):
    module = types.SimpleNamespace(up=lambda db: (calls.append(("up", version)),
                                                  db.things.update_one({"_id": version}, {"$set": {"v": 1}}, upsert=True)))
    if down:
        module.down = lambda db: (calls.append(("down", version)), db.things.delete_one({"_id": version}))
    return Migration(version, module)


@pytest.fixture
def mdb():
    return mongomock.MongoClient().get_database("migr")


def test_upgrade_applies_in_order_once(mdb):
    calls = []
    migrations = [make("0001_a", calls), make("0002_b", calls)]
    runner = MigrationRunner(mdb, migrations)
    assert runner.upgrade() == ["0001_a", "0002_b"]
    assert runner.upgrade() == []
    assert calls == [("up", "0001_a"), ("up", "0002_b")]
    assert runner.status() == [("0001_a", True), ("0002_b", True)]
    assert mdb.schema_migrations.find_one({"_id": "0001_a"})["duration_ms"] >= 0
    assert mdb[LOCKS].count_documents({}) == 0          # lock released


def test_upgrade_to_target_and_downgrade(mdb):
    calls = []
    migrations = [make("0001_a", calls), make("0002_b", calls)]
    runner = MigrationRunner(mdb, migrations)
    assert runner.upgrade("0001_a") == ["0001_a"]
    assert [m.version for m in pending_migrations(mdb, migrations)] == ["0002_b"]
    runner.downgrade("0001_a")
    assert mdb.things.count_documents({}) == 0
    with pytest.raises(RuntimeError):
        runner.downgrade("0002_b")                       # not applied


def test_downgrade_without_down_fails(mdb):
    runner = MigrationRunner(mdb, [make("0001_a", [], down=False)])
    runner.upgrade()
    with pytest.raises(RuntimeError, match="no down"):
        runner.downgrade("0001_a")


def test_failed_migration_is_not_recorded_and_releases_lock(mdb):
    def boom(db):
        raise ValueError("bad data")
    runner = MigrationRunner(mdb, [Migration("0001_boom", types.SimpleNamespace(up=boom))])
    with pytest.raises(ValueError):
        runner.upgrade()
    assert mdb.schema_migrations.count_documents({}) == 0
    assert mdb[LOCKS].count_documents({}) == 0


def test_lock_is_exclusive_and_expires(mdb):
    now = [datetime.datetime(2026, 1, 1)]
    a = MigrationLock(mdb, ttl_seconds=60, clock=lambda: now[0])
    b = MigrationLock(mdb, ttl_seconds=60, clock=lambda: now[0])
    assert a.acquire() is True
    assert b.acquire() is False
    b.release()                                          # not the owner: no effect
    assert b.acquire() is False
    now[0] += datetime.timedelta(seconds=61)             # crashed owner: lease expired
    assert b.acquire() is True
    b.release()
    assert a.acquire() is True


def test_second_runner_waits_then_finds_nothing_pending(mdb):
    calls = []
    migrations = [make("0001_a", calls)]
    holder = MigrationLock(mdb)
    assert holder.acquire()
    waiting = MigrationRunner(mdb, migrations, poll_seconds=0.01, wait_seconds=5)
    result = {}
    thread = threading.Thread(target=lambda: result.setdefault("applied", waiting.upgrade()))
    thread.start()
    time.sleep(0.05)
    assert "applied" not in result                       # blocked on the lock
    MigrationRunner(mdb, migrations).migrations[0].up(mdb)  # the holder "migrates"...
    mdb.schema_migrations.insert_one({"_id": "0001_a"})
    holder.release()                                     # ...and releases
    thread.join(2)
    assert result["applied"] == []
    assert calls == [("up", "0001_a")]


def test_wait_times_out(mdb):
    assert MigrationLock(mdb).acquire()
    with pytest.raises(TimeoutError):
        MigrationRunner(mdb, [], wait_seconds=0, poll_seconds=0).upgrade()


def test_discover_validates_names(tmp_path, monkeypatch):
    pkg = tmp_path / "fakever"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "0001_ok.py").write_text("def up(db):\n    pass\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    assert [m.version for m in discover(str(pkg), "fakever")] == ["0001_ok"]
    (pkg / "0001_dup.py").write_text("def up(db):\n    pass\n")
    with pytest.raises(RuntimeError, match="Duplicate"):
        discover(str(pkg), "fakever")
    (pkg / "0001_dup.py").unlink()
    (pkg / "Bad-Name.py").write_text("")
    with pytest.raises(RuntimeError, match="Bad migration file name"):
        discover(str(pkg), "fakever")
    (pkg / "Bad-Name.py").unlink()
    (pkg / "0002_noup.py").write_text("x = 1\n")
    with pytest.raises(RuntimeError, match="no up"):
        discover(str(pkg), "fakever")


def test_real_versions_are_valid():
    discover()


def test_batched_walks_everything(mdb):
    mdb.items.insert_many([{"_id": i} for i in range(7)])
    batches = list(batched(mdb.items, {}, batch_size=3))
    assert [len(b) for b in batches] == [3, 3, 1]


def test_cli_status_and_upgrade(mdb, capsys, monkeypatch):
    calls = []
    monkeypatch.setattr("migrations.runner.discover", lambda *a, **k: [make("0001_a", calls)])
    assert cli.main(["status"], db=mdb) == 0
    assert "[ ] 0001_a" in capsys.readouterr().out
    cli.main(["upgrade"], db=mdb)
    assert "Applied 1 migration(s): 0001_a" in capsys.readouterr().out
    cli.main(["downgrade", "0001_a"], db=mdb)
    assert "Reverted 0001_a." in capsys.readouterr().out


def test_every_real_migration_reverts_and_reapplies_to_the_same_indexes():
    """BI-012/B-105: all real migrations down to empty and up again leave the same indexes; no down() fails because an
    older migration's spec list also covers an index a later one owns."""
    from db.indexes import drop_index
    db = mongomock.MongoClient().db
    runner = MigrationRunner(db)
    runner.upgrade()

    def indexes():
        out = {}
        for name in db.list_collection_names():
            if name in ("schema_migrations", "migration_lock"):
                continue
            out[name] = sorted(db[name].index_information())
        return {k: v for k, v in out.items() if v != ["_id_"]}

    before = indexes()
    for migration in reversed(runner.migrations):
        runner.downgrade(migration.version)
    assert not runner.status() or not any(done for _, done in runner.status())
    runner.upgrade()
    assert indexes() == before
    drop_index(db.reports, "no_such_index")        # missing index: no error
    drop_index(db.no_such_collection, "x")         # missing collection: no error


def test_reverting_0015_while_the_inbox_exists_refuses_without_changes():
    """BI-012: `notifications` is the inbox since 0021, so 0015 can't rename `reminder_skips` back."""
    import importlib
    m = importlib.import_module("migrations.versions.0015_rename_reminder_skips")
    db = mongomock.MongoClient().db
    db.notifications.insert_one({"_id": "n1", "kind": "inbox"})
    db.reminder_skips.insert_one({"_id": "s1", "user_id": "u", "action_id": "a"})
    with pytest.raises(RuntimeError, match="Restore the backup"):
        m.down(db)
    assert db.reminder_skips.count_documents({}) == 1 and db.notifications.count_documents({}) == 1
