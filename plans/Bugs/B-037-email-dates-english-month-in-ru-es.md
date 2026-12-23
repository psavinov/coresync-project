# B-037 · Russian and Spanish emails show dates with English month names ("31 Aug 2028")

| Field | Value |
|-------|-------|
| **ID** | B-037 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Backend · email (`util/retention.py`, `auth/email_change.py`, `auth/password_reset.py`, `auth/security_alerts.py`) |
| **Found in** | Simplification CS-02 (job snapshot on a seeded DB: the Russian retention warning) |
| **Related tasks** | CS-02, I-11.02, I-11.12, SF-007 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed in ee66cd9. `util.time_util.format_email_date(value, lang, with_time=False)` with CLDR abbreviated months (ru genitive: "31 авг. 2028", es "31 ago 2028"); en output unchanged ("31 Aug 2028, 14:03 UTC"), unknown languages fall back to en. Used at all five call sites. Tests: `test_email_dates.py`, `test_mfa.py::test_factor_change_email_date_is_in_the_account_language`; the retention job snapshot updated (only its subject line changed). `make verify-no-change` green.
- Found while building the CS-02 safety net; not fixed there (no functional change in the simplification plan). The current output is pinned in `backend/test/snapshots/jobs/retention.json` and the email snapshots: update them in the fix commit.

## Description

Dates in transactional emails are formatted with `strftime("%d %b %Y")`, which always gives English month abbreviations. A Russian account gets "Ваш аккаунт CoreSync будет удалён 31 Aug 2028"; the same happens in the time line of password-changed, email-change, new-login and sign-in-method emails ("09 Dec 2026, 14:03 UTC") in ru and es.

## Steps to reproduce

1. Russian account, inactive for 18+ months; run `jobs.retention.apply_retention`.
2. The warning email's subject and body show "31 Aug 2028".

## Expected

Month names in the email's language ("31 авг. 2028" / "31 ago 2028", or a numeric date), consistent across all templates.

## Analysis

Five call sites: `util/retention.py:73`, `auth/email_change.py:37`, `auth/password_reset.py:25`, `auth/security_alerts.py:56` and `:93`. One helper `format_email_date(dt, lang, with_time=False)` (Babel is not a dependency: a small month table per language is enough) used by all five; snapshots updated.

## Acceptance criteria

- [x] ru/es emails show localized (or numeric) dates; en unchanged
- [x] Snapshot tests updated with the new output
