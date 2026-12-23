# CoreSync Backend: Improvement Plan

Scope: `backend/src` (Flask 3, PyMongo, Pydantic v2, PyJWT). Reviewed.

Every issue has an ID. Where an issue can be tested, the suite in `backend/test` contains tests tagged `known_bug("BE-xx")`. Each one asserts the **correct** behaviour and is marked `xfail(strict=True)`. Fixing the bug turns its tests into XPASS failures, which tells you to delete the marker. The `Tests` column shows how many known-bug tests guard each issue.

## Status

| ID | Status | Change |
|----|--------|--------|
| BE-01 | ✅ Fixed | `returns_json` detects the status tuple with `isinstance(result, tuple)`. |
| BE-02 | ✅ Fixed | New `app_factory.create_app()`; every controller is a Blueprint and uses `current_app`; `main.py` only builds and runs the app. `python main.py`, `flask --app main run` and `gunicorn main:app` all serve every route. |
| BE-22 | ✅ Fixed in code | New `config.py`: non-secret defaults stay in `config.json`, secrets come from env vars or a git-ignored `backend/.env` (template in `.env.example`). In production a missing secret, or a JWT secret under 32 chars, stops startup. Committed `dev_mode` is now `false`. Debug is off by default and is refused on non-loopback hosts. |
| BE-03 | ✅ Fixed | `default_factory=new_id` on every model. |
| BE-04 | ✅ Fixed | Update models default everything to `None`. `to_update_bson()` writes only the fields that were sent (`exclude_unset`). `NON_NULLABLE` rejects `null` for required fields with a 400. |
| BE-05 | ✅ Fixed | `achieved` and `deadline` no longer have defaults. A missing `update_children` is fine. An explicit `deadline: null` clears the deadline; leaving the key out keeps it. **FE adjusted:** the goal editor now sends `deadline: null` when the switch is off. |
| BE-06 | ✅ Fixed | `cascade_achieved()` only propagates `achieved`. It is scoped by `user_id`, walks breadth-first and is safe against cycles. |
| BE-07 | ✅ Fixed | The report uses `.get()`, and "lifetime goal" means `deadline is None`. |
| BE-08 | ✅ Fixed | Every update and delete returns 404 for a missing or foreign id. User deletion removes the account first, then cascades to notifications, actions, goals and values. |
| BE-09 | ✅ Fixed | The notification upsert sets only `mode`, `expire_at` and timestamps (`_id` via `$setOnInsert`). The action is scoped by user, ids come from the URL, `mode` must be 1 or 2, and an action with no dates gets a far-future expiry. |
| BE-12 | ✅ Fixed | `auth/tokens.py` (`issue_token`, `authenticate`) is the single place for JWTs. Any token problem gives a generic 401 and no exception text reaches the client. Global JSON error handlers: `HTTPException` keeps its own status, Pydantic `ValidationError` becomes 400 without echoing input, anything else becomes a generic 500 and is logged. `/auth/google` returns JSON. |
| BE-14 | ✅ Fixed | Delete checks are scoped by user. Creating a goal requires a value you own; a parent goal must be yours and share the same value. Creating an action requires a goal you own, and its `value_id` is taken from that goal. Client-supplied `_id`, `user_id` and timestamps are ignored. Deleting a value or goal also deletes its actions and notifications. |
| BE-15 | ✅ Fixed (without email sending) | Emails are normalised, the unique index on `users.email` is created on first connect, and lookups also match older mixed-case emails. Signup decides `source` on the server and only accepts whitelisted fields. Google login requires `email_verified`, and a verified Google login to an account that never verified its email **revokes the password and all sessions** (`token_version` + JWT `ver` claim). Facebook login checks the token with `debug_token` against our `FACEBOOK_APP_ID` (503 until configured). Changing your email to someone else's returns 400, and changing it resets `email_verified`. *Still to do: email verification and password-reset mail flows.* |
| BE-10 | ✅ Fixed | `GET /notifications` evaluates every action of the user in Python. An action with an unknown rule is logged and skipped, open-ended recurrence works, and one-off reminders stay listed for the whole day. A skip only counts until its `expire_at`, and a TTL index (`expireAfterSeconds=0`) deletes skip records once they expire. |
| BE-11 | ✅ Fixed | `matches_recurrence()`: the end date is inclusive and optional. Monthly and yearly clamp to the last day of the month (Jan 31 → Feb 29 / Apr 30, Feb 29 → Feb 28). The rule names are an enum (`daily, weekly, bi-weekly, monthly, yearly`) and the FE spellings `biweekly`/`biWeekly` are accepted. The debug `print` is gone. |
| BE-13 | ✅ Fixed | `db/model/types.py` validates: weight 1–5, hex colour, non-empty titles and names, length limits on every text field, email format, `type ∈ min/mid/max`, the repeat rule enum, gender and age-range enums (blank → null), and IANA timezone. A repeating action needs a rule and an end date on or after its start; on update the *merged* action is validated. Value titles are unique per user (case-insensitive). Passwords must be 8+ characters and at most 72 bytes (bcrypt's limit, which used to cause a 500). |
| BE-16 | ✅ Fixed | `iss` is verified. An `auth_time` claim survives refreshes, and refresh stops after `SESSION_MAX_AGE_HOURS` (default 7 days). New `POST /auth/logout` revokes every session (through `token_version`). The FE doesn't call it yet. |
| BE-17 | ✅ Fixed | There's one Mongo client per app in `app.extensions` (no more `flask.globals` patching), with `serverSelectionTimeoutMS` and `set_db()` for injection. Indexes include the TTL index. The config is never printed. |
| BE-18 | ✅ Fixed | `util/time_util.py` sets the conventions: system timestamps are naive UTC, user schedule values are local wall-clock time. "Today", pause expiry and expired deadlines use the user's timezone (`X-Timezone` header, then profile `timezone`, then `DEFAULT_TIMEZONE`). All `utcnow()` calls go through one helper. *The FE should send `X-Timezone` or save `timezone` on the profile; until then UTC is used.* |
| BE-19 | ✅ Fixed | 5-second timeout. Any network, HTTP or JSON error, or a missing response, fails closed (and is logged). Uses `current_app`. |
| BE-20 | ✅ Fixed | The hard-coded `*` header is gone. `CORS_ORIGINS` is a comma-separated allow-list (default `http://localhost:3000`), with a warning when it is `*` outside dev mode. `Retry-After` is exposed. |
| BE-21 | ✅ Fixed (one item left to you) | Unused imports removed. `ruff` is configured (`ruff.toml`) and runs in CI. Request-body boilerplate is shared through `util/http.py`. The stale FE build in `backend/src/frontend` is **left in place for you to delete**; nothing serves it. |
| BE-16+ | ✅ Follow-up (plans/03) | httpOnly rotating refresh-cookie sessions (`sessions` collection, hashed secrets, reuse detection), 15-minute access tokens bound to a session (`sid`), CSRF header and Origin check, `/auth/logout` and `/auth/logout-all`. |
| BE-23 | ✅ Fixed | `requirements*.txt`, `.python-version` (3.12). |
| BE-24 | ✅ Fixed | The code is in git and on GitHub; `.github/workflows/ci.yml` runs `make check`. |
| BE-26 | ✅ Fixed | Structured logs with request ids (I-12.11), in-house error tracking (I-12.12), health endpoints (I-12.04). |
| BE-27 | 🟡 Partly done | Images, Compose stack and a production override exist (I-12.01–03), and the old build is gone (BI-006). Hosting and infrastructure as code are pending (E-12). |
| BE-28 | 🟡 Partly done | Deletion, export and retention work (I-13.12, I-13.13), and the privacy policy is drafted. A lawyer's review is pending (E-13.01). |
| BE-29 | ✅ Fixed | `/api/v1` and a generated OpenAPI spec (I-15.01, I-15.02). |
| BE-25 | ✅ Fixed | Per-IP sliding-window limits: login 10/min, signup 5/min, refresh 30/min, Google and Facebook 10/min. 429 responses include `Retry-After`. `TRUST_PROXY=true` honours `X-Forwarded-For`. State is in-memory per worker; use Redis or the gateway when you scale out. |

Severity scale: **Critical**: the app is broken or exploitable now. **High**: data loss, a broken feature, or an auth/security flaw. **Medium**: wrong results in edge cases, or fragility. **Low**: hygiene.

---

## Part A: Coding issues

### A1. Critical

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| BE-01 | **Every empty collection response is corrupted.** `returns_json` uses `len(result) == 2` to detect a `(body, status)` tuple, so a 2-char body such as `"[]"` or `"{}"` is split into body `"["` and status `"]"`. A new user's `GET /values`, `/goals`, `/actions` and `GET /default_values` return `HTTP 0 ]` with body `[`. The FE fails on its first load for every new account. | `decorator/returns_json.py` | 6 |
| BE-02 | **`python main.py` serves an app with no API routes.** The script runs as `__main__`, and the controllers do `from main import app`, which imports `main.py` a second time as a separate module and registers all 25 routes on that second `app`. The `__main__` app that `.run()` starts only has `/ping`. It only works under `flask run` / gunicorn `main:app`. | `main.py` | 1 |

**Fix BE-01:** let handlers return `(dict|list, status)` and serialise centrally. Check `isinstance(result, tuple)` instead of `len`. Better still, drop the decorator, return `jsonify(...)` or `(payload, status)`, and register a JSON provider that handles `datetime`.
**Fix BE-02:** move to an app factory (`create_app()` in `app/__init__.py`, one Blueprint per controller, `wsgi.py` exposing `app`). Remove every `from main import app`. Use `current_app` in utils.

### A2. High

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| BE-03 | `id: str = Field(default=str(uuid.uuid4()))` is evaluated once at import, so every model instance shares one id. The controllers patch around it on insert, but nothing else is protected. Use `default_factory=lambda: str(uuid.uuid4())`. | `db/model/*.py` | 1 (×5 models) |
| BE-04 | `UserUpdate` and `ValueUpdate` declare `Optional[...]` fields without a default. In Pydantic v2 that makes them required, so a partial `PATCH` (e.g. `{"name": "x"}`) returns a 500 `ValidationError`. It only works today because the FE sends the whole profile. | `db/model/user.py`, `value.py` | 4 |
| BE-05 | `GoalUpdate` defaults `achieved=False` and `deadline=utcnow()`, and the controller forces `deadline=None` when the key is missing. As a result: (a) toggling *achieved* from the FE (`{achieved, update_children}`) **wipes the deadline**; (b) any PATCH without `achieved` **un-achieves** the goal; (c) `del goal_update_json["update_children"]` throws `KeyError` → 500 when the flag is absent; (d) `last_modified_date` is assigned after `to_bson()` and has no effect. | `db/model/goal.py`, `controller/goal_controller.py` | 5 |
| BE-06 | `update_children=True` `$set`s the **whole parent update** (title, weight, min/mid/max, deadline) onto every descendant, and the descendant lookup has no `user_id` scope. Only `achieved` should cascade. | `goal_controller.update_children_goals` | 1 |
| BE-07 | `GET /report` crashes with `KeyError: 'min'` for any goal created without min/mid/max, because `to_bson(exclude_none=True)` never stores those keys. `hasattr(goal, "deadline")` on a dict is always `False`, so "too many lifetime goals" counts goals that have deadlines. | `controller/report_controller.py` | 2 |
| BE-08 | **Missing or foreign ids return 500.** `X(**None)` raises `TypeError` in every update/delete (values, goals, actions, users). `DELETE /users/<id>` always fails: it calls `User(doc)` positionally and passes `return_document=` to `find_one_and_delete` (real MongoDB rejects that option). It deletes goals and values **before** failing, so the user is left with no data, and it never deletes actions or notifications. | all controllers, `user_controller.delete_user` | 8 |
| BE-09 | `PATCH /actions/<id>/notifications`: `$set` includes a fresh `_id`, so changing the mode a second time fails on MongoDB ("immutable field `_id`"). The action is looked up without `user_id`, so any user's action id is accepted. `user_id` and `action_id` from the request body are stored as sent. A missing action or a `None` `end_date` gives a 500. | `controller/action_controller.py` | 4 |
| BE-12 | **Auth error handling.** Expired or forged JWTs return **500** with the exception text echoed in `error`. An `Authorization` header without a scheme raises `IndexError` → 500. `/auth/login` without Basic auth → 500. `/auth/refresh` without a header, with an expired token, or for a deleted user → 500. `/auth/google` has no `@returns_json` (success is served as `text/html`), and a bad credential gives a 500. `/auth/fb` gives a `KeyError` when the profile has no email. | `decorator/token_required.py`, `auth/auth_controller.py` | 11 |
| BE-14 | **Tenant isolation and integrity.** `delete_value` counts goals from *all* users by `value_id`, and `delete_goal` counts children across users. `create_goal` and `create_action` accept a `value_id`, `goal_id` or `parent_goal_id` that belongs to someone else, or doesn't exist. Deleting a goal or value leaves its actions and notifications orphaned. | value, goal and action controllers | 3 |
| BE-15 | **Identity and account security.** (a) Signup trusts the client-sent `source` and does not verify the email, which allows *account pre-hijacking*: an attacker registers the victim's email with a password, the victim later "logs in with Google", the code only flips `source`, and the attacker keeps password access. (b) `/auth/fb` accepts any Facebook user token without checking it was issued to *our* app (`debug_token`), which allows token substitution. (c) Google's `email_verified` claim is ignored. (d) Emails are not normalised (case) and have no unique index, so duplicate accounts and races are possible. (e) `PATCH /users` can change the email to another user's email with no verification. | `user_controller.py`, `auth_controller.py` | 6 |

### A3. Medium

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| BE-10 | `GET /notifications`: one stored action with an unknown `repeat_rule` raises `ValueError` and 500s the whole list. A repeating action without `end_date` gives a `TypeError`. The `end_date > now()` filter hides a one-off reminder whose time has already passed earlier the same day. Mode-1 and mode-2 "skips" rely on `expire_at`, but no TTL index is ever created, so skip records never expire (a paused reminder stays paused for ever). | `controller/notification_controller.py`, `util/date_util.py` | 3 |
| BE-11 | Recurrence maths: the end date is exclusive (a reminder never fires on its own end day). *monthly* never fires for days the current month doesn't have (Jan 31 → Feb 29), because the clamp is inverted, and `start_date.month <= 12` is dead code. *yearly* on Feb 29 never fires in non-leap years. The FE sends `biweekly`/`biWeekly`, but BE only accepts `bi-weekly` (see FE-02). Leftover `print()`. | `util/date_util.py` | 4 |
| BE-13 | 🟡 *Partly addressed: a missing body or invalid model now returns 400 (global handler).* **No input validation.** A missing body (`request.json is None`) or a Pydantic `ValidationError` returns a 500 HTML page. There are no domain constraints: weight should be 1–5, color a hex value, `type` one of `min|mid|max`, `repeat_rule` an enum, email a valid address, and there is no password policy. Duplicate value titles are only blocked client-side. | models and all controllers | 8 |
| BE-16 | 🟡 *Partly addressed by BE-12/15: one `issue_token()`, `iat`/`ver` claims, revocation through `token_version`.* Token lifecycle: the JWT build is copy-pasted 4×, with no `iat`/`jti`/`aud`. Refresh can extend a session indefinitely, there is no revocation or logout, and a password change doesn't invalidate tokens. 45 min in the backend vs 5 min on the client (FE-08). | `auth_controller.py`, `user_controller.py` | none |
| BE-18 | Timezones: `datetime.now()` and `utcnow()` (deprecated) are mixed, all datetimes are naive, and `custom_json_util` drops the timezone and microseconds. The FE sends local wall-clock strings with no offset, so "today" is computed in the server's timezone, not the user's. Store UTC with `tz=UTC`, accept ISO-8601 with an offset, and keep the user's IANA timezone on the profile. | everywhere | none |

### A4. Low

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| BE-17 | `get_db()` `print`s the whole config (**secrets included**) to stdout. It caches the client by monkey-patching the `flask.globals` module. No indexes are created (`users.email` unique; `*.user_id`; `notifications.expire_at` TTL; `goals.parent_goal_id`). | `db/connection.py` | 1 |
| BE-19 | reCAPTCHA: no timeout, network errors propagate (500), it imports `main.app` (circular), and the `dev_mode` flag is never used. | `util/recaptcha.py` | 2 |
| BE-20 | CORS is doubled: `CORS(app)` allows every origin, and the decorator also hard-codes `Access-Control-Allow-Origin: *`. Restrict origins through config. | `main.py`, `returns_json.py` | none |
| BE-21 | Hygiene: unused imports (`send_from_directory`, `token_required` in default values, `User`/`json` in several files), duplicated controller boilerplate, `Flask("__main__")`, a stale `backend/src/frontend` build copy, a committed `__pycache__`, and no `requirements.txt` (one has now been added). | various | none |

---

## Part B: Non-coding issues (security, operations, process)

| ID | Sev. | Issue | Action |
|----|------|-------|--------|
| BE-22 | **Critical** | **Configuration lives in code.** `app.run(debug=True, host="0.0.0.0")` exposes the Werkzeug debugger (remote code execution) to the network. | Load config from env vars or a secrets manager. Use a ≥32-byte random JWT secret. Set `debug` from the environment. Never bind the debugger publicly. (2 tests) |
| BE-23 | High | No dependency manifest and no pinned Python version (I found Python 3.10 bytecode in `__pycache__`). | `requirements.txt` and `requirements-dev.txt` have been added. Next, a `pyproject.toml` with `requires-python`, plus Dependabot or Renovate. |
| BE-24 | High | No version control (the folder isn't a git repo) and no CI. | `git init`, add a `.gitignore` (`__pycache__`, `.venv`, `config.json`). CI runs `pytest --cov` and a linter (ruff), and can fail on coverage dropping below 95%. |
| BE-25 | High | No rate limiting or lockout on `/auth/login`, `/users` or `/auth/refresh`. | Flask-Limiter (or rate limits at the gateway), with exponential back-off per email and IP. |
| BE-26 | Medium | No logging, request IDs or error reporting. The only "logging" is `print`. | Structured logging, a global error handler (JSON 4xx/5xx that leaks no internals), Sentry, and a health check that pings Mongo. |
| BE-27 | Medium | No deployment story: `infra/` and `serverless/` are empty, and a stale FE build is checked into `backend/src/frontend`. | Dockerfile with gunicorn, a docker-compose stack (api + mongo) for local work, IaC for AWS (the docs suggest AWS), and the FE built in CI rather than committed. |
| BE-28 | Medium | Privacy and GDPR: account deletion is broken (BE-08), there is no data export, DOB, gender and location are stored without a documented purpose, and the Settings "Locate me" sends coordinates to a third party (FE-11). | Fix deletion, add export, write a retention policy, and update the privacy notice. |
| BE-29 | Low | No API contract: no OpenAPI spec and no versioning. The FE calls three GET-by-id endpoints that don't exist (FE-07). | Generate OpenAPI (e.g. flask-smorest or apispec) from the Pydantic models, and prefix routes with `/api/v1`. |

---

## Part C: Phased roadmap

**Phase 0: today (≈½ day)**
1. Move config to the environment, turn off debug (BE-22).
2. Fix the `returns_json` tuple detection (BE-01). This one-line fix unblocks every new user.
3. Run via `flask --app main run` / gunicorn until the app factory lands (BE-02 workaround).

**Phase 1: correctness (≈2–3 days)**
4. App factory and Blueprints; remove circular imports (BE-02, BE-19).
5. Models: `default_factory` ids; real partial-update models (`model_dump(exclude_unset=True)`) for User/Value/Goal/Action (BE-03, BE-04, BE-05).
6. Goal cascade only propagates `achieved`, scoped by `user_id` (BE-06).
7. Report uses `.get()` and fixes the lifetime-goal predicate (BE-07).
8. Shared `get_owned_or_404(collection, id, user_id)` helper. Uniform 404s. Transactional or ordered user deletion covering actions and notifications (BE-08, BE-14).
9. Rewrite the notification upsert: `$setOnInsert` for `_id`, scope by `user_id`, ignore body ids, create the TTL index (BE-09, BE-10).
10. Recurrence: use `dateutil.rrule` with the rule names agreed with the FE (BE-11, FE-02).

**Phase 2: security and robustness (≈2–3 days)**
11. Central error handlers: 400 for validation, 401 for any JWT error, JSON bodies only (BE-12, BE-13).
12. Pydantic constraints and enums. Value-title uniqueness on the server (BE-13).
13. Identity: lower-case emails, unique index, server-side `source`, email verification before password accounts are activated, account linking that requires the current credential, FB `debug_token` and `app_id` check, `email_verified` check (BE-15).
14. One `issue_token()` helper with `iat`/`jti`, an absolute session lifetime, and revocation on password change (BE-16).
15. Timezones: UTC storage and a user timezone field (BE-18).
16. Indexes, logging, rate limiting, CORS allow-list (BE-17, BE-20, BE-25, BE-26).

**Phase 3: platform (ongoing)**
17. Git, CI, Docker, IaC, OpenAPI, Sentry, GDPR export (BE-23, BE-24, BE-26 to BE-29).

---

## Part D: Test suite (delivered)

```
backend/
  requirements.txt, requirements-dev.txt, pytest.ini, .coveragerc
  test/conftest.py           # imports app once from src/, injects mongomock per test, JWT helpers
  test/helpers.py            # known_bug(), document factories
  test/test_decorators.py    # returns_json, token_required
  test/test_utils.py         # json_util, date_util (freezegun), recaptcha
  test/test_models.py        # all Pydantic models
  test/test_auth.py          # login / refresh / google / facebook
  test/test_users.py         # signup / update / delete
  test/test_values.py, test_goals.py, test_actions_notifications.py
  test/test_report_and_misc.py  # report, default values, routing, CORS, db connection, config
```

Run:
```bash
cd backend
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest --cov --cov-config=.coveragerc
```

Current result: **328 passed, 0 known-bug guards left, 99.5% line coverage** (1082 statements, 5 missed), plus `ruff` clean. `test/test_config.py` covers BE-22, `test/test_hardening.py` the High fixes, and `test/test_medium_low_fixes.py` the Medium/Low fixes. All Part A coding issues are closed. Still open from Part B: BE-24 (`git init`), BE-26 (observability), BE-27 (deployment), BE-28 (GDPR export), BE-29 (OpenAPI/versioning).
