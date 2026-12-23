# Security & data-privacy review: plan

**Status:** review done and signed off ([REPORT.md](REPORT.md)); a few findings are still open · **Tracker:** [`Security-Review.md`](Security-Review.md) (generated)

## Why

Plan 13 (I-13.01…I-13.20) built the security and privacy controls, and the I-13.15 ASVS L2 self-assessment checked them once. Since then AI coach (16), analytics/flags (14), mobile API (15), inbound email and passkeys shipped. This review is an independent, end-to-end pass over the **whole product as built**: it re-verifies earlier claims instead of trusting them, covers the new features, and adds a dedicated **data-privacy** track because the product holds special-category data (values and goals can reveal health, religion, sexuality, family) and matches people on it.

## Goals

1. Find and fix security weaknesses before public launch / investor due diligence.
2. Prove that personal data is minimised, protected, retained only as stated, and that users' GDPR rights work completely.
3. Leave durable artifacts: route + data inventory, authorization matrix test, refreshed threat model, ASVS delta, risk register, repeatable scanner targets.

## Principles

- **Plan first, code later:** each review task lists *angles and questions*; the code is read only when the task is worked.
- **Evidence over assumption:** an item is ✅ only with evidence (test, request/response, config line). Earlier docs (threat model, ASVS sheet, RoPA) are inputs, not proof.
- **In-house and open-source tooling** (ZAP, Semgrep, Bandit, gitleaks, Trivy, testssl.sh…). Paid tools or an external pentest only with the owner's consent (plan 13 policy).
- **Findings are separate from reviews:** a review produces zero or more findings; each finding is fixed, accepted or rejected explicitly.
- **Fix small things inline only if trivial**; anything else becomes a finding with its own fix + regression test.

## Review angles (25 tasks, 7 phases)

| Phase | Tasks | Angle |
|-------|-------|-------|
| **P0 · Prep & baseline** | SR-01 inventory & data map · SR-02 threat model refresh (STRIDE + LINDDUN) · SR-03 automated scans | Know what we protect; get cheap broad signal first |
| **P1 · Identity & access** | SR-04 authentication · SR-05 sessions/tokens/CSRF · SR-06 authorization/RBAC/IDOR | Who you are, how long you stay, what you may touch |
| **P2 · Application surface** | SR-07 injection/XSS/SSRF · SR-08 API surface · SR-09 frontend/browser · SR-10 business logic & abuse | Every input, every output, every workflow |
| **P3 · Feature deep dives** | SR-11 AI coach/LLM · SR-12 social · SR-13 billing · SR-14 notifications/SSE/email · SR-15 files/exports | Feature-specific risks |
| **P4 · Platform & operations** | SR-16 crypto/at-rest/in-transit · SR-17 secrets/config · SR-18 supply chain · SR-19 infra/containers · SR-20 logging/monitoring/IR | Below the app |
| **P5 · Data privacy (GDPR)** | SR-21 data lifecycle & rights · SR-22 third parties/telemetry/cookies/transfers · SR-23 privacy by design & transparency | Lawful, minimal, honest |
| **P6 · Verify & close** | SR-24 dynamic testing & manual pentest · SR-25 report, risk register, retest, sign-off | Attack the running system; decide |

Suggested order: P0 → P1 → (P2, P4, P5 in any order) → P3 → P6. SR-03 can run in parallel with SR-01/02. Estimate ≈ **16.5 review-days**, excluding remediation.

## Standards used

OWASP ASVS 5.0 L2 (existing sheet `docs/security/asvs-l2.md`), OWASP WSTG, OWASP API Security Top 10 (2023), OWASP Top 10 for LLM Applications (2025), STRIDE + LINDDUN, CIS Docker Benchmark, GDPR (Art. 5, 6, 9, 12–22, 25, 28, 30, 32–35, 44–49), Spanish LOPDGDD/LSSI, EU AI Act Art. 50, EU DSA, PCI DSS SAQ A.

## Rules of engagement

- Test only the **local stack** (or a staging stack the owner names), never production or third-party systems beyond their test modes (Stripe test mode, Google test client).
- Use seeded test accounts per role (anon, user A, user B, premium, moderator, admin). No real user data in tests, fixtures or notes.
- **Never paste secret values or real personal data** into findings or scan outputs: redact (`sk_live_…REDACTED`). [`plans/`](../README.md) is in git, so anything written here is shared with everyone who can read the repository.
- No DoS/load testing beyond simple rate-limit checks.
- A secret found in git history counts as exposed: rotate it.

## Severity (findings)

| Severity | Meaning | Fix target |
|----------|---------|------------|
| **Critical** | Remote, unauthenticated or trivial compromise of accounts/data; special-category data exposed at scale | Immediately; blocks launch |
| **High** | Authenticated user can access/modify others' data, bypass MFA/payment, or a legal breach of GDPR basics | Before launch |
| **Medium** | Needs unusual conditions or chaining; defence-in-depth gap with real impact; privacy non-compliance with limited impact | Within the review cycle |
| **Low** | Hardening, best practice, minor information leak | Backlog |
| **Info** | Observation, no direct risk | Optional |

Use CVSS 4.0 or a short likelihood × impact note in the finding to justify the level.

## Workflow

1. Pick the next review task (respect **Depends on**); set **Status** 🟨 and fill **Resume notes** when pausing.
2. Walk the **Review checklist**; tick or write `N/A: reason`.
3. Each confirmed issue → copy `_TEMPLATE-finding.md` to `Findings/SF-NNN-<slug>.md` (next free number), link it in the review's Findings table.
4. Tick the review's **Progress tracker** steps; run `python3 plans/Security/sync-security.py` to rebuild [`Security-Review.md`](Security-Review.md).
5. Fixes: commit as `[SF-NNN] <summary>` (per CLAUDE.md), with a regression test. Decisions not to fix → status ⚪ Accepted with owner + rationale + review date.
6. SR-25 closes the cycle with `REPORT.md` and the risk register.

## Layout

```
Security/
  README.md                 this plan
  Security-Review.md        generated tracker (don't edit)
  sync-security.py          rebuilds the tracker
  _TEMPLATE-review.md       new review task
  _TEMPLATE-finding.md      new finding
  SR-NN-<slug>.md           review tasks (25)
  Findings/SF-NNN-<slug>.md findings
  inventory/, scans/<date>/ outputs of SR-01 / SR-03 (created when worked)
  REPORT.md                 final report (SR-25)
```
