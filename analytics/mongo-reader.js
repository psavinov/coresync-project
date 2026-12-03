// I-14.16: read-only MongoDB user for Metabase (`--profile analytics`). It can read only the pseudonymous analytics
// collections, never users, values, goals or anything else personal:
//   events         raw product events (actor ids are salted hashes, I-14.05)
//   metrics_daily  the daily aggregates (I-14.06)
// Run by the `metabase-mongo-user` one-off service as root on every `up`; idempotent (password and role reset).
const name = process.env.MONGO_ANALYTICS_USERNAME || "coresync_analytics";
const password = process.env.MONGO_ANALYTICS_PASSWORD;
const database = process.env.DATABASE_NAME || "coresync";
if (!password) throw new Error("MONGO_ANALYTICS_PASSWORD is not set");

const COLLECTIONS = ["events", "metrics_daily"];
const READ = ["find", "listIndexes", "collStats"];
const role = "coresyncAnalyticsRead";
const privileges = [
  { resource: { db: database, collection: "" }, actions: ["listCollections"] },
  ...COLLECTIONS.map((collection) => ({ resource: { db: database, collection }, actions: READ })),
];

const admin = db.getSiblingDB("admin");
if (admin.getRole(role)) admin.updateRole(role, { privileges, roles: [] });
else admin.createRole({ role, privileges, roles: [] });

const roles = [{ role, db: "admin" }];
if (admin.getUser(name)) admin.updateUser(name, { pwd: password, roles });
else admin.createUser({ user: name, pwd: password, roles });
print(`MongoDB user ${name}: read-only on ${database}.{${COLLECTIONS.join(", ")}}`);
