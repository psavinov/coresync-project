# SR-20 · Logging, monitoring and incident response

| Field | Value |
|-------|-------|
| **ID** | SR-20 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P4 · Platform & operations |
| **Estimate** | 0.5 d |
| **Depends on** | SR-01 |
| **Standards** | ASVS V16 (logging & errors), GDPR Art. 33/34 |
| **Related tasks** | B-021, I-13.17, plan 12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-001, SF-005, SF-031; in progress: SF-032, SF-033.
- Done. SF-031, SF-032, SF-033 open; SF-001 (raw paths in access logs) re-confirmed in the local log sample.

## Objective

We'd notice an attack, could investigate it, and our logs don't become a privacy leak themselves.

## Scope

**In:**

- App logs, security events, audit logs, metrics/alerts, error tracking, breach runbook, security.txt

**Out:** see README rules of engagement.

## Review checklist

- [x] Security events → `coresync.security`: login success/failure/throttle, MFA on/off/recovery, passkeys, re-auth, authz/feature/admin denials, IP allow-list denials, staff role grants; staff actions also in Mongo `audit_log` (hashed IP). **Missing: password change/reset, email change, session revocation, account deletion, rate-limit hits → SF-031**
- [x] No PII/secrets in logs → redaction filter (bearer, JWT, `password=`-style, emails) on every handler; app access log uses an HMAC user hash. Local sample (api, events, worker, scheduler; 8.8k lines): 0 emails, 0 JWTs; gunicorn's own access log carries raw user ids in paths → existing **SF-001**
- [x] Integrity/retention/off-host → stdout JSON logs; retention promised ≤ 30 days "on the host" but compose sets no rotation and nothing ships logs off-host → **SF-033** (production per option: CloudWatch 30 d in C)
- [x] Alerts → only new error fingerprints are emailed; Prometheus has no rules/Alertmanager → **SF-033**
- [x] Breach runbook / tabletop → no incident or breach runbook exists; paper tabletop below stalled at assess/notify → **SF-032**
- [x] security.txt / policy → `/.well-known/security.txt` (RFC 9116, expires, `security@coresync.me`, canonical + policy links) and `/security.html` (reply in 3 working days, 90-day disclosure, safe harbour) served. Whether the inbox exists and is monitored can't be verified from the repo → owner check (SR-25)

### Tabletop (paper)

Scenario: a staff account's password and TOTP are phished; the attacker exports user data through admin routes.

| Step | What exists | Gap |
|---|---|---|
| Detect | `admin_denied` / `login_succeeded` security events, `audit_log` of staff actions, error alert email | no alert on a staff sign-in from a new IP or on bulk admin reads (SF-033) |
| Contain | revoke sessions (`token_version` bump, `sessions.deleteMany` in secret-rotation.md), remove staff role, `ADMIN_IP_ALLOWLIST` | no staff action to end one user's sessions (SF-005); steps scattered across runbooks |
| Assess | `audit_log` (who, what, when, hashed IP), access logs (if still on the host) | no list of which data categories each admin route exposes; log retention unclear (SF-033) |
| Notify AEPD ≤ 72 h | — | no checklist, no owner/DPO contact, no template (SF-032) |
| Notify users (Art. 34) | email sender + in-app notifications exist | no template or decision rule (SF-032) |
| Record (Art. 33(5)) | — | no breach register (SF-032) |

## Method & tools

log grep scripts, Grafana/Prometheus rules review

## Outputs

- Tabletop notes: above
- Findings filed: SF-031, SF-032, SF-033 (SF-001 re-confirmed)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-031](Findings/SF-031-security-log-gaps-account-changes.md) | Account-change and rate-limit events missing from the security log | Low | ⬜ Open |
| [SF-032](Findings/SF-032-no-breach-response-runbook.md) | No personal-data breach runbook (AEPD 72 h, user notice, register) | Medium | ⬜ Open |
| [SF-033](Findings/SF-033-no-security-alerts-log-retention.md) | No alert rules; no log rotation/shipping config | Low | ⬜ Open |

## Summary

**Covered:** security event inventory vs. B-021, log redaction and a local log sample, retention statement vs.
config, Prometheus/Grafana config, runbooks, security.txt and disclosure page, one paper tabletop.

**Solid:** structured JSON logs with request ids, redaction before any handler, hashed user ids in the app access log,
broad auth/authz event coverage, staff audit trail, RFC 9116 security.txt.

**Open:** SF-032 (legal process gap, do before launch), SF-031, SF-033, SF-001. Inbox monitoring of
`security@coresync.me` needs the owner's confirmation.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
