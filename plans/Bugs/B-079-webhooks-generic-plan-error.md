# B-079 · Webhooks on Advanced: 403 says "This feature isn't available on your plan." instead of "Webhooks: available on Premium."

| Field | Value |
|-------|-------|
| **ID** | B-079 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Backend · `rbac/decorators.py` (FEATURE_NOT_AVAILABLE message) |
| **Found in** | POST /users/:id/webhooks (PLN-018) |
| **Related tasks** |  |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. rbac/features.py LABELS (English names of the bool features, as in the SPA's errors:plan.features); decorators.feature_message builds '<Label>: available on <Plan>.' or '<Label>: not included in your plan.'; staff features without a label keep the generic text. Code, `feature`, `upgrade` unchanged; CHANGELOG + error-codes.md updated. Tests: test_rbac_enforcement (message + label coverage); full backend suite 2301 passed with API_CONTRACT=check. Not verified on the E2E stack: its API image predates this change (rebuild needed).


## Description

API clients refused for a plan feature get a generic message. The response carries `feature`, but the text doesn't say which feature or which plan unlocks it.

## Steps to reproduce

1. Advanced token: `POST /api/v1/users/<id>/webhooks` with `{"url": "https://example.com/hook", "events": ["goal.achieved"]}`.

## Expected

403 with "Webhooks: available on Premium." (PLN-018). Premium succeeds (it does).

## Actual

403 `FEATURE_NOT_AVAILABLE`, "This feature isn't available on your plan."

## Analysis

Build the message from the feature label and the lowest plan that has it (as the frontend `UpgradePrompt` does), keeping the code and `feature` field.

## Acceptance criteria

- [x] 403 message names the feature and the plan
- [x] Code/fields unchanged
