# Hotspot top 20 (CS-01 baseline, commit 835b70b)

Files changed most **and** most complex (churn = commits; complexity = Σ(CC−1)). Later tasks start here; each row names the task that owns it. Full lists: `baseline/SUMMARY.md`.

| # | File | Churn | Cx | Lines | Owner task | Why it's hot |
|--:|---|--:|--:|--:|---|---|
| 1 | `backend/src/config.py` | 24 | 76 | 283 | CS-08 / CS-17 | `_validate` CC 34: one function validating every env var |
| 2 | `frontend/coresync/src/canvas/MyCoreSync.js` | 26 | 64 | 156 | CS-11 / CS-13 | component CC 46 |
| 3 | `frontend/coresync/src/components/Header.js` | 22 | 71 | 283 | CS-11 | component CC 33, fan-out 20 |
| 4 | `backend/src/controller/user_controller.py` | 22 | 66 | 250 | CS-06 / CS-08 | `create_user` CC 24, fan-out 25 |
| 5 | `frontend/coresync/src/canvas/ActionEditor.js` | 15 | 70 | 459 | CS-11 / CS-12 | CC 40; cycle with `ActionSuggestions.js` |
| 6 | `backend/src/auth/auth_controller.py` | 20 | 50 | 294 | CS-08 | login variants |
| 7 | `frontend/coresync/src/util/api/client.js` | 13 | 60 | 198 | CS-12 | `request` CC 49 |
| 8 | `backend/src/api_docs/openapi.py` | 5 | 154 | 462 | CS-08 (P3: low churn) | `_Builder.operation` CC 42 |
| 9 | `frontend/coresync/src/report/ReportPage.js` | 15 | 42 | 260 | CS-11 | fan-out 19 |
| 10 | `frontend/coresync/src/canvas/GoalEditor.js` | 16 | 38 | 307 | CS-12 | editor pattern shared with Value/Action editors |
| 11 | `frontend/coresync/src/canvas/ValueEditor.js` | 13 | 43 | 222 | CS-12 | same |
| 12 | `backend/src/controller/action_controller.py` | 15 | 37 | 222 | CS-07 | CRUD controller pattern |
| 13 | `frontend/coresync/src/components/AccountSecurity.js` | 12 | 46 | 275 | CS-11 | |
| 14 | `frontend/coresync/src/components/Settings.js` | 21 | 26 | 279 | CS-11 | fan-out 18 |
| 15 | `frontend/coresync/src/routes/CanvasRoute.js` | 22 | 24 | 105 | CS-13 | `CanvasShell` CC 24 |
| 16 | `backend/src/app_factory.py` | 49 | 10 | 182 | CS-06 | fan-out 64: registers everything |
| 17 | `frontend/coresync/src/components/Login.js` | 13 | 37 | 179 | CS-11 / CS-13 | CC 27 |
| 18 | `backend/src/controller/goal_controller.py` | 13 | 35 | 180 | CS-07 | CRUD controller pattern |
| 19 | `backend/src/auth/sessions.py` | 9 | 47 | 279 | CS-08 | |
| 20 | `backend/src/controller/report_controller.py` | 14 | 29 | 197 | CS-07 | |

High complexity but low churn (leave unless touched): `report/insights.py:build` (49), `social/matching.py:recompute_for` (44), `analytics/metrics.py:compute_day` (43).
