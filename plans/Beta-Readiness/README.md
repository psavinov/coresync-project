# Private beta readiness: plan

**Status:** in progress · **Tracker:** [`Beta-Readiness.md`](Beta-Readiness.md) (generated)

## Why

All planned features are built (all internal tasks are done). The [Security](../Security/README.md) and [Simplification](../Simplification/README.md) reviews cover safety and code health. This plan covers everything else that has to be true before real people use the product: code readiness beyond security, a rehearsed production environment, legal and safety minimums, the beta programme itself, and one explicit go/no-go decision.

## Tracks (23 tasks, 5 phases)

| Phase | Tasks | Angle |
|-------|-------|-------|
| **P1 · Code readiness** | BR-01 performance & scalability · BR-02 reliability & resilience · BR-03 data integrity, time, migrations · BR-04 observability in code · BR-05 error handling & frontend robustness · BR-06 test-strategy gaps · BR-07 a11y & i18n code audit · BR-08 API stability & client compatibility · BR-09 dependency licences | Code that holds up under real users, real data and deploys during the beta |
| **P2 · Environment & operations** | BR-10 production rehearsal · BR-11 email deliverability · BR-12 backup/restore/rollback drills · BR-13 cost caps · BR-14 operations readiness & release process · BR-15 support tooling | Running it for real |
| **P3 · Legal & safety** | BR-16 legal minimum · BR-17 DPIA & social gating · BR-18 sensitive-domain safety (crisis handling, AI, moderation) | Lawful and safe for a sensitive domain |
| **P4 · Beta programme & product** | BR-19 beta mechanics · BR-20 success metrics & exit criteria · BR-21 real-world quality pass · BR-22 first-run & usability test | Learning something from the beta |
| **P5 · Go / no-go** | BR-23 go/no-go review | One evidence-based decision |

Estimate ≈ **15.25 days** plus legal review. P1 can run alongside the Security review; P2 needs the deployment option chosen (BR-10 first); BR-23 needs SR-25 and the go/no-go inputs from every track.

## Relation to other plans

- **Security (SR)**: owns security and privacy findings; BR tasks reference SR tasks instead of repeating them (e.g. BR-04 ↔ SR-20, BR-17 ↔ SR-12, BR-18 ↔ SR-11).
- **Simplification (CS)**: must not block the beta; BR-23 checks only that `make verify-no-change` is green on the release candidate.
- **Bugs (B-NNN)**: real defects found here go to `Bugs/`; readiness gaps go to `Items/BI-NNN`.

## Item priorities

| Priority | Meaning |
|----------|---------|
| **Blocker** | Beta can't start (data loss risk, legal exposure, testers can't complete core journeys) |
| **Must** | Before wave 1, or explicitly accepted at go/no-go |
| **Should** | Before wider waves |
| **Could** | Nice to have; may be ⚪ Deferred |

## Workflow

1. Pick the next task (respect **Depends on**); set **Status** 🟨; fill **Resume notes** when pausing.
2. Walk the checklist; each gap → copy `_TEMPLATE-item.md` to `Items/BI-NNN-<slug>.md` and list it in the task's Items table.
3. Code changes commit as `[BI-NNN] <summary>` (CLAUDE.md format).
4. Tick progress checkboxes; run `python3 plans/Beta-Readiness/sync-beta.py` to rebuild [`Beta-Readiness.md`](Beta-Readiness.md).
5. BR-23 records the decision in `DECISION.md`.

## Layout

```
Beta-Readiness/
  README.md               this plan
  Beta-Readiness.md       generated tracker (don't edit)
  sync-beta.py            rebuilds the tracker
  _TEMPLATE-task.md       new readiness task
  _TEMPLATE-item.md       new readiness item
  BR-NN-<slug>.md         tasks (23)
  Items/BI-NNN-<slug>.md  gaps found
  DECISION.md             go/no-go record (BR-23)
```
