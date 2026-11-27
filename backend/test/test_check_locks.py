"""Hashed lockfile check (I-12.16)."""
import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_locks.py"
spec = importlib.util.spec_from_file_location("check_locks", SCRIPT)
check_locks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_locks)


def write(tmp_path, name, text):
    (tmp_path / name).write_text(text)


def test_the_repo_lockfiles_match_their_pins():
    assert check_locks.problems(SCRIPT.parents[1]) == []


def test_drift_missing_lock_and_missing_hashes_are_reported(tmp_path, capsys):
    write(tmp_path, "requirements.txt", "Flask==3.1.3\npydantic[email]==2.1  # comment\n")
    write(tmp_path, "requirements.lock", "flask==3.1.2 \\\n    --hash=sha256:abc\npydantic==2.1 \\\n    --hash=sha256:def\n")
    write(tmp_path, "requirements-dev.txt", "-r requirements.txt\npytest==9.2.0\n")
    found = check_locks.problems(tmp_path)
    assert found == ["requirements.txt: flask==3.1.3 but requirements.lock has 3.1.2", "requirements-dev.lock is missing"]
    write(tmp_path, "requirements-dev.lock", "pytest==9.2.0\n")
    assert check_locks.problems(tmp_path)[-1] == "requirements-dev.lock has no hashes"
    assert check_locks.main(str(tmp_path)) == 1
    assert "make lock" in capsys.readouterr().out
