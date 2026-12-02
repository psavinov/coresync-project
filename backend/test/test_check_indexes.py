"""`python -m db.check_indexes [--fix]` (I-12.20, docs/runbooks/index-failure.md)."""
from db import check_indexes


def run(db, *argv):
    lines = []
    code = check_indexes.main(list(argv), db=db, out=lines.append)
    return code, lines


def test_all_present_after_migrations(db):
    assert run(db) == (0, ["all expected indexes exist"])


def test_reports_and_fixes_a_dropped_index(db):
    db.action_logs.drop_index("uniq_action_occurrence")
    code, lines = run(db)
    assert code == 1 and lines == ["missing: action_logs {'action_id': 1, 'occurrence_date': 1} uniq_action_occurrence"]
    code, lines = run(db, "--fix")
    assert code == 0 and lines[-2:] == ["created; still missing: 0", "all expected indexes exist"]
    assert "uniq_action_occurrence" in db.action_logs.index_information()
