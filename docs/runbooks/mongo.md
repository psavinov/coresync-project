# MongoDB

Alerts: `MongoDown`, `MongoReplicationLag`, `MongoPoolWaitHigh`, `ExporterDown` (the business exporter reads Mongo). Slow commands: [index-failure.md](index-failure.md). Shorthand (`C`, `mongo`): [README](README.md).

1. **Down:** `$C ps mongo`, `$C logs --since 15m mongo`. Restart: `$C restart mongo`. A full disk is the usual cause (`df -h`, alerts `DiskSpaceCritical`, `DiskSpaceLow`, `DiskFillingUp`). If data is damaged, restore: [backup-restore.md](backup-restore.md).
2. **Pool wait high:** the app waits for connections. `mongo 'db.currentOp({secs_running: {$gt: 5}})'` shows long operations; kill the offender with `db.killOp(<opid>)`; then look for a missing index.
3. **Replication lag** (replica set only): `mongo 'rs.printSecondaryReplicationInfo()'`; check network and disk of the secondary.
4. **Exporter down:** `$C logs metrics-exporter`. The exporter's user may read only aggregates and views; an authentication error means `mongo/initdb/30-metrics-user.js` was not re-run.
