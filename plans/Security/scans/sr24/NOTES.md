# SR-24 pentest notes:

Targets: everyday local stack (`docker compose`, `DEV_MODE=true`, API :8000, web :8080, rate limits on) for manual
tests; isolated E2E stack (`coresync-e2e`, rate limits off) for ZAP. Accounts: throwaway `pt-a`, `pt-b` (seeded
by `seed.py`, deleted afterwards), ZAP's own seeded user. No production or third-party systems touched.

## 1. ZAP (`make zap` = `scripts/zap-scan.sh`, `ZAP_MAX_MINUTES=10`)

- **Baseline (SPA, passive):** 0 FAIL; Low/Info only: CSP notices, COEP/COOP (accepted in `rules.tsv`), timestamp
  disclosure, cacheable content. Same as SR-03. Report: `zap-baseline-web.{json,md}`.
- **Active API scan (authenticated, user role):** 18 active rules finished with **0 alerts**: path traversal, RFI,
  source-code disclosure, Shellshock, Heartbleed, CVE-2012-1823 RCE, external redirect, SSI, reflected and persistent
  XSS, SQL injection (+ MySQL/HSQL/Oracle/PostgreSQL timing): ~7 300 requests. ZAP then **crashed in the DOM XSS
  rule (40026)**: it launches a browser inside the container, which fails (`Failed to configure ZAP extension on
  browser launch` → proxy reset → exit 3). The remaining rules (NoSQL/command injection, XXE, SSTI, …) didn't run.
  `build/security/zap/api.*` are run, not this one. Log: `zap-scan.log`.
- **Full authenticated API active scan (re-run, after the owner approved setting rule 40026 DOM XSS to IGNORE):**
  113 rules PASS, 0 FAIL. Includes SQLi (all timing variants), OS command injection (+ time-based), SSTI (+ blind),
  server-side code injection, path traversal, CRLF, XPath/XSLT/SOAP injection, reflected/persistent XSS. Triage of
  everything above Informational, **all false positives or by design**:
  - 10062 PII Disclosure (High): a 14-digit run inside a random hex `request_id` of a 401 body passed the Luhn check
    ("Maestro"). No card data exists in the product. This is the only alert that fails `make zap`'s High gate, and it
    can come back at random → scoped out for the API in `rules.tsv` (owner-approved); re-run: 114 PASS, 0 FAIL, gate passes (`zap-api-scan-2.log`).
  - 10023/90022 "Internal Server Error" on `/openapi.json` (200 OK): the spec documents 500 responses as text.
  - 10055 CSP (wildcard, no fallback, `style-src 'unsafe-inline'`) on `/docs`: the Redoc page has its own CSP;
    API docs are on by default only in dev mode (`API_DOCS`), off in production.
  - 100000 server errors: `/auth/fb` 503 = Facebook login not configured (by design).
  - COEP, timestamps, unexpected content types: as in `rules.tsv` / earlier triage.
  Reports: `zap-api.{json,md}`, `zap-api-scan.log`.
- Staff roles weren't ZAP-scanned; staff gates per role are covered by the router-wide authorization matrix test
  (`fd2187a`, SR-06) and the manual probes below.

## 2. Manual probes (`probe.py`, 58 checks)

| Area | Checks | Result |
|---|---|---|
| BOLA/IDOR | A's token on B's values, goals, actions, export, consents, sessions, profile, inbox, reports, check-ins, PATCH user; B's value id under A's path (PATCH); goal created under A pointing to B's value | all 403/404; B's data unchanged; cross-tenant parent → 404 |
| Admin surface as a user | errors, flags, metrics, roles | 403 (`admin_denied` logged) |
| Mass assignment | PATCH own user with `role`, `roles`, `email_verified`, `source`, `token_version`, `password`, `analytics_consent`, `ai_opt_in`, `accepted_versions`, `mfa`, `_id` | 200, **none applied** (checked in Mongo) |
| Tokens | `alg: none`, claims changed with the old signature, garbage, empty | 401 |
| Session | access token after `/auth/logout` | 401 "Session has ended" |
| Login fuzz (HTTP Basic) | 5 000-char password, NUL, case/space variants, quote/operator strings, 50 000-char username | 401; huge header → 431 from gunicorn |
| JSON fuzz | operators (`{"$gt": ""}`, `{"$ne": null}`), null, wrong types, 200 000-char strings, 10^30, control/bidi chars, arrays/strings as body | 400 validation errors |
| Query-string operators | `sort[$where]`, `from[$gt]`, negative / 20-digit limits | 200, ignored/clamped |
| `/auth/forgot` fuzz | operators, arrays, null, NUL, booleans, **100 000-char email** | **500 on the long email → SF-040 (fixed)**; others 200/400 |
| CORS | preflight from `https://evil.example` | no ACAO for that origin |

## 3. Top-10 abuse cases (SR-02) and WSTG areas

| Abuse case / area | How tested | Result |
|---|---|---|
| Account takeover via login brute force / credential stuffing | per-IP 10/min + per-account throttle (B-019) | holds; per-account lockout is SF-003 |
| Takeover via reset / email change | reset token single-use, doesn't log in (MFA still applies at login, ASVS V6.4.3 now met); email change needs re-auth + link | holds; enumeration SF-008, no cap SF-014 |
| Read another user's special-category data | BOLA probes above + authz matrix test | holds |
| Staff abuse / privilege escalation | admin endpoints as user, mass assignment | holds |
| Session theft replay | logout revokes; refresh rotation + replay detection (unit tests, B-029) | holds |
| Injection (NoSQL/regex/template) | fuzz above, ZAP SQLi/SSI/XSS rules | holds except SF-040 |
| SSRF via webhooks | unit tests + SR-07 review | DNS rebinding window SF-011 |
| Social harassment / evasion | SR-12 review | SF-015, SF-017 |
| Mail spoofing into support | SR-14 | SF-019 |
| Data exfiltration via logs/backups | SR-16/20 | SF-001, SF-023, SF-033 |

## 4. Bug regressions B-017…B-029

284 tests in the files that name these bugs pass (bounces, email verification/change, hardening, complaints,
ASVS gaps, token audience, password hashing, cookies, body ids, data-store auth, cookie sessions). B-017: the
`ADMIN_EMAILS` path no longer exists (RBAC grants by user id, `rbac/admin.py`). B-025: accepted by the owner
(no idle timeout). Full backend suite: 2065 passed.

## 5. ASVS 🟨/❌ re-test

❌ V7.4.5 (staff can't end a user's sessions) = SF-005, still open. Of the 42 🟨: V6.4.3 now ✅ (reset doesn't
bypass MFA); V15.3.2 still 🟨 (Facebook Graph calls follow redirects; dormant, SF-004); V7.5.2 still 🟨 (ending
sessions needs no re-auth; protective action, low risk). The rest are documentation or production-deployment items
(TLS between containers, cipher list, vault, egress allowlist, log shipping) that can't be re-tested on a local
stack; they stay 🟨 and are tracked in the sheet and SF-029/SF-033.

## 6. Chaining Lows

- SF-008 (enumeration) + SF-003 (per-account lockout) + SF-014 (no mail cap): find registered emails, then keep
  them locked out of password login and flood them with security mail. Availability/harassment only; Google and
  passkey login still work; stays **Medium** (no takeover).
- SF-001 (URL tokens in access logs) + SF-033 (no rotation/shipping) + host access: calendar-feed and unsubscribe
  tokens readable from logs → action titles (special-category risk). Needs operator/host access; stays **Medium**.
- SF-011 (webhook DNS rebinding) + SF-028 (Postfix trusts private ranges): an HTTP POST to postfix:25 is rejected
  (Postfix drops sessions that send HTTP verbs, `smtpd_forbidden_commands`), Mongo/Redis need credentials, the
  API's admin routes need a staff token → **no SSRF chain** to mail relay or data stores.
- SF-019 (spoofed support mail) + staff workflow: a ticket linked to someone else's account could social-engineer
  staff; staff tooling can't change a user's email or password, so impact depends on support procedure → stays Low,
  note in the support runbook.
- **No combination reaches High.**
