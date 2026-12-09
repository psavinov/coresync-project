"""Backup encryption and pruning for scripts/backup.sh and scripts/restore.sh (SF-023, SF-036).

    python -m scripts.backup_tool encrypt  < dump > file.gcm      # BACKUP_PASSPHRASE from the environment
    python -m scripts.backup_tool verify   < file.gcm             # exit 1 unless the whole file is authentic
    python -m scripts.backup_tool decrypt  < file.gcm > dump
    python -m scripts.backup_tool prune <dir> [--keep-days 35] [--keep-monthly-days 365] [--dry-run]

**Format (v1).** Authenticated, streaming encryption (AES-256-GCM in 1 MiB chunks, the STREAM construction):

    header  = b"CSBKGCM1" | iterations (4 bytes, big endian) | salt (16) | nonce prefix (7)
    chunk i = AES-GCM(key, nonce = prefix | i (4 bytes BE) | last (1 byte: 1 on the final chunk, else 0),
                      plaintext chunk, aad = header)

The key is PBKDF2-HMAC-SHA256(BACKUP_PASSPHRASE, salt, iterations). Every chunk is checked before its bytes are
written; a changed, reordered, swapped or truncated file fails (the final chunk is marked, and a file without it is
refused). The passphrase is read from the environment, never from the command line.

**Pruning.** Backups (`coresync-<db>-<YYYYmmddTHHMMSSZ>.*`, every file of one run together) younger than
`--keep-days` are kept; older ones keep the first backup of each calendar month until `--keep-monthly-days`; the
rest is deleted. Nothing may be kept 400 days or more: the deletion ledger forgets erased accounts after 400 days
(migration 0025), so an older dump could bring them back.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import struct
import sys
from pathlib import Path

MAGIC = b"CSBKGCM1"
SALT, PREFIX, TAG = 16, 7, 16
CHUNK = 1 << 20
DEFAULT_ITERATIONS = 600_000
LEDGER_TTL_DAYS = 400
NAME_RE = re.compile(r"^coresync-.+-(\d{8}T\d{6}Z)\.(archive\.gz\.(gcm|enc)(\.sha256)?|ledger\.json)$")


class BackupError(Exception):
    pass


def _key(passphrase, salt, iterations):
    if not passphrase:
        raise BackupError("set BACKUP_PASSPHRASE (from the secret store)")
    return hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, iterations, 32)


def _nonce(prefix, index, last):
    if index >= 2 ** 32:
        raise BackupError("backup too large for one stream")
    return prefix + struct.pack(">I", index) + (b"\x01" if last else b"\x00")


def encrypt(src, dst, passphrase, iterations=DEFAULT_ITERATIONS):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt, prefix = os.urandom(SALT), os.urandom(PREFIX)
    header = MAGIC + struct.pack(">I", iterations) + salt + prefix
    aead = AESGCM(_key(passphrase, salt, iterations))
    dst.write(header)
    index, chunk = 0, src.read(CHUNK)
    while True:
        following = src.read(CHUNK) if len(chunk) == CHUNK else b""
        last = not following
        dst.write(aead.encrypt(_nonce(prefix, index, last), chunk, header))
        if last:
            return index + 1
        index, chunk = index + 1, following


def decrypt(src, dst, passphrase):
    """Write the plaintext to `dst` (None = only check). Raises BackupError on any tampering or truncation."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    header = src.read(len(MAGIC) + 4 + SALT + PREFIX)
    if len(header) < len(MAGIC) + 4 + SALT + PREFIX or not header.startswith(MAGIC):
        raise BackupError("not a CoreSync GCM backup (wrong format or a legacy .enc file)")
    iterations = struct.unpack(">I", header[len(MAGIC):len(MAGIC) + 4])[0]
    if not 100_000 <= iterations <= 10_000_000:          # a forged header can't make the restore spin for hours
        raise BackupError("backup header has an implausible PBKDF2 iteration count")
    salt = header[len(MAGIC) + 4:len(MAGIC) + 4 + SALT]
    prefix = header[-PREFIX:]
    aead = AESGCM(_key(passphrase, salt, iterations))
    index, record = 0, src.read(CHUNK + TAG)
    while True:
        if len(record) < TAG:
            raise BackupError("backup is truncated")
        following = src.read(CHUNK + TAG) if len(record) == CHUNK + TAG else b""
        last = not following
        try:
            plain = aead.decrypt(_nonce(prefix, index, last), record, header)
        except InvalidTag:
            raise BackupError("backup failed authentication: wrong passphrase, or the file was changed or truncated") \
                from None
        if dst is not None:
            dst.write(plain)
        if last:
            return index + 1
        index, record = index + 1, following


def prune(directory, keep_days=35, keep_monthly_days=365, now=None, dry_run=False, out=print):
    """Delete expired backup runs in `directory`. Returns the deleted file names."""
    if not 0 < keep_days <= keep_monthly_days < LEDGER_TTL_DAYS:
        raise BackupError(f"need 0 < keep-days <= keep-monthly-days < {LEDGER_TTL_DAYS} (deletion-ledger TTL)")
    now = now or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    runs = {}
    for path in Path(directory).iterdir():
        match = NAME_RE.match(path.name)
        if match and path.is_file():
            runs.setdefault(dt.datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ"), []).append(path)
    first_of_month = {}
    for stamp in sorted(runs):
        first_of_month.setdefault((stamp.year, stamp.month), stamp)
    deleted = []
    for stamp, paths in sorted(runs.items()):
        age = now - stamp
        keep = age < dt.timedelta(days=keep_days) or (
            age < dt.timedelta(days=keep_monthly_days) and first_of_month[(stamp.year, stamp.month)] == stamp)
        if keep:
            continue
        for path in sorted(paths):
            if not dry_run:
                path.unlink()
            deleted.append(path.name)
            out(f"{'would delete' if dry_run else 'deleted'} {path.name}")
    return deleted


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m scripts.backup_tool", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    enc = sub.add_parser("encrypt")
    enc.add_argument("--iterations", type=int, default=int(os.environ.get("BACKUP_PBKDF2_ITER") or DEFAULT_ITERATIONS))
    sub.add_parser("decrypt")
    sub.add_parser("verify")
    pr = sub.add_parser("prune")
    pr.add_argument("directory")
    pr.add_argument("--keep-days", type=int, default=int(os.environ.get("BACKUP_KEEP_DAYS") or 35))
    pr.add_argument("--keep-monthly-days", type=int, default=int(os.environ.get("BACKUP_KEEP_MONTHLY_DAYS") or 365))
    pr.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    passphrase = os.environ.get("BACKUP_PASSPHRASE", "")
    try:
        if args.command == "encrypt":
            encrypt(sys.stdin.buffer, sys.stdout.buffer, passphrase, args.iterations)
        elif args.command == "decrypt":
            decrypt(sys.stdin.buffer, sys.stdout.buffer, passphrase)
        elif args.command == "verify":
            chunks = decrypt(sys.stdin.buffer, None, passphrase)
            print(f"backup ok ({chunks} chunk(s))", file=sys.stderr)
        else:
            prune(args.directory, args.keep_days, args.keep_monthly_days, dry_run=args.dry_run)
    except BackupError as exc:
        print(f"backup_tool: {exc}", file=sys.stderr)
        return 1
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
