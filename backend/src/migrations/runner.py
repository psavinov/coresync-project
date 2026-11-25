"""Migration discovery, lock and runner (plans/11 I-12.06)."""
import datetime
import importlib
import logging
import os
import re
import socket
import time
import uuid
from dataclasses import dataclass

from pymongo.errors import DuplicateKeyError

log = logging.getLogger(__name__)

VERSIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "versions")
VERSIONS_PACKAGE = "migrations.versions"
NAME_RE = re.compile(r"^(\d{4})_[a-z0-9_]+$")
APPLIED = "schema_migrations"
LOCKS = "migration_locks"
LOCK_ID = "migrations"


@dataclass(frozen=True)
class Migration:
    version: str      # "0001_initial_indexes"
    module: object

    def up(self, db):
        self.module.up(db)

    def down(self, db):
        down = getattr(self.module, "down", None)
        if down is None:
            raise RuntimeError(f"Migration {self.version} has no down().")
        down(db)


def discover(versions_dir=VERSIONS_DIR, package=VERSIONS_PACKAGE):
    """All migrations sorted by number; numbers must be unique."""
    found, numbers = [], set()
    for filename in sorted(os.listdir(versions_dir)):
        name, ext = os.path.splitext(filename)
        if ext != ".py" or name.startswith("_"):
            continue
        match = NAME_RE.match(name)
        if not match:
            raise RuntimeError(f"Bad migration file name {filename!r} (expected NNNN_description.py).")
        if match.group(1) in numbers:
            raise RuntimeError(f"Duplicate migration number {match.group(1)}.")
        numbers.add(match.group(1))
        module = importlib.import_module(f"{package}.{name}")
        if not callable(getattr(module, "up", None)):
            raise RuntimeError(f"Migration {name} has no up(db).")
        found.append(Migration(name, module))
    return found


def applied_versions(db):
    return {doc["_id"] for doc in db[APPLIED].find({}, {"_id": 1})}


def pending_migrations(db, migrations=None):
    migrations = discover() if migrations is None else migrations
    done = applied_versions(db)
    return [m for m in migrations if m.version not in done]


class MigrationLock:
    """A lease document: only one runner migrates; a crashed runner's lease expires."""

    def __init__(self, db, ttl_seconds=600, clock=None):
        self.db = db
        self.ttl = datetime.timedelta(seconds=ttl_seconds)
        self.owner = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:6]}"
        self._now = clock or (lambda: datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))

    def acquire(self):
        now = self._now()
        try:
            self.db[LOCKS].insert_one({"_id": LOCK_ID, "owner": self.owner, "expires_at": now + self.ttl})
            return True
        except DuplicateKeyError:
            taken = self.db[LOCKS].find_one_and_update(
                {"_id": LOCK_ID, "expires_at": {"$lt": now}},
                {"$set": {"owner": self.owner, "expires_at": now + self.ttl}})
            return taken is not None

    def release(self):
        self.db[LOCKS].delete_one({"_id": LOCK_ID, "owner": self.owner})


class MigrationRunner:
    def __init__(self, db, migrations=None, lock_ttl_seconds=600, wait_seconds=300, poll_seconds=2):
        self.db = db
        self.migrations = discover() if migrations is None else migrations
        self.lock = MigrationLock(db, lock_ttl_seconds)
        self.wait_seconds = wait_seconds
        self.poll_seconds = poll_seconds

    def status(self):
        done = applied_versions(self.db)
        return [(m.version, m.version in done) for m in self.migrations]

    def upgrade(self, target=None):
        """Apply pending migrations in order (up to `target` inclusive). Returns versions applied."""
        deadline = time.monotonic() + self.wait_seconds
        while not self.lock.acquire():
            if time.monotonic() >= deadline:
                raise TimeoutError("Another runner holds the migration lock.")
            log.info("Waiting for the migration lock...")
            time.sleep(self.poll_seconds)
        try:
            applied = []
            for migration in pending_migrations(self.db, self.migrations):
                started = time.monotonic()
                log.info("Applying %s", migration.version)
                migration.up(self.db)
                self.db[APPLIED].insert_one({
                    "_id": migration.version,
                    "applied_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
                    "duration_ms": int((time.monotonic() - started) * 1000),
                })
                applied.append(migration.version)
                if target and migration.version == target:
                    break
            return applied
        finally:
            self.lock.release()

    def downgrade(self, version):
        """Revert one applied migration (development use)."""
        migration = next((m for m in self.migrations if m.version == version), None)
        if migration is None or version not in applied_versions(self.db):
            raise RuntimeError(f"{version} is not an applied migration.")
        if not self.lock.acquire():
            raise TimeoutError("Another runner holds the migration lock.")
        try:
            migration.down(self.db)
            self.db[APPLIED].delete_one({"_id": version})
        finally:
            self.lock.release()


def batched(collection, query, batch_size=500, projection=None):
    """Iterate a large collection in `_id` order, in batches, logging progress (for backfills)."""
    last_id, seen = None, 0
    while True:
        q = dict(query)
        if last_id is not None:
            q["_id"] = {"$gt": last_id}
        batch = list(collection.find(q, projection).sort("_id", 1).limit(batch_size))
        if not batch:
            return
        yield batch
        seen += len(batch)
        last_id = batch[-1]["_id"]
        log.info("%s: processed %s documents", collection.name, seen)
