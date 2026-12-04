"""End-to-end API smoke flow against a running local API (docs/local-development.md).

    backend/.venv/bin/python scripts/smoke_api.py              # BASE=http://localhost:8000 by default

Signs up a throwaway user (solving the ALTCHA proof of work like the browser widget), creates a value, goal and
action, checks in, reads the report, saves a review snapshot, sets the morning summary, reorders, refreshes the
session from the cookie, reads the inbox and deletes the account again. Exits 1 on the first failure.
"""
import base64, hashlib, json, os, time, urllib.request, urllib.error, http.cookiejar, datetime as dt
B = os.environ.get("BASE", "http://localhost:8000")
jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
def call(method, path, body=None, token=None):
    req = urllib.request.Request(B + "/api/v1" + path, method=method,   # I-15.01 data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "X-CoreSync-Client": "web", "X-Timezone": "Europe/Madrid",
                 **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with op.open(req) as r: return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"null")
def check(name, st, body, ok=(200, 201)):
    print(f"{'ok ' if st in ok else 'FAIL'} {name}: {st}" + ("" if st in ok else f" {json.dumps(body)[:300]}"))
    if st not in ok: raise SystemExit(1)
st, ch = call("GET", "/auth/challenge"); check("challenge", st, ch)
n = next(i for i in range(ch["maxnumber"] + 1) if hashlib.sha256(f"{ch['salt']}{i}".encode()).hexdigest() == ch["challenge"])
payload = base64.b64encode(json.dumps({**{k: ch[k] for k in ("algorithm", "challenge", "salt", "signature")}, "number": n}).encode()).decode()
time.sleep(3.2)
email = f"smoke+{int(time.time())}@example.com"
st, user = call("POST", "/users", {"name": "Smoke Test", "email": email, "password": "Correct-Horse-9-Battery", "agreed_with_terms": True,
                "subscribed_to_news": False, "date_of_birth": "1990-01-01T00:00:00", "language": "en", "altcha": payload}); check("signup", st, user)
uid, tok = user["_id"], user["token"]
st, v = call("POST", f"/users/{uid}/values", {"title": "Health", "weight": 5, "color": "#2e7d32", "custom": True}, tok); check("create value", st, v)
st, g = call("POST", f"/users/{uid}/goals", {"title": "Run 5k", "weight": 4, "value_id": v["_id"], "min": "1 run a week"}, tok); check("create goal", st, g)
today = dt.date.today()
st, a = call("POST", f"/users/{uid}/actions", {"summary": "Run", "goal_id": g["_id"], "value_id": v["_id"], "type": "min", "repeat": True,
             "repeat_rule": "daily", "notify": True, "start_date": f"{today}T07:00:00", "end_date": f"{today + dt.timedelta(days=30)}T08:00:00"}, tok); check("create action", st, a)
st, due = call("GET", f"/users/{uid}/actions/due-today", None, tok); check(f"due today ({len(due or [])})", st, due)
st, log = call("POST", f"/users/{uid}/actions/{a['_id']}/logs", {"date": str(today), "status": "done"}, tok); check("check-in", st, log)
st, rep = call("GET", f"/users/{uid}/report", None, tok); check(f"report (alignment {rep.get('metrics', {}).get('alignment')})", st, rep)
st, snap = call("POST", f"/users/{uid}/reports", {"trigger": "review", "focus_goal_ids": [g["_id"]]}, tok); check("weekly review snapshot", st, snap)
st, hist = call("GET", f"/users/{uid}/reports?limit=5", None, tok); check(f"report history ({len((hist or {}).get('items', []))})", st, hist)
st, prefs = call("PATCH", f"/users/{uid}/notification-preferences", {"morning_summary": "07:30"}, tok); check("morning summary preference", st, prefs)
st, order = call("PUT", f"/users/{uid}/values/order", {"ids": [v["_id"]]}, tok); check("reorder values", st, order)
st, r = call("POST", "/auth/refresh"); check("refresh from cookie", st, r)
st, inbox = call("GET", f"/users/{uid}/notifications", None, tok); check("inbox", st, inbox)
st, d = call("DELETE", f"/users/{uid}", {"password": "Correct-Horse-9-Battery"}, tok); check("delete account", st, d)
print("smoke flow passed")
