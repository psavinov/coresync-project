"""Role grant/revoke (I-07.11): assignments module, CLIs, last-admin rule, audit, no other admin path."""
import datetime
import re
from pathlib import Path

import pytest

from conftest import insert_user
from rbac import assignments
from rbac.assignments import LastAdmin, NotAllowed, UnknownRole, grant, revoke
from rbac.service import compute
from scripts import grant_role, revoke_role
from util.time_util import utcnow

SRC = Path(__file__).resolve().parents[1] / "src"


@pytest.fixture
def verified(db):
    return insert_user(db, user_id="v1", email="founder@example.com", email_verified=True)


def run(main, *argv, db):
    out, err = [], []
    code = main(list(argv), db=db, out=out.append, err=err.append)
    return code, out, err


def version(db, user_id):
    return db.users.find_one({"_id": user_id}).get("rbac_version", 0)


def test_grant_is_idempotent_audited_and_bumps_version(db, verified):
    doc, status = grant(db, "v1", "premium", granted_by="cli:me@host", note="beta")
    assert status == "created" and doc["active"] is True and version(db, "v1") == 1
    assert grant(db, "v1", "premium", granted_by="cli:me@host")[1] == "unchanged"
    assert db.role_assignments.count_documents({"user_id": "v1"}) == 1 and version(db, "v1") == 1
    entry = db.audit_log.find_one({"action": "role.grant"})
    assert entry["actor"] == "cli:me@host" and entry["target_id"] == "v1" and entry["after"]["role"] == "premium"
    assert compute(db, "v1")[0].roles == ("premium", "free")


def test_grant_updates_expiry_and_replaces_a_lapsed_row(db, verified):
    now = utcnow()
    soon = now + datetime.timedelta(days=1)
    grant(db, "v1", "premium", granted_by="t", expires_at=soon, now=now)
    later = now + datetime.timedelta(days=30)
    assert grant(db, "v1", "premium", granted_by="t", expires_at=later, now=now)[1] == "updated"
    assert db.audit_log.count_documents({"action": "role.update"}) == 1
    after_expiry = later + datetime.timedelta(seconds=1)
    assert grant(db, "v1", "premium", granted_by="t", now=after_expiry)[1] == "created"
    rows = list(db.role_assignments.find({"user_id": "v1"}))
    assert len(rows) == 2 and sum(1 for r in rows if r.get("active")) == 1
    assert any(r.get("revoked_by") == "system:expired" for r in rows)


def test_unknown_role_and_billing_rules(db, verified):
    with pytest.raises(UnknownRole):
        grant(db, "v1", "ghost", granted_by="t")
    with pytest.raises(NotAllowed):
        grant(db, "v1", "admin", granted_by="billing", source="billing")
    with pytest.raises(NotAllowed):
        grant(db, "v1", "free", granted_by="billing", source="billing")         # not assignable_by_billing
    assert grant(db, "v1", "premium", granted_by="billing", source="billing")[1] == "created"


def test_revoke_and_last_admin_rule(db, verified):
    insert_user(db, user_id="v2", email="second@example.com", email_verified=True)
    grant(db, "v1", "admin", granted_by="t")
    with pytest.raises(LastAdmin):
        revoke(db, "v1", "admin", revoked_by="t")
    grant(db, "v2", "admin", granted_by="t")
    assert revoke(db, "v1", "admin", revoked_by="t", note="left") == "revoked"
    assert revoke(db, "v1", "admin", revoked_by="t") == "not_assigned"
    row = db.role_assignments.find_one({"user_id": "v1"})
    assert "active" not in row and row["revoked_by"] == "t"
    assert db.audit_log.find_one({"action": "role.revoke"})["after"]["note"] == "left"
    assert revoke(db, "v2", "admin", revoked_by="t", force=True) == "revoked"
    assert db.audit_log.count_documents({"action": "role.revoke.break_glass"}) == 1
    assert compute(db, "v2")[0].assigned == ()


def test_expired_admin_does_not_count_as_active(db, verified):
    insert_user(db, user_id="v2", email="second@example.com", email_verified=True)
    now = utcnow()
    grant(db, "v1", "admin", granted_by="t", now=now)
    grant(db, "v2", "admin", granted_by="t", now=now, expires_at=now + datetime.timedelta(minutes=1))
    with pytest.raises(LastAdmin):
        revoke(db, "v1", "admin", revoked_by="t", now=now + datetime.timedelta(minutes=2))


def test_cli_grant(db, verified):
    code, out, _ = run(grant_role.main, "--email", " Founder@Example.com ", "--role", "admin", "--note", "initial",
                       db=db)
    assert code == 0 and out == ["Granted admin to user v1."]
    row = db.role_assignments.find_one({"user_id": "v1"})
    assert row["source"] == "manual" and re.match(r"^cli:.+@.+$", row["granted_by"]) and row["note"] == "initial"
    code, out, _ = run(grant_role.main, "--email", "founder@example.com", "--role", "admin", "--note", "x", db=db)
    assert code == 0 and "nothing changed" in out[0]
    code, out, _ = run(grant_role.main, "--email", "founder@example.com", "--role", "premium", "--note", "x",
                       "--expires", "2099-01-31", db=db)
    assert code == 0 and "until 2099-01-31" in out[0]


def test_cli_grant_refusals(db, verified):
    insert_user(db, user_id="n1", email="new@example.com", email_verified=False)
    assert run(grant_role.main, "--email", "nobody@example.com", "--role", "admin", "--note", "x", db=db)[0] == 1
    code, _, err = run(grant_role.main, "--email", "new@example.com", "--role", "admin", "--note", "x", db=db)
    assert code == 1 and "verified" in err[0]
    code, _, err = run(grant_role.main, "--email", "founder@example.com", "--role", "ghost", "--note", "x", db=db)
    assert code == 1 and "doesn't exist" in err[0]
    with pytest.raises(SystemExit):
        grant_role.main(["--email", "founder@example.com", "--role", "admin"], db=db)   # --note is required
    assert db.role_assignments.count_documents({}) == 0


def test_cli_revoke(db, verified):
    run(grant_role.main, "--email", "founder@example.com", "--role", "admin", "--note", "x", db=db)
    code, _, err = run(revoke_role.main, "--email", "founder@example.com", "--role", "admin", "--note", "x", db=db)
    assert code == 1 and "last active admin" in err[0]
    code, out, _ = run(revoke_role.main, "--email", "founder@example.com", "--role", "admin", "--note", "x",
                       "--force-break-glass", db=db)
    assert code == 0 and out == ["Revoked admin from user v1."]
    code, out, _ = run(revoke_role.main, "--email", "founder@example.com", "--role", "admin", "--note", "x", db=db)
    assert code == 0 and "nothing changed" in out[0]


def test_only_the_assignments_module_writes_role_assignments():
    """No API, env var or sign-up path creates an admin: role_assignments are written in one module only."""
    writers = set()
    for path in SRC.rglob("*.py"):
        text = path.read_text()
        if re.search(r"role_assignments\.(insert|update|replace|find_one_and|bulk_write|delete)", text):
            writers.add(path.relative_to(SRC).as_posix())
    assert writers == {"rbac/assignments.py", "migrations/versions/0073_two_plans.py"}      # 0073: advanced → premium only
    callers = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
               if re.search(r"from rbac\.assignments import [^\n]*\bgrant\b|assignments\.grant\(", p.read_text())}
    # The admin API (I-07.10) grants too, but only to a caller who already holds admin.access: never the first admin.
    # Billing (plan 10) grants with source="billing", which grant() limits to assignable_by_billing, non-staff roles.
    assert callers <= {"scripts/grant_role.py", "rbac/admin_controller.py", "billing/service.py"}, callers
    admin_api = (SRC / "rbac/admin_controller.py").read_text()
    grant_route = admin_api[admin_api.index('def grant_user_role'):]
    assert admin_api.rfind("@admin_required()", 0, admin_api.index("def grant_user_role")) > \
        admin_api.rfind("@bp.route", 0, admin_api.index("def grant_user_role")) and grant_route


# The one deliberate exception: SF-043 redacts email addresses that older entries stored (privacy over immutability).
AUDIT_WRITE_EXCEPTIONS = {"0061_redact_audit_emails.py"}


def test_audit_log_is_never_updated_or_deleted():
    for path in SRC.rglob("*.py"):
        if path.name in AUDIT_WRITE_EXCEPTIONS:
            continue
        assert not re.search(r"audit_log\"?\]?\.(update|replace|delete|find_one_and|drop)", path.read_text()), path
    assert assignments.audit.COLLECTION == "audit_log"
