# I-13.10 · Versioned consents and re-consent prompt

| Field | Value |
|-------|-------|
| **ID** | I-13.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-05.14 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Current versions in config; middleware flags outdated consent
- [x] 2. Re-consent modal; sign-up records terms + marketing consents
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Versions: `auth/consents.py` `DEFAULT_VERSIONS` (all `YYYY-MM`), override with `CONSENT_VERSIONS` (JSON) — bump e.g. `CONSENT_VERSIONS={"terms": "YYYY-MM"}` when a legal text changes.
- Flagging: granting `terms`/`privacy` writes `users.accepted_versions.<kind>`; `outdated_consents(user)` compares with the current versions. Every session-shaped response (login, refresh, Google/FB, sign-up, change password, PATCH /users) carries `consent_required: [...]` via `auth_controller.user_json_with_flags`, so a bump reaches signed-in users at their next token refresh (≤ 15 min). Users from before versioned consents have no `accepted_versions` and are asked once.
- Sign-up records `terms` + `privacy` (granted) and `marketing` (= `subscribed_to_news`) with source `signup`; PATCH /users records a `marketing` consent when `subscribed_to_news` changes.
- FE: `components/ReConsent.js` (static modal mounted in App: links to /terms and /privacy, "Accept and continue" posts each kind with source `reconsent`, or "Log out"); `consentAPICall` in `user.api.js`. Sign-up checkbox now reads "I agree to the Terms of service and Privacy policy".
- Note: /terms and /privacy pages don't exist yet (legal texts are E-13; routes come with I-04.01).

## Value

When the terms or privacy policy change, users are asked to accept the new version, and acceptance is recorded.

## Scope

**Out (other tasks):**

- Legal texts themselves (E-13)

## Acceptance criteria

- [x] Bumping the version prompts all users once (`test_bumping_a_version_prompts_every_user_once`, FE `ReConsent.test.js`)

