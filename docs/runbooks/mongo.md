# MongoDB

Alerts: `MongoDown`, `MongoReplicationLag`, `MongoPoolWaitHigh`, `ExporterDown` (the business exporter reads Mongo). Slow commands: [index-failure.md](index-failure.md). Shorthand (`C`, `mongo`): [README](README.md).

1. **Down:** `$C ps mongo`, `$C logs --since 15m mongo`. Restart: `$C restart mongo`. A full disk is the usual cause (`df -h`, alerts `DiskSpaceCritical`, `DiskSpaceLow`, `DiskFillingUp`). If data is damaged, restore: [backup-restore.md](backup-restore.md).
2. **Pool wait high:** the app waits for connections. `mongo 'db.currentOp({secs_running: {$gt: 5}})'` shows long operations; kill the offender with `db.killOp(<opid>)`; then look for a missing index.
3. **Replication lag** (replica set only): `mongo 'rs.printSecondaryReplicationInfo()'`; check network and disk of the secondary.
4. **Exporter down:** `$C logs metrics-exporter`. The exporter's user may read only aggregates and views; an authentication error means `mongo/initdb/30-metrics-user.js` was not re-run.

## Upgrade from MongoDB 7 to 9

MongoDB opens only data of the major version before it, so 9 refuses a volume last used by 7 ("Wrong mongod version",
exit 62). Go through 8.0 once per existing volume; a fresh volume needs nothing. Managed databases: do the same two
steps in the provider's console.

1. Back up: [backup-restore.md](backup-restore.md). There is no way back to 7 except restoring this into an empty volume.
2. `$C stop` (everything that uses Mongo, and Mongo itself).
3. Open the volume with 8.0, without network, and raise the compatibility version (`coresync_mongo-data` is the
   default project's volume, see `docker volume ls`):

   ```sh
   docker run -d --name mongo-upgrade --network none -v coresync_mongo-data:/data/db mongo:8.0
   until docker exec mongo-upgrade mongosh --quiet --eval 'db.adminCommand("ping").ok'; do sleep 1; done
   docker exec mongo-upgrade mongosh --quiet --eval 'db.adminCommand({setFeatureCompatibilityVersion: "8.0", confirm: true})'
   docker stop -t 60 mongo-upgrade && docker rm mongo-upgrade
   ```
4. Start the new version: `$C up -d --wait mongo`, then the rest of the stack. Check `/health/ready` and the app.
5. When it runs well: `mongo 'db.adminCommand({setFeatureCompatibilityVersion: "9.0", confirm: true})'`.

E2E stack: `npm run e2e:reset` starts it empty.
