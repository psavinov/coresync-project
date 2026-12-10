// OB-05: the monitoring-only MongoDB user for mongodb_exporter. Built-in `clusterMonitor` role: server status,
// replica-set and database stats; no read access to application data (find on any collection is refused).
// Runs on a fresh volume (mongo image entrypoint, as root) and from scripts/mongo_enable_auth.sh for an older volume.
// Idempotent: an existing user gets its password and role reset. The password comes from MONGO_MONITOR_PASSWORD.
const name = process.env.MONGO_MONITOR_USERNAME || "coresync_monitor";
const password = process.env.MONGO_MONITOR_PASSWORD;
if (!password) throw new Error("MONGO_MONITOR_PASSWORD is not set");

const admin = db.getSiblingDB("admin");
const roles = [{ role: "clusterMonitor", db: "admin" }];
if (admin.getUser(name)) {
  admin.updateUser(name, { pwd: password, roles });
  print(`updated MongoDB user ${name} (clusterMonitor)`);
} else {
  admin.createUser({ user: name, pwd: password, roles });
  print(`created MongoDB user ${name} (clusterMonitor)`);
}
