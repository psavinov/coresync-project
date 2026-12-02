// B-028: the API's own MongoDB user, least privilege: readWrite on the application database only (indexes and the
// same-db collection rename in migration 0015 are covered by readWrite). Runs automatically on a fresh volume (the
// mongo image executes /docker-entrypoint-initdb.d as the root user) and from scripts/mongo_enable_auth.sh for a
// volume created before B-028. Idempotent: an existing user gets its password and roles reset.
const name = process.env.MONGO_APP_USERNAME || "coresync";
const password = process.env.MONGO_APP_PASSWORD;
const database = process.env.DATABASE_NAME || "coresync";
if (!password) throw new Error("MONGO_APP_PASSWORD is not set");

const admin = db.getSiblingDB("admin");
const roles = [{ role: "readWrite", db: database }];
if (admin.getUser(name)) {
  admin.updateUser(name, { pwd: password, roles });
  print(`updated MongoDB user ${name} (readWrite on ${database})`);
} else {
  admin.createUser({ user: name, pwd: password, roles });
  print(`created MongoDB user ${name} (readWrite on ${database})`);
}
