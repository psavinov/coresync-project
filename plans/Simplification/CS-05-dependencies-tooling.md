# CS-05 · Dependencies and tooling slimming

| Field | Value |
|-------|-------|
| **ID** | CS-05 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P1 · Remove |
| **Estimate** | 0.5 d |
| **Depends on** | CS-04 |
| **Related tasks** | plan 12 |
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

- —

## Objective

Fewer libraries and fewer config files mean less to learn, patch and audit.

## Scope

**In:**

- Python and JS dependencies, linters/formatters configs, Makefile, package scripts

**Out:** Major version upgrades (separate work)

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [ ] Two libraries doing the same job (dates, HTTP clients, validation, icons, class-name helpers): pick one
- [ ] Tiny deps replaceable by stdlib/platform APIs
- [ ] Lint/format configs: one source of truth per language; remove overlapping rules
- [ ] Makefile/npm scripts: duplicated or obsolete targets; consistent names
- [ ] Dev-only deps not in runtime images

## Method & tools

pipdeptree, npm ls, knip

## Outputs

- SI items filed (kind: Remove / Merge)

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-005 | Remove unused @uidotdev/usehooks dependency | P1 | Low | ✅ Done |

## Summary

Removed `@uidotdev/usehooks` (unused). Every Python dependency is imported or run by a Dockerfile/compose command; all other npm dependencies are referenced (SCSS, CSS, eslint plugins, dynamic import). No duplicate-purpose libraries found; no upgrades (out of scope). Lint configs and Makefile targets were not found to overlap; CS-17 covers Makefile/scripts.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
