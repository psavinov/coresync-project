# Metrics: after

```
commit 07b6528
radon 6.0.1 · vulture 2.16
cloc 2.12 · jscpd 5.4.3 · knip 6.54.0 · madge 8.0.0
node v24.14.0 · python 3.12.8
```

## Size (hand-written code; see SCOPE.md for exclusions)

| Area | Files | Code LOC | Comment LOC |
|---|--:|--:|--:|
| backend-src | 297 | 21400 | 3081 |
| backend-test | 190 | 15733 | 571 |
| frontend-src | 279 | 21693 | 1820 |
| frontend-test | 133 | 10744 | 170 |
| frontend-e2e | 18 | 760 | 75 |
| scripts | 29 | 4666 | 232 |

## Complexity

- Backend functions with cyclomatic complexity > 10: **122** of 1806 (> 20: 17); average 3.98
- Frontend functions with complexity > 10: **37** of 2359 (> 20: 9); average 2.05

### Backend: top 30 functions

| CC | Function |
|--:|---|
| 49 | `backend/src/report/insights.py:26 build` |
| 44 | `backend/src/social/matching.py:192 recompute_for` |
| 43 | `backend/src/analytics/metrics.py:146 compute_day` |
| 42 | `backend/src/api_docs/openapi.py:298 _Builder.operation` |
| 30 | `backend/src/data_import/service.py:121 plan` |
| 28 | `backend/src/ai/evals/situations.py:128 build_context` |
| 26 | `backend/src/ai/rules.py:81 RulesProvider._weekly_summary` |
| 25 | `backend/src/api_docs/openapi.py:179 _Facts.visit_Call` |
| 25 | `backend/src/ai/evals/rubric.py:114 grounded` |
| 24 | `backend/src/webhooks/service.py:235 deliver` |
| 24 | `backend/src/controller/user_controller.py:55 create_user` |
| 24 | `backend/src/controller/profile_controller.py:124 preview_card` |
| 23 | `backend/src/experiments/stats.py:52 analyse` |
| 22 | `backend/src/social/matching.py:89 load_match_profiles` |
| 22 | `backend/src/report/insights.py:86 focus_insight` |
| 22 | `backend/src/experiments/service.py:56 results` |
| 21 | `backend/src/data_import/parser.py:100 parse` |
| 20 | `backend/src/support/service.py:68 create_ticket` |
| 20 | `backend/src/suggestions/models.py:112 validate_catalogue` |
| 20 | `backend/src/calendar_feed/ics.py:83 build_calendar` |
| 19 | `backend/src/suggestions/personal.py:157 action_suggestions` |
| 19 | `backend/src/social/eligibility.py:54 check` |
| 19 | `backend/src/controller/profile_controller.py:70 update_profile` |
| 19 | `backend/src/auth/reauth.py:46 reauth` |
| 18 | `backend/src/social/load_test.py:154 main` |
| 18 | `backend/src/report/retention.py:30 apply_user` |
| 18 | `backend/src/report/compare.py:20 diff` |
| 18 | `backend/src/notifications/digests.py:86 send_digest` |
| 18 | `backend/src/controller/user_controller.py:124 update_user` |
| 17 | `backend/src/support/controller.py:38 create_widget_ticket` |

### Frontend: top 30 functions

| CC | Function |
|--:|---|
| 49 | `src/util/api/client.js:127 Async function 'request'` |
| 46 | `src/canvas/MyCoreSync.js:38 Function 'MyCoreSync'` |
| 40 | `src/canvas/ActionEditor.js:50 Function 'ActionEditor'` |
| 33 | `src/components/Header.js:48 Function 'Header'` |
| 29 | `src/canvas/ValueEditor.js:19 Function 'ValueEditor'` |
| 27 | `src/components/Login.js:19 Function 'Login'` |
| 24 | `src/routes/CanvasRoute.js:35 Function 'CanvasShell'` |
| 24 | `src/canvas/OnboardingWizard.js:124 Function 'OnboardingWizard'` |
| 21 | `src/canvas/GoalEditor.js:24 Function 'GoalEditor'` |
| 19 | `src/components/profile/CommunitySetup.js:28 Function 'CommunitySetup'` |
| 18 | `src/context/NotificationsContext.js:90 Async function 'connect'` |
| 18 | `src/canvas/GoalDetail.js:104 Function 'GoalDetail'` |
| 17 | `src/routes/routeTitles.js:32 Function 'routeKey'` |
| 17 | `src/report/Compare.js:67 Function 'CompareSection'` |
| 17 | `src/canvas/GoalSharpen.js:30 Function 'GoalSharpen'` |
| 16 | `src/util/sse.js:12 Method 'push'` |
| 16 | `src/components/profile/SocialPrivacySettings.js:36 Function 'SocialPrivacySettings'` |
| 15 | `src/report/ReportHistory.js:62 Function 'ReportHistory'` |
| 15 | `src/components/profile/PreviewCard.js:7 Function 'PreviewCard'` |
| 15 | `src/components/TwoStepVerification.js:93 Function 'TwoStepVerification'` |
| 15 | `src/components/AccountSecurity.js:108 Function 'describeAgent'` |
| 15 | `src/canvas/TodayView.js:85 Function 'TodayView'` |
| 14 | `src/context/NotificationsContext.js:160 Arrow function` |
| 14 | `src/components/Signup.js:61 Arrow function` |
| 13 | `src/components/shell/ValuesSidebar.js:61 Arrow function` |
| 13 | `src/components/reauth/ReauthDialog.js:19 Function 'ReauthDialog'` |
| 13 | `src/components/common/Combobox.js:51 Arrow function` |
| 12 | `src/report/ReviewPage.js:33 Function 'ReviewPage'` |
| 12 | `src/i18n.js:50 Function 'detectLanguage'` |
| 12 | `src/components/community/Chat.js:198 Async arrow function` |

### Backend: lowest maintainability index (radon mi)

| MI | File |
|--:|---|
| 14.3 | `backend/src/api_docs/openapi.py` |
| 28.6 | `backend/src/ai/evals/rubric.py` |
| 30.5 | `backend/src/rbac/admin_controller.py` |
| 34.7 | `backend/src/migrations/runner.py` |
| 35.4 | `backend/src/data_import/service.py` |
| 36.1 | `backend/src/webhooks/service.py` |
| 36.5 | `backend/src/controller/user_controller.py` |
| 37.8 | `backend/src/suggestions/personal.py` |
| 37.8 | `backend/src/webhooks/controller.py` |
| 37.8 | `backend/src/auth/mfa.py` |

## Hotspots: churn × complexity, top 20

Churn = commits touching the file; complexity = sum of (CC − 1) over its functions.

| # | File | Churn | Complexity | Lines | Score |
|--:|---|--:|--:|--:|--:|
| 1 | `backend/src/config.py` | 26 | 76 | 299 | 1976 |
| 2 | `frontend/coresync/src/canvas/MyCoreSync.js` | 26 | 64 | 156 | 1664 |
| 3 | `frontend/coresync/src/components/Header.js` | 23 | 71 | 283 | 1633 |
| 4 | `backend/src/controller/user_controller.py` | 22 | 66 | 250 | 1452 |
| 5 | `frontend/coresync/src/canvas/ActionEditor.js` | 19 | 65 | 390 | 1235 |
| 6 | `frontend/coresync/src/util/api/client.js` | 17 | 60 | 208 | 1020 |
| 7 | `backend/src/auth/auth_controller.py` | 20 | 50 | 294 | 1000 |
| 8 | `backend/src/api_docs/openapi.py` | 5 | 154 | 462 | 770 |
| 9 | `frontend/coresync/src/canvas/GoalEditor.js` | 17 | 38 | 296 | 646 |
| 10 | `frontend/coresync/src/report/ReportPage.js` | 15 | 42 | 260 | 630 |
| 11 | `frontend/coresync/src/canvas/ValueEditor.js` | 14 | 43 | 211 | 602 |
| 12 | `frontend/coresync/src/components/Settings.js` | 22 | 26 | 273 | 572 |
| 13 | `backend/src/controller/action_controller.py` | 15 | 37 | 222 | 555 |
| 14 | `frontend/coresync/src/routes/CanvasRoute.js` | 23 | 24 | 105 | 552 |
| 15 | `frontend/coresync/src/components/AccountSecurity.js` | 12 | 46 | 275 | 552 |
| 16 | `frontend/coresync/src/components/Login.js` | 14 | 37 | 176 | 518 |
| 17 | `backend/src/app_factory.py` | 49 | 10 | 182 | 490 |
| 18 | `backend/src/controller/goal_controller.py` | 14 | 33 | 175 | 462 |
| 19 | `backend/src/auth/sessions.py` | 9 | 47 | 279 | 423 |
| 20 | `frontend/coresync/src/components/Signup.js` | 14 | 30 | 217 | 420 |

## Duplication (jscpd, ≥ 60 tokens)

| Scope | Clones | Duplicated lines | % |
|---|--:|--:|--:|
| backend | 2 | 15 | 0.06 |
| backend-tests | 1 | 6 | 0.03 |
| frontend | 9 | 85 | 0.45 |
| frontend-tests | 15 | 118 | 0.97 |

## Dead-code candidates (unverified)

- vulture (≥ 60 % confidence): **413** candidates (2 at 100 %, 0 unused imports)
- knip: unused files: **10**, unused exports: **6**, unused dependencies: **3**, unlisted/unresolved: **2**

## Import graph

- Backend: 265 modules · module cycles (top-level imports): **1** · cycles counting function-level imports: 3 (largest 99 modules) · function-level imports: 210 · packages in one top-level cycle: 18
- Frontend: 224 modules · circular chains: **0**
- Backend fan-in top 5: `util.time_util` 107, `db.connection` 70, `util.http` 57, `decorator.returns_json` 47, `util.rate_limit` 36
- Backend fan-out top 5: `app_factory` 64, `controller.user_controller` 25, `controller.report_controller` 21, `social.invites` 21, `controller.action_controller` 20
- Frontend fan-in top 5: `context/AuthContext.js` 64, `components/common/Icon.js` 42, `util/api/client.js` 24, `util/dates.js` 21, `components/feedback/FeedbackProvider.js` 20
- Frontend fan-out top 5: `App.js` 30, `components/Header.js` 20, `components/Settings.js` 19, `report/ReportPage.js` 19, `canvas/ActionEditor.js` 18

## Build and runtime

- Budget line: `CSS 34.6 KB gzip (budget 35.0 KB; vendor widgets 1.3 KB) · fonts per page 90.8 KB (budget 120.0 KB; 173.9 KB shipped in total) · initial JS 180.0 KB gzip (budget 250.0 KB)`
- All emitted JS 1247.5 KB gzip in 84 files · CSS 36.3 KB gzip
- Largest chunks (gzip): `assets/dist-C7FaPZRU.js` 601.1 KB, `assets/dist-B4vz-Bho.js` 220.5 KB, `assets/index-CMAwHgAT.js` 179.2 KB, `assets/CanvasRoute-ChIZC0qq.js` 43.5 KB, `assets/index-Bcj38rEs.css` 29.4 KB
- Backend suite: 128.9 s (2094 passed, 4 skipped, 1 warning in 127.13s (0:02:07)) · frontend suite: 25.1 s (Test Files  129 passed (129) · Tests  1275 passed (1275)) · backend `import app_factory`: 0.2 s
