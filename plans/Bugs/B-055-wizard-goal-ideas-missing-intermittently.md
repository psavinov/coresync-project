# B-055 · Setup wizard: one value sometimes gets no suggested goals (only "My own goal" / "Not now")

| Field | Value |
|-------|-------|
| **ID** | B-055 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · setup wizard (`canvas/OnboardingWizard.js` `GoalChoice`, `useGoalSuggestions`) |
| **Found in** | /app/welcome › "Pick a goal for each value" (ONB-006) |
| **Related tasks** | I-04.17 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). Root cause was not the UI: the first suggestion requests of the day race to create the `usage_counters` document; the loser's upsert hit `DuplicateKeyError` and `consume()` reported LIMIT_REACHED (403) although the quota was empty. `consume()` now retries the upsert (up to 3) and refuses only when the counter really is full. Race on the E2E Mongo, 30×8 parallel first requests: 11 refusals before, 0 after. The wizard also no longer presets “Not now” on a failed request: it shows “We couldn't load ideas for this value. Try again”. Tests: `test_lost_creation_race_is_not_a_full_quota`, `test_parallel_first_requests_all_allowed_on_mongo` (needs MONGO_TEST_URI), onboarding.test.js [B-055]. E2E: 28 fresh wizard runs, all three values got ideas every time.

## Description

On the goal step, about 1 run in 5 one of the three values shows no suggested goals and is preset to "Not now", although its catalogue value has 10 goal templates.

## Steps to reproduce

1. New account › Let's start › pick Health, Family, Knowledge › Next › Next.
2. Wait 3 s and count the radios in each group; repeat with fresh accounts.

## Expected

Every catalogue value shows up to 5 suggested goals each time.

## Actual

5 runs: 4× all three groups had 7 radios; 1× "Family" had only 2 (My own goal, Not now [checked]). All three `GET /users/<id>/suggestions/goals?value_id=…&limit=5` answered 200 with items.

## Analysis

Likely a race in `GoalChoice`: the effect presets `{kind: NONE}` when `ideas` resolves empty (or a stale/aborted response sets `[]`), and once `pick` is set the later ideas never replace it. Check `useGoalSuggestions` for shared state/abort between the three parallel requests, and only preset NONE when the request really returned no items.

## Acceptance criteria

- [x] 20 repeated wizard runs all show suggestions for Health, Family and Knowledge
- [x] A value whose request fails shows a retry, not a silent "Not now"
