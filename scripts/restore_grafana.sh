#!/usr/bin/env bash
# Restore Grafana's SQLite (users, teams, preferences) from a backup.sh run (OB-19). Dashboards and data sources come
# from git and need no restore; run monitoring/grafana/bootstrap.py apply afterwards if teams changed since.
#
#   docker compose … stop grafana
#   BACKUP_PASSPHRASE=… GRAFANA_VOLUME=coresync_grafana-data scripts/restore_grafana.sh backups/coresync-grafana-….archive.gz.gcm
#   docker compose … start grafana
#
# Steps: authenticate the whole file (AES-GCM), decrypt and gunzip, `PRAGMA integrity_check`, refuse while a running
# container uses the volume, then replace grafana.db (and drop stale -wal/-shm files) as Grafana's user.
set -euo pipefail

file="${1:?usage: scripts/restore_grafana.sh <coresync-grafana-….archive.gz.gcm>}"
: "${BACKUP_PASSPHRASE:?set BACKUP_PASSPHRASE (from the secret store)}"
: "${GRAFANA_VOLUME:?set GRAFANA_VOLUME (docker volume ls | grep grafana-data)}"
export BACKUP_PASSPHRASE
root="$(cd "$(dirname "$0")/.." && pwd)"
python="${CORESYNC_PYTHON:-$root/backend/.venv/bin/python}"
image="${GRAFANA_BACKUP_IMAGE:-coresync-api:${IMAGE_TAG:-latest}}"
tool() { (cd "$root/backend/src" && "$python" -m scripts.backup_tool "$@"); }
case "$(basename "$file")" in coresync-grafana-*.archive.gz.gcm) ;; *) echo "Not a Grafana backup: $file" >&2; exit 1 ;; esac

if [ -n "$(docker ps -q --filter "volume=$GRAFANA_VOLUME")" ]; then
  echo "A running container uses $GRAFANA_VOLUME: stop Grafana first (docker compose … stop grafana)." >&2
  exit 1
fi

tool verify < "$file"
# The plain database only ever exists inside the throwaway container (stdin → /tmp), never on the host's disk.
tool decrypt < "$file" | gunzip | docker run -i --rm --network none --user 472:0 -v "$GRAFANA_VOLUME:/v" \
  --entrypoint python "$image" -c '
import os, shutil, sqlite3, sys
with open("/tmp/grafana.db", "wb") as out:
    shutil.copyfileobj(sys.stdin.buffer, out)
check = sqlite3.connect("/tmp/grafana.db").execute("PRAGMA integrity_check").fetchone()[0]
if check != "ok":
    raise SystemExit(f"integrity check failed: {check}")
for suffix in ("-wal", "-shm"):
    if os.path.exists("/v/grafana.db" + suffix):
        os.remove("/v/grafana.db" + suffix)
shutil.copyfile("/tmp/grafana.db", "/v/grafana.db.restore")
os.replace("/v/grafana.db.restore", "/v/grafana.db")
users = sqlite3.connect("/v/grafana.db").execute("SELECT count(*) FROM user").fetchone()[0]
print(f"restored grafana.db ({users} users)")'
