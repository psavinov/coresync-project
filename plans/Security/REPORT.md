# Security & data-privacy review 2026: report

**Status:** signed off · **Prepared by:** Claude (review pass) · **Sign-off:** ✅ owner
**Tracker:** [`Security-Review.md`](Security-Review.md) · **Plan:** [`README.md`](README.md)

## 1. Executive summary

**Scope.** The whole product as built on `main`: Flask API, SSE events service, workers, React SPA/PWA,
social matching and chat, in-house AI coach, analytics/flags, mobile token API, passkeys/MFA, webhooks, calendar
feeds, support inbound mail, object storage, Docker/compose, nginx, Postfix, backups, CI, plus a GDPR track. Local
stack only; no production, no third-party systems.

**Method.** 25 review tasks (SR-01…SR-25) against OWASP ASVS 5.0 L2, WSTG, API Top 10, LLM Top 10, STRIDE + LINDDUN,
CIS Docker and GDPR/LSSI. Code review with proofs of concept, open-source scanners (Bandit, Semgrep, gitleaks,
pip-audit, npm audit, Trivy, hadolint, ZAP), a live clean-profile capture of public pages and 58 manual pentest
probes on the running stack.

**Counts:** 40 findings: **0 Critical · 1 High · 7 Medium · 22 Low · 1 Info open**, 9 fixed, 0 accepted.
Every fix has a regression test; the backend suite (2065 tests) passes.

| Severity | Open | Fixed |
|---|---:|---:|
| Critical | 0 | 0 |
| High | 1 | 0 |
| Medium | 7 | 3 |
| Low | 22 | 6 |
| Info | 1 | 0 |

**Top risks.**

1. **SF-039 (High): no privacy policy, terms or cookie notice are published**, yet sign-up and re-consent record
   acceptance of them. Blocks launch.
2. **SF-035 (Medium): social matching on special-category data and the AI coach shipped without a DPIA**; no RoPA.
3. **Account-security notifications and abuse limits (SF-007, SF-008, SF-014):** factor changes not emailed,
   email-change enumeration, no per-recipient cap on security mail.
4. **Operations (SF-001, SF-028, SF-032, SF-033):** URL tokens and ids in access logs, Postfix trusting all private
   ranges, no breach runbook, no alerting or log retention.

**Overall posture.** The application core is strong: object-level authorization held on every route probed and is
enforced by a router-wide matrix test; tokens, sessions, MFA/passkeys, input validation, CSP and secret handling
are solid; no Critical and no exploitable authenticated data-access flaw was found. Privacy engineering is good
(private defaults, explicit versioned consents, a deletion cascade and export with completeness tests). The gaps
are mostly **accountability and operations**: legal documents, DPIA/RoPA, breach process, monitoring, production
hardening. With SF-039 and SF-035 closed and the Medium items fixed or accepted, the product is fit for a public
beta.

## 2. Fixed during the review

| ID | Fix | Commit |
|---|---|---|
| SF-002 | Ended sessions drop push devices and close streams | e44c40a |
| SF-009 | Client-error stack parsing: no cubic backtracking | 806282a |
| SF-010 | 12 MiB body cap, JSON depth guard | e6c8cf2 |
| SF-016 | Discover labels no longer leak hidden values | 186b4c0 |
| SF-022 | IMAP reader verifies certificate and host name | d42105b |
| SF-024 | Production refuses the committed compose secrets | 0c23540 |
| SF-030 | SPA doesn't ship or serve dotfiles | a3530d2 |
| SF-034 | Retention batch no longer starved by warned users | a4980af |
| SF-040 | Over-long email no longer causes a 500 | 9160d34 |

Retest: each fix has a regression test (and SF-022/SF-030/SF-040 were re-checked live). Medium fixes (SF-009,
SF-022, SF-024) were re-verified by their tests in the full suite.

## 3. Decisions on open findings (accepted by the owner)

"Fix" = before public launch unless a date is given; "Accept" = ⚪ with owner, rationale and review date once
confirmed. All proposals below were accepted as written; the ⚪ entries are recorded in their SF files. (later): every finding got a **Fix now** flag in its SF file and the tracker; the ones that can be fixed before rollout were fixed (marked below). SF-037 (unlink) and SF-038 (map on consent) were since decided and fixed.

| ID | Sev. | Proposal | Task / rationale |
|---|---|---|---|
| SF-039 | High | **Fixed** (963eea1); lawyer review still E-13.01/02 | E-13.01, E-13.02, E-13.03 with legal review; include SR-21/22 disclosures and just-in-time notice |
| SF-035 | Medium | **Fix** before social/AI are public | E-13.05 RoPA → E-13.06 DPIA (+ AI addendum) |
| SF-032 | Medium | **In progress**: runbook + register committed (a83d02d); owner fills contacts, joint tabletop | E-13.07 breach runbook (AEPD 72 h, templates, contacts) |
| SF-007 | Medium | **Fixed** (835b70b) | factor changes emailed in en/ru/es |
| SF-008 | Medium | **Fixed** (5a88f6f) | re-auth before the EMAIL_TAKEN check + rate limit |
| SF-014 | Medium | **Fixed** (5a88f6f) | per-account/per-recipient cap on security mail |
| SF-001 | Medium | **Fix** at production setup | route-template access log in gunicorn/proxy, strip query tokens |
| SF-028 | Medium | **Fixed** (d78520a) | `mynetworks` = the compose subnet only, or SMTP AUTH |
| SF-003 | Low | Accept until abuse is seen | lockout limited to password login; Google/passkey/reset unaffected |
| SF-004 | Low | Fix or remove Facebook login before enabling it | dormant, off without config |
| SF-005 | Low | **Fixed** (6ab980f) | I-07.10 admin "end sessions" (ASVS V7.4.5 ❌) |
| SF-006 | Low | Fix | dev toolchain upgrade (vitest/vite) |
| SF-011 | Low | **Fixed** (d222571) | pin resolved IP for the webhook request |
| SF-013 | Low | Accept | limit overrun by a few items via parallel requests; no security impact |
| SF-015 | Low | Fix with SF-017 / DSA work | hash-based re-signup check for suspended emails |
| SF-017 | Low | Fix | E-13.08 DSA statement of reasons |
| SF-018 | Low | Fix | generic reminder subject |
| SF-019 | Low | **Fixed** (3037f84) | require SPF/DKIM pass (Authentication-Results) to link tickets |
| SF-020 | Low | Fix when S3 is used | presigned POST with `content-length-range` |
| SF-021 | Low | Fix | include avatar bytes in export |
| SF-023 | Low | **Fixed** (82618ab) | authenticated encryption (age / AES-GCM), URI via env/file |
| SF-025 | Low | **Fixed** (506e1fd) | multi-key webhook decryption; DB/Redis rotation runbook |
| SF-026 | Low | Fix | CI: hashed installs, SHA-pinned actions, least-privilege token, `make security` gate |
| SF-027 | Low | Fix | digest-pinned base images + Dependabot/Renovate |
| SF-029 | Low | Fix at production setup | hardened prod compose |
| SF-031 | Low | Fix | security-log events for account changes |
| SF-033 | Low | Fix at production setup | alert rules + log rotation/shipping |
| SF-036 | Low | **Fixed** (2cb6447) | TTLs for audit log / orphan tickets; backup pruning < 400 d |
| SF-037 | Low | **Fixed**: unlink, kept anonymized (owner's choice) | `on_withdraw("analytics")` hook |
| SF-038 | Low | **Fixed** with SF-039 (map on consent) | if accepted: review date and cookie-notice disclosure |
| SF-012 | Info | Accept (local development only), review at each compose change | bind to 127.0.0.1 is a one-line change if wanted |

False positives: none open (scanner FPs are triaged in `scans/baseline/SUMMARY.md` and `scripts/zap/rules.tsv`).

## 4. Retest and scanners

- `make security` re-run: gitleaks no leaks, pip-audit clean, Bandit `-lll` clean, npm audit (prod) only the
  allowlisted react-router advisories. Full Bandit: 33 Low / 2 Medium, identical to SR-03 (all triaged FPs).
  Output: `scans/sr25/`. Semgrep, Trivy and hadolint weren't re-run (no code change in their scope since
  SR-03 except two small Python fixes covered by Bandit).
- ZAP: baseline 0 FAIL; full authenticated API active scan (DOM XSS rule 40026 ignored with the owner's approval)
  113 PASS, 0 FAIL; remaining alerts are false positives or by design (SR-24 notes). Rule 10062 (Luhn match in
  random request ids) scoped out for the API with the owner's approval; re-run: 114 PASS, 0 FAIL, gate passes.
- ASVS: V6.4.3 moves to ✅ (password reset doesn't bypass MFA). Sheet updated: ✅ 139 · 🟨 41 · ❌ 1 · N/A 72.

## 5. Keeping it recurring

| Item | State |
|---|---|
| Scanners in `make` | `make security` (in `make check`), `make image-scan`, `make zap` exist. Proposed: `make security-full` (Semgrep with FP baseline, all-deps npm audit, hadolint, Trivy config), see SR-03 |
| Authorization matrix test | in the suite (`fd2187a`): new routes must be public-listed or 401, staff gates per role |
| Deletion/export completeness | in the suite (`test_deletion_completeness.py`): unclassified collections fail |
| CI | SF-026: make CI run `make check` with hashed installs |
| Quarterly review checklist | proposed: rerun SR-03 scanners + `make zap`; review open/accepted findings past their review date; re-check third-party requests on `/` (SR-22 capture script `scans/sr22/capture.mjs`); restore drill (already quarterly); update threat model, RoPA/DPIA, privacy policy |

Threat model updated (LINDDUN rows link SF-035…SF-039). Still to create with the legal work: RoPA and DPIA,
privacy policy (create: SF-039), `docs/privacy/retention.md` (SF-036 rows).

## 6. Owner sign-off

- [x] Decisions in §3 confirmed (SF-003, SF-013, SF-012 recorded as ⚪ with review dates)
- [x] SR-24 ZAP re-run decision made (rule 40026 set to IGNORE)
- [x] ZAP 10062 (PII/Luhn false positive on request ids): scoped out for the API in `rules.tsv` (owner); `make zap` passes
- [x] Report accepted · name: owner
