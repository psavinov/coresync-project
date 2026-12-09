"""Backup encryption and pruning (SF-023 authenticated encryption, SF-036 backups never outlive the ledger)."""
import datetime as dt
import io
import os

import pytest

from scripts import backup_tool as bt

PASS = "correct horse battery staple 0123456789"


@pytest.fixture(autouse=True)
def small_chunks(monkeypatch):
    monkeypatch.setattr(bt, "CHUNK", 64)        # many chunks from a small payload


def sealed(data, iterations=100_000):
    out = io.BytesIO()
    bt.encrypt(io.BytesIO(data), out, PASS, iterations)
    return out.getvalue()


def opened(blob, passphrase=PASS):
    out = io.BytesIO()
    bt.decrypt(io.BytesIO(blob), out, passphrase)
    return out.getvalue()


@pytest.mark.parametrize("size", [0, 1, 63, 64, 65, 128, 1000])
def test_round_trip(size):
    data = os.urandom(size)
    blob = sealed(data)
    assert blob.startswith(bt.MAGIC) and (size < 16 or data not in blob)
    assert opened(blob) == data


def test_wrong_passphrase_is_refused():
    with pytest.raises(bt.BackupError, match="authentication"):
        opened(sealed(b"x" * 200), "another passphrase 0123456789")


HEADER = len(bt.MAGIC) + 4 + bt.SALT + bt.PREFIX
RECORD = 64 + bt.TAG


@pytest.mark.parametrize("tamper", [
    lambda b: b[:HEADER + 10] + bytes([b[HEADER + 10] ^ 1]) + b[HEADER + 11:],          # one bit flipped
    lambda b: b[:HEADER + RECORD],                                                          # cut at a chunk boundary
    lambda b: b[:-5],                                                                       # cut inside the last chunk
    lambda b: b[:HEADER] + b[HEADER + RECORD:HEADER + 2 * RECORD] + b[HEADER:HEADER + RECORD] + b[HEADER + 2 * RECORD:],
    lambda b: b[:len(bt.MAGIC) + 4] + bytes(bt.SALT) + b[len(bt.MAGIC) + 4 + bt.SALT:],    # salt replaced
    lambda b: b + b"\x00" * 20,                                                             # bytes appended
])
def test_changed_reordered_or_truncated_backups_are_refused(tamper):
    blob = sealed(os.urandom(300))
    with pytest.raises(bt.BackupError):
        bt.decrypt(io.BytesIO(tamper(blob)), None, PASS)


def test_legacy_or_foreign_files_and_absurd_headers_are_refused():
    with pytest.raises(bt.BackupError, match="not a CoreSync"):
        bt.decrypt(io.BytesIO(b"Salted__" + os.urandom(64)), None, PASS)        # openssl enc output
    forged = bt.MAGIC + (2 ** 31).to_bytes(4, "big") + sealed(b"x")[len(bt.MAGIC) + 4:]
    with pytest.raises(bt.BackupError, match="iteration"):
        bt.decrypt(io.BytesIO(forged), None, PASS)


def test_cli_reads_the_passphrase_from_the_environment(monkeypatch, capsys):
    monkeypatch.delenv("BACKUP_PASSPHRASE", raising=False)
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(sealed(b"abc"))))
    assert bt.main(["verify"]) == 1 and "BACKUP_PASSPHRASE" in capsys.readouterr().err


# --- pruning (SF-036) ---------------------------------------------------------------------------------------------

NOW = dt.datetime(2026, 12, 9, 3, 0)


def run(directory, when, ext=".archive.gz.gcm"):
    stamp = when.strftime("%Y%m%dT%H%M%SZ")
    for suffix in (ext, ".ledger.json"):
        (directory / f"coresync-noname_1-{stamp}{suffix}").write_text("x")
    return stamp


def test_prune_keeps_recent_dailies_and_monthlies_under_the_ledger_ttl(tmp_path):
    daily = [run(tmp_path, NOW - dt.timedelta(days=d)) for d in range(0, 60)]
    old_first = run(tmp_path, dt.datetime(2026, 1, 1, 2))
    old_second = run(tmp_path, dt.datetime(2026, 1, 2, 2))
    ancient = run(tmp_path, dt.datetime(2025, 10, 1, 2))                   # > 365 days
    legacy = run(tmp_path, dt.datetime(2025, 11, 1, 2), ext=".archive.gz.enc")
    (tmp_path / "notes.txt").write_text("not ours")

    deleted = bt.prune(tmp_path, now=NOW, out=lambda *_: None)
    left = {p.name for p in tmp_path.iterdir()}
    stamps = {name.split("-")[-1].split(".")[0] for name in left if name.startswith("coresync-")}
    assert set(daily[:35]) <= stamps                                      # every run of the last 35 days
    assert old_first in stamps and old_second not in stamps               # first of the month only
    assert ancient not in stamps and legacy not in stamps                 # older than a year
    assert "notes.txt" in left
    assert all(name.endswith((".gcm", ".enc", ".json")) for name in deleted)
    assert all((NOW - dt.datetime.strptime(s, "%Y%m%dT%H%M%SZ")).days < bt.LEDGER_TTL_DAYS for s in stamps)


def test_prune_dry_run_and_limits(tmp_path):
    run(tmp_path, NOW - dt.timedelta(days=500))
    assert len(bt.prune(tmp_path, now=NOW, dry_run=True, out=lambda *_: None)) == 2
    assert len(list(tmp_path.iterdir())) == 2
    with pytest.raises(bt.BackupError, match="400"):
        bt.prune(tmp_path, keep_days=35, keep_monthly_days=400, now=NOW)
