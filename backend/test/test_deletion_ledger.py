"""Deletion ledger (I-12.14): deleted accounts stay deleted after a restore."""
import importlib

from conftest import insert_user
from helpers import body, value_doc
from util import deletion_ledger


def test_deleting_an_account_records_only_a_hash(client, db, headers):
    db.values.insert_one(value_doc())
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200, body(resp)
    [entry] = list(db.deletion_ledger.find())
    assert entry["_id"] == deletion_ledger.entry_id("u1") and entry["reason"] == "request" and entry["deleted_at"]
    assert "u1" not in str(entry)


def test_reapply_erases_restored_accounts_in_the_ledger(app, db):
    insert_user(db)                                                         # u1: deleted later, then "restored"
    insert_user(db, user_id="u2", email="kept@example.com")
    db.values.insert_many([value_doc(), value_doc(_id="v2", user_id="u2")])
    deletion_ledger.record(db, "u1")
    deletion_ledger.record(db, "u1")                                        # idempotent
    assert db.deletion_ledger.count_documents({}) == 1
    assert deletion_ledger.reapply(db, app.config["secret_key"]) == 1
    assert db.users.find_one({"_id": "u1"}) is None and db.values.count_documents({"user_id": "u1"}) == 0
    assert db.users.find_one({"_id": "u2"}) and db.values.count_documents({"user_id": "u2"}) == 1
    assert deletion_ledger.reapply(db, app.config["secret_key"]) == 0     # nothing left to erase
    assert db.deletion_ledger.count_documents({}) == 1


def test_cli_and_empty_ledger(app, db, capsys):
    assert deletion_ledger.reapply(db, "k") == 0
    assert deletion_ledger.main(["count"], db=db, config=app.config) == 0
    assert capsys.readouterr().out.strip() == "0"
    insert_user(db)
    deletion_ledger.record(db, "u1", reason="retention")
    assert deletion_ledger.main(["reapply"], db=db, config=app.config) == 0
    assert "1 account(s) erased again" in capsys.readouterr().out
    assert db.users.count_documents({}) == 0


def test_migration_adds_the_ttl_index(db):
    migration = importlib.import_module("migrations.versions.0025_deletion_ledger")
    migration.up(db)
    index = db.deletion_ledger.index_information()["ttl_deleted_at"]
    assert index["expireAfterSeconds"] == deletion_ledger.KEEP_DAYS * 86400
    migration.down(db)
    assert "ttl_deleted_at" not in db.deletion_ledger.index_information()
