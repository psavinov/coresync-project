"""Backup freshness for Prometheus (OB-09): scripts/backup.sh writes textfile metrics for node_exporter.

A fake `mongodump` / `mongoexport` on PATH stands in for MongoDB; the real encryption tool runs.
"""
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "scripts" / "backup.sh"


def shim(directory, name, body):
    path = directory / name
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def run_backup(tmp_path, dump_ok=True):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    shim(bin_dir, "mongodump", 'echo "some dump bytes"' if dump_ok else "echo boom >&2; exit 3")
    shim(bin_dir, "mongoexport", 'for a in "$@"; do case "$a" in --out=*) echo "{}" > "${a#--out=}";; esac; done')
    textfile = tmp_path / "textfile"
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "BACKUP_PASSPHRASE": "p" * 24,
           "BACKUP_DIR": str(tmp_path / "backups"), "DATABASE_NAME": "t", "NODE_TEXTFILE_DIR": str(textfile),
           "CORESYNC_PYTHON": sys.executable}
    result = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=120)
    return result, textfile


def metrics_in(directory, name):
    path = directory / f"{name}.prom"
    return path.read_text() if path.exists() else None


@pytest.mark.skipif(sys.platform == "win32", reason="bash script")
def test_successful_backup_writes_last_success_and_size(tmp_path):
    result, textfile = run_backup(tmp_path)
    assert result.returncode == 0, result.stderr
    text = metrics_in(textfile, "coresync_backup_success")
    assert "coresync_backup_last_success_timestamp_seconds " in text and "coresync_backup_size_bytes " in text
    assert metrics_in(textfile, "coresync_backup_failure") is None
    assert not [p for p in textfile.iterdir() if p.name.startswith(".")]           # temp files are renamed away


@pytest.mark.skipif(sys.platform == "win32", reason="bash script")
def test_failed_backup_keeps_last_success_and_sets_last_failure(tmp_path):
    ok, textfile = run_backup(tmp_path)
    assert ok.returncode == 0, ok.stderr
    before = metrics_in(textfile, "coresync_backup_success")
    failed, _ = run_backup(tmp_path, dump_ok=False)
    assert failed.returncode != 0
    assert metrics_in(textfile, "coresync_backup_success") == before                # untouched
    assert "coresync_backup_last_failure_timestamp_seconds " in metrics_in(textfile, "coresync_backup_failure")


@pytest.mark.skipif(sys.platform == "win32", reason="bash script")
def test_without_a_textfile_directory_nothing_changes(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    shim(bin_dir, "mongodump", 'echo "some dump bytes"')
    shim(bin_dir, "mongoexport", 'for a in "$@"; do case "$a" in --out=*) echo "{}" > "${a#--out=}";; esac; done')
    env = {k: v for k, v in os.environ.items() if k != "NODE_TEXTFILE_DIR"}
    env.update(PATH=f"{bin_dir}:{os.environ['PATH']}", BACKUP_PASSPHRASE="p" * 24, BACKUP_DIR=str(tmp_path / "b"),
               DATABASE_NAME="t", CORESYNC_PYTHON=sys.executable)
    assert subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, timeout=120).returncode == 0
    assert not (tmp_path / "textfile").exists()


def test_restore_script_writes_drill_metrics():
    text = (ROOT / "scripts" / "restore.sh").read_text()
    assert "coresync_restore_drill_last_success_timestamp_seconds" in text
    assert "coresync_restore_drill_last_failure_timestamp_seconds" in text
