# CoreSync MVP: Review Overview

Reviewed. Covers `backend/src` (Flask + MongoDB API) and `frontend/coresync` (React SPA).

| File | Contents |
|------|----------|
| `01-backend-improvement-plan.md` | 21 coding issues (BE-01…BE-21) and 8 non-coding issues (BE-22…BE-29), a phased roadmap, and the test suite |
| `03-cookie-session-plan.md` | Moving the login token out of browser storage: httpOnly refresh cookie plus in-memory access token (implemented) |
| `02-frontend-improvement-plan.md` | 16 coding issues (FE-01…FE-16) and 6 non-coding issues (FE-17…FE-22), a phased roadmap, and the test suite |

## Top 10, in fix order

> **Frontend: every coding issue (FE-01…FE-16) is fixed.** Also done: the Vite/Vitest migration and moment→date-fns (FE-15, FE-19), plus httpOnly cookie sessions (plans/03). Remaining FE work: CSP, i18n, UX polish and deployment (FE-17, 18, 20–22).
>
> **Backend: every coding issue (BE-01…BE-21) and the security/ops items BE-22, 23 and 25 are fixed.** Still open: BE-24 (`git init`) and BE-26 to 29 (platform work).

1. **BE-22 / FE-17: configuration in code and an open debugger.** `debug=True` on `0.0.0.0` exposes the Werkzeug debugger (remote code execution). Move config to the environment.
2. **BE-01: every empty list response is corrupted** (`"[]"` is treated as a `(body, status)` tuple). Every new user hits this on first load.
3. **BE-02: `python main.py` starts an app with only `/ping`**, because of circular imports.
4. **BE-15: account pre-hijacking and Facebook token substitution.** Fix email verification, server-side `source`, the FB `debug_token` check, and case-insensitive unique emails.
5. **BE-05 + FE-04: marking a goal achieved wipes its deadline**, and any partial PATCH un-achieves goals.
6. **BE-07: the report crashes** for goals created without min/mid/max.
7. **BE-08: missing ids return 500, and user deletion fails after deleting the user's data.**
8. **FE-01 / FE-02: reminders are saved an hour late, and "Bi-weekly" is saved as "daily"** (three different spellings of the rule across FE and BE).
9. **FE-07: the API layer ignores HTTP status and never shows server error messages.**
10. **FE-08: session timing is inconsistent (5 min vs 45 min), the refresh is lost on reload, and the Google ID token is logged to the console.**

## Test suites

| | Tooling | Result | Coverage |
|-|---------|--------|----------|
| Backend | pytest, mongomock, freezegun, ruff | 328 passed, 0 known-bug guards left | 99.5% lines |
| Frontend | Vitest 2 + jsdom, React Testing Library, ESLint | 362 passed, 0 known-bug guards left | 99% lines / 95% branches |

**Known-bug convention.** Tests describe the *correct* behaviour. Tests for open bugs are tagged with the plan ID: `@known_bug("BE-xx")` (strict xfail) or `knownBug('FE-xx')`. They pass while the bug exists and **fail once it is fixed**, which is the reminder to remove the tag. That keeps the plans and the code from drifting apart.

```bash
# backend
cd backend && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest --cov --cov-config=.coveragerc

# frontend
cd frontend/coresync && npm ci && npm run test:coverage   # Vitest
```

## Changes made to the project (tests and tooling only, no app code changed)
- `backend/requirements.txt`, `requirements-dev.txt`, `pytest.ini`, `.coveragerc`, `backend/test/*`, `backend/.venv/` (local virtualenv)
- `frontend/coresync/package.json`: added `test:ci` and `test:coverage` scripts and a `jest` block (transform the ESM `@uidotdev/usehooks`, coverage scope)
- `frontend/coresync/src/setupTests.js` (mocks and env), `src/test-utils/`, `src/__tests__/*`
- Removed the CRA boilerplate `src/App.test.js` (it looked for "learn react" and always failed)

## Recommended next steps
- `git init` before any fixes (the folder is not under version control) and add CI that runs both suites (BE-24, FE-15).
- Work through each plan's Phase 0 → Phase 1. Each fix already has tests: when it lands, its known-bug tests fail until you remove the tag.
