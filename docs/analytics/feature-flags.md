# Feature flags (in-house)

Plan: `plans/14` §14.3 (internal), task I-14.08. Code: `backend/src/flags/`. Flags are **temporary rollout controls
and kill switches**; permanent per-plan rules are RBAC entitlements (`docs/security/rbac.md`). Delete a flag once its
rollout is finished and the old code path is gone.

## Using a flag in code

```python
from flags import is_enabled, variant
if is_enabled("new_canvas", g.current_user):     # user doc, or None for anonymous
    ...
layout = variant("onboarding_layout", g.current_user)   # "a" | "b" | … or the flag's default_variant
```

- Unknown keys are off (`False` / `None`), so code may ship before the flag exists; with no flag, the old path runs.
- Anonymous callers only see flags at 100 % with no targeting.
- Evaluation never raises because of entitlements; role targeting falls back to "no roles" if they can't be read.

## Flag document (`flags`)

| Field | |
|-------|-|
| `_id` | key: 2–60 chars, `a-z0-9_` |
| `type` | `bool` or `variant` |
| `enabled` | master switch: `false` = kill switch, everyone gets the default (`False` / `default_variant`) |
| `rollout` | 0–100 % of eligible users |
| `variants`, `default_variant` | `variant` flags: `[{key, weight}]` (≥ 2) split of the rolled-out users; the rest get the default |
| `targeting` | `{locales, roles, cohorts}`: every non-empty list must match (user language, RBAC roles incl. the default role, `users.cohorts`) |
| `salt` | defaults to the key; change it to reshuffle buckets |

**Sticky buckets:** `sha256("<salt>:<user_id>") mod 10 000`; a user is in when bucket < rollout × 100, so raising the
rollout only adds users. Variants use an independent hash (`"<salt>:variant:<user_id>"`) over the weights, so
changing the rollout never moves anyone between variants. Pinned values in `test_flags.py` guard the scheme.

Flags hold no personal data (no user ids): to target individuals, put them in a cohort.

## Cache and kill switch

All flags are cached per process, keyed by `flag_settings.version` (one read per request, memoised in `flask.g`),
with a 30 s TTL as a safety net. Every admin change bumps the version, so a kill switch applies on the **next
request** in every API process and worker.

Inverted kill switches (on = feature off; seeded off, so a missing flag never hides the feature):

| Flag | Effect when on |
|------|----------------|
| `ai_kill_switch` | Every AI draft endpoint answers 503 `AI_DISABLED`; weekly AI summaries are skipped (I-16.04, `docs/ai/README.md`) |

## Admin API (`flags/admin_controller.py`, same gate as all `/api/v1/admin/*`)

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/flags` · `GET …/flags/<key>` | List / read |
| `POST …/flags` | Create; 409 `FLAG_EXISTS` |
| `PUT …/flags/<key>` | Replace (unset fields go back to defaults: `enabled: false`, `rollout: 0`) |
| `PATCH …/flags/<key>` | e.g. `{"enabled": false}` (kill switch), `{"rollout": 25}` |
| `DELETE …/flags/<key>` | 204 |
| `GET …/flags/<key>/evaluate?user_id=` | Value, bucket, in-rollout, targeting match and the user's context |
| `PUT /api/v1/admin/users/<id>/cohorts` | `{"cohorts": ["beta"]}` |

Audited as `flag.create` / `flag.update` / `flag.delete` / `user.cohorts` (plus `admin.call` for every call).

```bash
# kill switch from a shell (admin token from a fresh login)
curl -X PATCH -H "Authorization: Bearer $TOKEN" -H 'X-CoreSync-Client: web' -H 'Content-Type: application/json' \
     -d '{"enabled": false}' http://localhost:8000/api/v1/admin/flags/new_canvas
```

## Frontend (I-14.09)

`GET /me/entitlements` carries `flags: {key: value}` for the signed-in user (`flags.evaluate_all`), so flags reload
with the entitlements: login, every token refresh (≤ 15 min) and page load.

```js
import { FLAGS, useFlag } from '../context/useFlag';
const mapOn = useFlag(FLAGS.CANVAS_MAP, true) !== false;   // fallback = shipped behaviour
```

The fallback applies while entitlements load and when the flag doesn't exist, so a missing flag never hides a
feature; only an explicit `false` takes the old path.

### Rollout flags (`flags/rollout.py`, seeded by migration 0035; existing flags are never overwritten)

| Flag | Seeded | Off = old path |
|------|--------|----------------|
| `sse` | on, 100 % | No event stream: every tab polls the unread count every 60 s (`NotificationsContext`) |
| `canvas_map` | on, 100 % | `/app/map` redirects to `/app/values`; the "Map" link is hidden |
| `report_v2` | on, 100 % | `/app/report/history` and `/app/review` redirect to `/app/report`; their links and the Today review prompt are hidden |
| `social` | off, 0 %, cohort `beta` | Community, frozen until the criteria in [beta.md](../beta.md#when-community-comes-back) are met; then enable it for the beta cohort first |
| `report_simulator` | on, 100 % (migration 0066) | `POST …/report/simulate` answers 404; the report's "Try it yourself" card is hidden (RP-04) |
| `report_recap` | on, 100 % (migration 0066) | `GET …/reports/<id>/recap` and `GET …/focus` answer 404; `/app/report/<id>/recap` (and the weekly notification's link) opens the saved report; no "Play recap", no "This week's focus" on Today, no review pre-fill (RP-05) |

#### Report simulator and recap: who gets them (RI-002, decided)

Both are for **free and paid plans**, behind the two flags above, on for everyone by default. The backend and the
SPA both read the flag; a flag that doesn't exist counts as on in both. Ways to change who gets them:

| Goal | How | Takes effect |
|------|-----|--------------|
| Turn one off for everyone (kill switch) | `PATCH /api/v1/admin/flags/report_recap {"enabled": false}` | next request (API), ≤ 15 min or reload (SPA) |
| Paid plans only | `PATCH …/flags/report_simulator {"targeting": {"roles": ["premium"]}}` (free users get the off path, no upgrade prompt) | same |
| Gradual rollout / beta testers first | `{"rollout": 25}`, or `{"targeting": {"cohorts": ["beta"]}}` + `PUT /api/v1/admin/users/<id>/cohorts` | same |
| One language first | `{"targeting": {"locales": ["en"]}}` | same |
| **Permanent** paid-only simulator with an upgrade prompt | Entitlement, not the flag: in `rbac/seed.py` move `"reports.simulator"` from the beta `_on(...)` list to `(_on if paid else _off)(...)`, add a migration that re-runs `seed(db)`. Free users then get 403 `FEATURE_NOT_AVAILABLE` and `<UpgradePrompt feature="reports.simulator">` (already wired) | after the migration |
| Permanent paid-only recap | Needs a `reports.recap` entitlement (not built: add the key, `@requires_feature` on both endpoints, an `UpgradePrompt` on the recap page) | — |

Flags are rollout controls; once the decision is final, delete the flag (and its checks) or replace it with the
entitlement ([rbac.md](../security/rbac.md)).

There is no A/B test module: it was removed (I-14.18), a beta of 20–150 people is too small for one. Variant flags stay.
