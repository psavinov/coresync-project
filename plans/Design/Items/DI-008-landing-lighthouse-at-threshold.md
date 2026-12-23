# DI-008 · Landing Lighthouse performance sits on the 0.90 gate

| Field | Value |
|-------|-------|
| **ID** | DI-008 |
| **Type** | Design item |
| **Status** | ⚪ Deferred |
| **Priority** | Should |
| **Area** | Performance |
| **Found in** | DS-17 |
| **Related tasks** | DS-17, DS-24, DI-002 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [ ] 2. Done (code, asset, document or decision)
- [ ] 3. Verified in the app (light + dark, mobile + desktop)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Owner accepted the score as is → deferred.
- measured; not caused by DS-17 (the pre-DS-17 commit ec45364 scores the same).

## Gap

`npm run lighthouse` (simulated mobile) on `/`: 0.94, 0.93, 0.89–0.91 now; FCP 2.1 → 2.4 s, LCP 2.8 → 3.0–3.3 s. `/accessibility` fell the same way (0.94 → 0.92), so the cause is shared: render-blocking CSS grew through DS-10…DS-22 (33.5 KB gzip now) and more preloaded font weight. The landing gate (`minScore 0.9`, error) is now flaky.

## Proposal

Split app-only CSS (shell, editors, report, settings, hints) out of the entry stylesheet so the public pages block on less; check font preloads on public pages (display + body only). Target ≥ 0.93 on `/` across 3 runs.

## Decision (only for ⚪ Deferred)

owner: the current score (0.89–0.91 on `/`) is acceptable; no work now. Note: the `minScore 0.9` Lighthouse gate on `/` can still fail on a slow run; revisit if it blocks a release.
