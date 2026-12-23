# I-13.20 · Passkeys / WebAuthn (later)

| Field | Value |
|-------|-------|
| **ID** | I-13.20 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 3 d |
| **Depends on** | I-13.04 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.6 phase 7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `webauthn` library: register/authenticate ceremonies, credential storage
- [x] 2. Settings UI; works on localhost
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** dependency `webauthn==3.0.1` (+ cbor2, pyopenssl; locks regenerated from a scratch venv with pip<25.1 / pip-tools 7.4.1). Backend `auth/passkeys.py`: enrolment `GET/POST /users/<id>/passkeys`, `POST …/passkeys/options`, `PATCH|DELETE …/passkeys/<pid>` (add/remove need recent auth), sign-in `POST /auth/passkey/options` + `POST /auth/passkey` (discoverable credentials, no email). UV required → a passkey login is MFA-backed (`mfa_at`) and skips TOTP. Challenges: random 32 B in `webauthn_challenges` (TTL 5 min, purpose + user bound, `find_one_and_delete` = single use). RP id = host of APP_BASE_URL, origins = APP_BASE_URL (overrides WEBAUTHN_RP_ID / WEBAUTHN_ORIGINS). User handle = random 32 B per account (`users.passkey_handle`); handle and sign counter checked on sign-in. Max 10 per account. Security events + notifications PASSKEY_ADDED/REMOVED (inbox codes, digest lines). Migration **0039_passkeys**; both collections in OWNED_BY_USER_ID; `challenge` left out of exports. `user_logged_in.method` gains `passkey` (both events.json). SPA: `util/webauthn.js` (JSON ↔ WebAuthn, native parse/toJSON when available), `util/api/passkey.api.js`, `useAuth().loginWithPasskey`, "Sign in with a passkey" in Login (shown only with WebAuthn), Settings → Security → Passkeys (`components/Passkeys.js`: add with reauth, name, rename, remove). Tests: `backend/test/test_passkeys.py` (software P-256 authenticator: tampered origin/RP/UV/counter/signature/handle, replay, limits), `frontend …/passkeys.test.js`. **Verified in a browser:** Chromium + CDP virtual platform authenticator (internal, resident key, UV) against the API from source (mongomock) and the Vite SPA: password login → add passkey → log out → "Sign in with a passkey" → signed in, settings shows "last used". Not done: re-authentication with a passkey (reauth still asks for the password / Google), conditional UI (passkey autofill), and `make lock-embeddings` (the worker's embeddings lock lacks webauthn; harmless, `webauthn` is imported lazily inside the API handlers only).

## Value

Passwordless, phishing-resistant sign-in.

## Acceptance criteria

- [x] Login with a platform authenticator works locally

