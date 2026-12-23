# B-025 · No session inactivity timeout: refresh works for 7 days without any activity

| Field | Value |
|-------|-------|
| **ID** | B-025 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · sessions |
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
- **Closed as accepted (owner decision): sessions stay usable for 7 days whether active or not; no separate idle timeout.** Rationale: personal self-reflection app on the user's own devices, 15-minute access tokens, rotating refresh with replay detection, session list + "log out everywhere", new-device emails. Recorded in the threat model (A23) and ASVS V7.1.1/V7.3.1. Revisit for staff sessions with I-13.05.

## Description

Only an absolute limit exists (168 h from login). A device left signed in stays usable for the whole week. **Needs an owner decision** on the idle limit (e.g. 3 days, or 30 days with a shorter absolute limit for staff).

## Steps to reproduce

1. Log in, wait (or move the clock) 5 days without requests, refresh → works.

## Expected

Refresh fails after the documented idle period; the policy is written in the threat model.

## Actual

As described.

## Analysis

Store `last_used_at` on the session (already touched on rotation) and reject refresh after `session_idle_hours`. ASVS V7.1.1, V7.3.1.
