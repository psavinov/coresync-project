// OB-12: the business exporter's MongoDB user (metrics_exporter). It can read only aggregates and field-limited views:
//   metrics_daily            daily KPI aggregates (I-14.06)
//   plan_stats               the one aggregate document the hourly plan_stats job writes
//   metrics_view_*           views that keep only status / type / channel / dates: no _id, user id, e-mail, text,
//                            token or allowlist. A user with `find` on a view needs no access to its source collection.
// No access to users, values, goals, actions, check-ins, reports, events or anything else.
// Runs on a fresh volume (mongo image entrypoint, as root), from the `metrics-mongo-user` one-off service of the
// `monitoring` profile on every `up`, and from scripts/mongo_enable_auth.sh. Idempotent: role, views, password reset.
// The password comes from MONGO_METRICS_PASSWORD_FILE (a secret file) or MONGO_METRICS_PASSWORD; without either the
// script does nothing, so a stack without the exporter needs no extra secret.
const fs = require("fs");
const name = process.env.MONGO_METRICS_USERNAME || "coresync_metrics";
const role = process.env.MONGO_METRICS_ROLE || "coresyncMetricsRead";
const database = process.env.DATABASE_NAME || "coresync";
const passwordFile = process.env.MONGO_METRICS_PASSWORD_FILE;
const password = passwordFile ? fs.readFileSync(passwordFile, "utf8").trim() : process.env.MONGO_METRICS_PASSWORD;

const VIEWS = {
  metrics_view_moderation: ["abuse_reports", { status: 1, created_at: 1 }],
  metrics_view_support: ["support_tickets", { status: 1, type: 1, created_at: 1 }],
  metrics_view_outbox: ["deliveries", { channel: 1, status: 1, created_at: 1 }],
  metrics_view_sessions: ["sessions", { expires_at: 1 }],
  metrics_view_experiments: ["experiments", { status: 1 }],
  metrics_view_flags: ["flags", { enabled: 1 }],
};
// OB-13: plan 10 creates the field-limited view `metrics_view_billing` (plan, state, currency, mrr; no customer or invoice
// ids). The privilege is granted now so that the exporter's `billing` query returns nothing instead of an auth error.
const COLLECTIONS = ["metrics_daily", "plan_stats", ...Object.keys(VIEWS), "metrics_view_billing"];

if (!password) {
  print(`MONGO_METRICS_PASSWORD(_FILE) not set: MongoDB user ${name} not created`);
} else {
  const app = db.getSiblingDB(database);
  const existing = new Set(app.getCollectionInfos({}, { nameOnly: true }).map((c) => c.name));
  for (const [view, [source, fields]] of Object.entries(VIEWS)) {
    const pipeline = [{ $project: { _id: 0, ...fields } }];
    if (existing.has(view)) app.runCommand({ collMod: view, viewOn: source, pipeline });
    else app.createView(view, source, pipeline);
  }

  const privileges = COLLECTIONS.map((collection) => ({ resource: { db: database, collection }, actions: ["find"] }));
  const admin = db.getSiblingDB("admin");
  if (admin.getRole(role)) admin.updateRole(role, { privileges, roles: [] });
  else admin.createRole({ role, privileges, roles: [] });

  const roles = [{ role, db: "admin" }];
  if (admin.getUser(name)) admin.updateUser(name, { pwd: password, roles });
  else admin.createUser({ user: name, pwd: password, roles });
  print(`MongoDB user ${name}: find on ${database}.{${COLLECTIONS.join(", ")}}`);
}
