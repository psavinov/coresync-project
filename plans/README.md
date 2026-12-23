# CoreSync plans

What was planned, what is done and what is pending. For how the finished parts work, see [`docs/`](../docs/README.md).

**In short:** the product is built. Everything that could be built and tested locally is done, and no known bugs are open.
What is left is mostly outside the code: hosting, a mail server, legal documents, app stores and the beta itself.

The numbers here are a snapshot. The linked trackers are generated from the task files and are always the reference.

## Status at a glance

| Track | Planned | Done | Pending | Tracker |
|-------|--------:|-----:|---------|---------|
| Internal tasks (plans 01–16) | 314 | **314** | none | [PROGRESS](Decomposition-internal/PROGRESS.md) |
| External tasks (need a third party) | 78 | 15 | 7 in progress, 56 not started | [PROGRESS](Decomposition-external/PROGRESS.md) |
| Bugs | 126 | **126** | none | [Known-Bugs](Bugs/Known-Bugs.md) |
| Security review | 25 | **25** | of 47 findings: 38 fixed, 3 accepted, 3 in progress, 3 open | [Security-Review](Security/Security-Review.md) |
| Simplification | 19 | **19** | none | [Simplification](Simplification/Simplification.md) |
| Design | 25 | **25** | 2 ideas deferred | [Design](Design/Design.md) |
| Observability | 22 | 21 | 1 blocked on the owner's walk-through | [Observability](Observability/Observability.md) |
| Report improvements | 5 | 0 | 5 in progress: built, final checks open | [Report](Report/Report.md) |
| Beta readiness | 23 | 9 | 7 in progress, 7 not started | [Beta-Readiness](Beta-Readiness/Beta-Readiness.md) |

## What was planned

[`00-overview-run-deploy.md`](00-overview-run-deploy.md) is the starting point: the product, its gaps, the roadmap, and the first
code review (§6). That review led to three early plans, all implemented: [backend fixes](01-backend-improvement-plan.md),
[frontend fixes](02-frontend-improvement-plan.md) and [cookie sessions](03-cookie-session-plan.md).

The product plans, with their tasks split into **internal** (can be done locally) and **external** (needs a third party):

| Plan | Topic | Internal | External |
|------|-------|---------:|---------:|
| 00 | [Running and deploying](00-overview-run-deploy.md) | – | 0 / 7 |
| 01 | [Localization](01-localization.md) (EN, RU, ES) | 20 / 20 ✅ | – |
| 02 | [Report](02-report.md), check-ins, history | 27 / 27 ✅ | – |
| 03 | [Suggestions](03-suggestions-engine.md) and onboarding | 20 / 20 ✅ | – |
| 04 | [UI, UX and accessibility](04-ui-ux-accessibility.md) | 33 / 33 ✅ | – |
| 05 | [User profile](05-user-profile.md) and account | 22 / 22 ✅ | – |
| 06 | [Community](06-social-interaction.md): matching, invites, chat | 27 / 27 ✅ | – |
| 07 | [Roles and entitlements](07-rbac.md) | 15 / 15 ✅ | – |
| 08 | [Live notifications](08-notifications-sse.md) | 22 / 22 ✅ | – |
| 09 | [Graphics and style](09-graphics-style.md) | 24 / 24 ✅ | – |
| 10 | [Billing](10-billing-subscriptions.md) (Stripe) | – | 15 / 20 |
| 11 | [Email and push](11-email-push-delivery.md) | 15 / 15 ✅ | 0 / 8 |
| 12 | [Platform and operations](12-platform-operations.md) | 20 / 20 ✅ | 0 / 17 |
| 13 | [Security, privacy, compliance](13-security-privacy-compliance.md) | 20 / 20 ✅ | 0 / 11 |
| 14 | [Analytics, flags, feedback](14-analytics-flags-feedback.md) | 18 / 18 ✅ | – |
| 15 | [API, mobile, integrations](15-api-mobile-integrations.md) | 15 / 15 ✅ | 0 / 13 |
| 16 | [AI coach](16-ai-coach.md) and [its second version](16-ai-coach-v2.md) | 16 / 16 ✅ | 0 / 2 |

After the product plans came six quality tracks: [Security](Security/README.md), [Simplification](Simplification/README.md),
[Design](Design/README.md), [Observability](Observability/README.md), [Report](Report/README.md) and
[Beta readiness](Beta-Readiness/README.md).

## What is done

- **Product:** values, goals and actions, check-ins, report and history, suggestions, onboarding, notifications, offline
  check-ins, AI coach, three languages, light and dark themes, public API.
- **Community** is built but **switched off and frozen**. The conditions for its return are in [`docs/beta.md`](../docs/beta.md).
- **Billing** is built and tested against the Stripe sandbox, but **switched off for the beta**.
- **Quality:** the security review is signed off, the code is simplified, the visual redesign is in, and metrics, alerts and
  dashboards exist for the local and production setups.

## What is pending

### Before the private beta

| What | Tasks |
|------|-------|
| Choose the hosting and rehearse production on it | BR-10, E-00 |
| Mail server, DNS records and deliverability | BR-11, E-11.01–04 |
| Backup, restore and rollback drills on that host | BR-12 |
| On-call, release process, cost caps | BR-13, BR-14 |
| Legal minimum: privacy policy, terms, real company details | BR-16, BI-016, E-13.01–03 |
| Data protection assessment (DPIA) for matching; until then Community stays off | BR-17, BI-010, E-13.06 |
| Finish the performance, reliability and test-gap reviews | BR-01, BR-02, BR-06 |
| Phone layouts, real-world pass, usability test | BI-015, BR-21, BR-22 |
| Exit criteria, then the go / no-go decision | BR-20, BR-23 |
| Owner's sign-off on the dashboards | OB-21 |
| Final checks of the report improvements: themes, screen sizes, screen reader, print | RP-01–05 |

### Before taking payments

Final pricing decision, the live Stripe account, trials and coupons, terms of sale and VAT registration
(E-10.01, 02, 17, 18, 20).

### Later

- **Web Push** (E-11.05–08): the code is in place; it needs a production key and tests with real browsers.
- **Automated delivery** (E-12): image builds, deployment, environments. The repository is now on GitHub with a CI
  workflow, but these tasks haven't been updated for that yet.
- **Mobile apps and integrations** (E-15): Google Calendar sync, Sign in with Apple, app stores.
- **Report follow-ups** (RI-004–007): use check-in notes, share a report, richer AI explanations, continue a review on another
  device.
- **A model for the AI coach** (E-16): optional; it runs on the built-in rules engine today.

## How the folder works

```
plans/
├─ 00–16 *.md               the plans: goals, design, decisions
├─ Decomposition-internal/  their tasks that can be done locally
├─ Decomposition-external/  their tasks that need a third party
├─ Bugs/                    one file per bug
└─ Security/ Simplification/ Design/ Observability/ Report/ Beta-Readiness/
                            one track each: README (goals), tracker, tasks, Items/ or Findings/
```

Each task file is the source of truth for its own status. After changing one, run the script that rebuilds its tracker:
`python3 plans/sync-progress.py`, or the `sync-*.py` in the track's folder. A "planned" status at the top of a track's
README is from when the track was written; go by its tracker. This page is written by hand, so update its numbers too.

### IDs

| Prefix | Meaning | Prefix | Meaning |
|--------|---------|--------|---------|
| `I-NN.NN` | internal task of plan NN | `SR` / `SF` | security review / finding |
| `E-NN.NN` | external task of plan NN | `CS` / `SI` | simplification task / item |
| `B-NNN` | bug | `DS` / `DI` | design task / item |
| `BE` / `FE` | first code review | `OB` / `OI` | observability task / item |
| `BR` / `BI` | beta readiness task / item | `RP` / `RI` | report task / item |

Dates and personal details are removed from this copy, and details of open security findings are withheld. Commit IDs
quoted in older plans no longer match the history.
