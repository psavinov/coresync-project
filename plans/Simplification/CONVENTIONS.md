# Target conventions (CS-03)

One way to do each common thing. Refactors move code **toward** these; new code follows them. Counts are from commit
835b70b (CS-01 baseline), hand-written code only. "Winner" is almost always what most of the code already does: this
plan converges, it doesn't invent (README guardrail 4).

Every migration below is gated by `make verify-no-change` (CS-02). A row whose migration would change an observable
output is not done here: it becomes a bug or a separate task.

## Not changed by this plan (frozen)

- Public API: paths (incl. the legacy un-prefixed ones until their sunset), methods, status codes, response bodies and
  their key order, headers, cookies, error `code`s and `message`s (`docs/api/error-codes.md`).
- DB: collection and field names, stored formats, indexes, migration files (never edited after release).
- SPA URLs and route names; `localStorage`/`sessionStorage`/cookie keys (listed in the cookie notice).
- i18n **keys** that templates, emails, the backend (`i18n.code`) or analytics reference; catalogue keys may only be
  removed once proven unused (CS-15).
- Analytics event names and properties, security-log event names, job (actor) names and queues, periodic schedule,
  idempotency-key formats, env var names and defaults.
- Email/push template names and parameters.

## Backend

| Concern | Canonical | Example | Variants today | Migration | Task |
|---|---|---|---|---|---|
| Route definition | `@bp.route` → `@token_required` / `@admin_required` → feature/limit decorators → `@returns_json`; handler returns `(json_str, status)` | `controller/goal_controller.py` | uniform (219 routes) | none | — |
| Request body | `json_body()` (object required → 400); `create_body(user_id)` for creates; ids from a body via `body_id()` | `util/http.py` | `json_body` 66 · `request.get_json(silent=True) or {}` 7 (optional bodies) | optional body: keep the inline `or {}` (5 sites, an extra helper would add an abstraction for 2 lines) | — |
| Validation | Pydantic model `Model(**body)`; errors → `validation_fields(exc)` → 400 `VALIDATION_ERROR` | `db/model/goal.py` + `util/http.py` | Pydantic 30 sites; hand checks for single fields | none (hand checks for one field are fine) | — |
| Error responses | `error(status, message, code=…)`, `not_found(entity)` | `util/http.py` | `error` 276 · `not_found` 70 · `abort()` 6 (body parsing, handled by the app error handler → same JSON) | none | — |
| JSON success responses | `@returns_json` + `json.dumps(payload, default=custom_json_util), status` | `controller/goal_controller.py` | **8 identical private `_dump(payload, status)`** in admin/experiments/webhooks controllers | done: `util.http.dumps(payload, status=200)` replaced the 8 copies and `error_controller.dumps` (SI-014) | CS-07 |
| Pagination | `util/pagination.paginate(collection, query, sort, …)` (cursor) | `util/pagination.py` | paginate 6 · manual `.skip()` 4 | check the 4 `.skip()` sites; convert only where the response shape is identical | CS-10 |
| Mongo access | controllers: `get_db()`; services and jobs: take `db` as the first parameter | `report/weekly.py` | `get_db()` 346 in 71 files; services take `db` | none; don't call `get_db()` inside a service that already receives `db` | CS-06 |
| Config | `current_app.config.get(key, default)` at request time; env vars only in `config.py` (`ENV_VARS`) | `config.py` | `.get` 48 · `[...]` 21 · `os.environ` 20 in 9 files (scripts, gunicorn, config) | `[...]` stays where the key is validated as required in `config.py`; `os.environ` outside config/scripts → review | CS-17 |
| Time | `util.time_util.utcnow()` (naive UTC); local time via `local_now(tz)` | `util/time_util.py` | `utcnow` 99 · **6 private `_now()`** copies (`auth/email_tokens.py`, `auth/security_alerts.py`, `util/csp_reports.py`, `util/error_tracking.py`, `analytics/tracking.py`; `bot_protection` returns epoch: different) · `datetime.now(timezone.utc)` 19 · `datetime.utcnow()` 2 | done (SI-015): copies and inline naive-UTC expressions use `utcnow`; `bot_protection._now` (epoch, patched by tests) and the email `_now_text` helpers (B-037) stay | CS-07 |
| Email dates | `util.time_util.format_email_date(value, lang, with_time=False)` | — | `strftime("%d %b %Y…")` 5 sites | done (B-037, ee66cd9) | B-037 |
| Logging | `log = logging.getLogger(__name__)`; channels `coresync.security` (via `security_event`) and `coresync.access` only | `auth/sessions.py` | `__name__` 44 · explicit names equal to the module name 12 (`"jobs.x"`) · `print` only in CLIs/scripts | explicit names → `__name__` is a no-op change (same logger name) | CS-09 |
| Background jobs | `@job(queue=…, max_retries=…, time_limit_seconds=…)` in `jobs/<area>.py`, thin: load deps lazily and call a service taking `db`; enqueue with `enqueue(actor, …, idempotency_key=…)`; per-user schedules via `jobs.schedules.dispatch_due` | `jobs/weekly_reports.py` | uniform (37 actors) | none | — |
| Serialization of documents | Pydantic model or the document as stored, dumped with `custom_json_util` | `util/json_util.py` | `_dump` (above), 3 `to_json`, 3 `_public` | merge only identical ones | CS-07 |
| Layout | feature package `<area>/` with `controller.py` (+ `admin_controller.py`), `service.py`, models | `support/` | feature packages 22 controllers · legacy central `controller/` 16 | new code: feature package. Moving the 16 is a pure move (own commits) with import churn in tests: **P3**, only when touching them for another reason | CS-06 |
| Imports | module level; function-level only to break a real cycle or defer a heavy/optional dependency, with a comment | — | 210 function-level imports | remove the ones that hide no cycle | CS-06 |

## Frontend

| Concern | Canonical | Example | Variants today | Migration | Task |
|---|---|---|---|---|---|
| API modules | `util/api/<area>.api.js`, `// @ts-check`, typed `apiCall(method, '/api/v1/…', { path, body, token })`; returns a promise | `util/api/goal.api.js` | typed `apiCall` 5 modules · untyped `request()` 14 modules · `withCallbacks` in 12 | done (SI-036): all 19 modules typed; `request()` only for Basic-auth login, the legacy refresh fallback, `blob` downloads, ETag polling, the dynamic invite action and the admin metrics (not in the spec) | CS-12 |
| Calling the API from components | `await fn(...)` in an async handler/effect, errors via `ApiError` → `toUserMessage` | `components/support/FeedbackDialog.js` | callback style 113 sites in 43 files · promise style 39 in 16 | keep both working (`withCallbacks` returns the promise); convert callers only inside a component being refactored anyway (effect ordering is behaviour) | CS-12 / CS-13 |
| Raw `fetch` | only in transport code: `util/api/client.js`, `util/sse.js`, `util/errorReporter.js`, `analytics/client.js`, `util/googleCalendar.js` | — | +1 in `canvas/ActionEditor.js` (Google Calendar) | done (SI-031): moved to `util/googleCalendar.js`, transport for Google's API (not under `util/api/`, so the request snapshot is unchanged) | CS-12 |
| Dialogs | `DialogShell` (static dialogs, focus trap, Escape, return focus) with `Modal.Header/Body/Footer` inside; editors use `EditorSurface` | `components/reauth/ReauthDialog.js` | DialogShell 10 · EditorSurface 3 · full react-bootstrap `<Modal show>` 2 (`FeedbackProvider` confirm, `ReConsent` static backdrop) | the 2 `<Modal show>`: convert only if focus/Escape/backdrop behaviour stays identical (ReConsent must not close on Escape) — else document as exceptions | CS-12 |
| Forms | react-bootstrap `Form.*`; inline validation with `useFieldErrors` → `fieldProps`, `<FieldError>`, `<ErrorSummary>` (`components/common/FormErrors.js`), help text via `FieldHelp`; server field errors from `ApiError.fields` | `canvas/GoalEditor.js` | `useFieldErrors` in 4 forms (3 editors, feedback) · auth/settings forms handle errors inline (Alert + own state) · `Form.Control` 17 · raw `<input>` 34 (many are file/range/colour inputs) | auth forms → `useFieldErrors` only where the DOM, focus order and announced text stay identical (visual + a11y tests); raw text inputs → `Form.Control` likewise | CS-12 |
| Loading / empty / error | `Skeleton` for loading, `<Alert variant="danger">` with `toUserMessage(error)` for errors, feedback toasts via `useFeedback()` | `components/common/Skeleton.js` | Spinner 7 · Skeleton 3 · ad-hoc empty states | no visual change allowed: leave; new code uses Skeleton. Done (SI-032): a dialog's busy overlay is `common/LoadingOverlay`, a form's dismissible error `common/DismissibleError` | CS-11 |
| i18n | `const { t } = useTranslation('<ns>')` once per component; keys from other namespaces as `t('common:…')`; outside React `i18n.t` | `components/Passkeys.js` | `useTranslation('ns')` 84 · `useTranslation()` 45 (= `common`) · array form 4 · `ns:` prefixed 65 · `i18n.t` 21 in 6 non-component files | `useTranslation()` → `useTranslation('common')` is a no-op: do it when touching a file; array form → one ns + prefixes | CS-15 |
| Styling | Bootstrap utilities + `--cs-*` tokens; component CSS in `*.module.css`; inline `style` only for computed values (sizes, user colours) | `components/CookieConsent.module.css` | CSS modules 45 · inline `style={{}}` 38 in 22 files | static inline styles → module classes, verified by the visual baseline | CS-14 |
| Shared state | React context per concern (`AuthContext`, `NotificationsContext`, `FeedbackProvider`, theme) | `context/AuthContext.js` | 6 contexts, no global store | none | — |
| Layout | feature folders (`canvas/`, `report/`, `landing/`, `legal/`), shared widgets in `components/common/`, app shell in `components/shell/`; tests mirror the source path under `__tests__/` | — | 25 loose files in `components/` | move loose files into feature folders only with their tests, as pure moves (own commits) | CS-11 |

## Naming

- Backend: modules `snake_case`; services are verbs on nouns (`create_weekly`, `ensure_schedules`); controllers named
  after the resource; private helpers `_name`. Tests `test_<area>.py`, characterization tests `test_<area>_characterization.py`.
- Frontend: components `PascalCase.js` (one component per file, default export plus named helpers); hooks `useX`;
  API functions keep their current names (`…APICall`: renaming 117 exports is churn without payoff).

## Where shared helpers live

| Helper | Backend | Frontend |
|---|---|---|
| HTTP/JSON | `util/http.py`, `util/json_util.py` | `util/api/client.js`, `util/api/typed.js` |
| Time | `util/time_util.py` | `util/dates.js` (SI-033 folded `dateUtil.js` into it) |
| Pagination | `util/pagination.py` | `listItems()` in `client.js` |
| Auth | `decorator/`, `rbac/decorators.py` | `context/AuthContext.js` |
| UI pieces | — | `components/common/` |
