# B-026 · No product-specific word list for password checks

| Field | Value |
|-------|-------|
| **ID** | B-026 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Backend · passwords |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed. `util/passwords.CONTEXT_WORDS` (product name + vocabulary in EN/RU/ES) goes to zxcvbn with the user's name/email on every check. zxcvbn alone still scored `Coresync2026!` at 2 (the pass mark), so `only_context_words()` also refuses passwords that are nothing but context words (incl. name/email parts) once digits, symbols and l33t are stripped → `PASSWORD_TOO_WEAK`. Real phrases containing a product word (`core values guide my week`) pass.
- Frontend meter (`src/util/passwordStrength.js`) passes the same list; `test_frontend_meter_uses_the_same_words` keeps the copies identical. Regression in `test/test_passwords.py`. ASVS V6.1.2 / V6.2.11 → ✅ (✅ 131 · 🟨 48 · ❌ 2).

## Description

zxcvbn gets the user's name and email, but not words like `coresync`, `values`, `goals`.

## Steps to reproduce

1. Sign up with `Coresync2026!` → accepted if zxcvbn scores ≥ 2.

## Expected

A documented list (`util/passwords.CONTEXT_WORDS`) passed to zxcvbn for every check.

## Actual

As described.

## Analysis

Add the list and pass it with the user inputs. ASVS V6.1.2, V6.2.11.
