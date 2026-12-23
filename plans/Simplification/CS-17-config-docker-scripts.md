# CS-17 · Config, Docker/compose, Makefile and scripts

| Field | Value |
|-------|-------|
| **ID** | CS-17 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P4 · Cross-cutting |
| **Estimate** | 0.5 d |
| **Depends on** | CS-04 |
| **Related tasks** | plans 00, 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending.

## Objective

One obvious way to run, configure and deploy; no near-duplicate overlays.

## Scope

**In:**

- Config loader, `.env.example`, compose files and overlays, Dockerfiles, Makefile, `scripts/`

**Out:** Changing defaults or ports

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Compose overlays with copy-pasted blocks → YAML anchors/extends
- [x] Dockerfiles: shared base stages, remove redundant layers (image contents identical in function)
- [x] Config: one typed settings object; remove duplicate env parsing
- [x] Scripts: merge near-duplicates, remove obsolete, consistent CLI flags
- [x] `docker compose config` output before/after compared

## Method & tools

docker compose config diff, hadolint

## Outputs

- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-011 | Compose / Makefile / scripts tidy-up | P3 | Low | ⚪ Dropped |

## Summary

Nothing to change: compose already uses anchors, all env vars and scripts are referenced, `docker compose config` identical (no change). Dockerfiles/hadolint not run (no candidate).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
