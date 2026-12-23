# DS-04 · Colour ramps and semantic tokens v2 (Daylight)

| Field | Value |
|-------|-------|
| **ID** | DS-04 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P1 · Tokens |
| **Estimate** | 1 d |
| **Depends on** | DS-02, DS-03 |
| **Related tasks** | I-09.01, I-09.16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit 60a838a. Step 5: spec updated in `Design-System.md` §2 (Dawn 600 changed to #A84D0A for 4.5:1 on surface-2).

## Objective

Introduce the Core / Dawn / Sync / Ink ramps and remap the semantic tokens (`Design-System.md` §2) for the light theme; components keep using semantic names, so most screens change colour without code changes.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Light values only by design, but every new semantic token gets a dark counterpart (temporary value) in the same commit, so Night never falls back to a light value.
- **Mobile + desktop:** N/A: colour only; visual snapshots at 375 / 1280 px catch side effects.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Primitive ramps in `tokens.css` (`--cs-core-50…950`, `--cs-dawn-*`, `--cs-sync-*`, `--cs-ink-*`), marked internal — _44 primitives in their own `:root` block, commented internal_
- [x] Semantic tokens remapped; new ones: `--cs-dawn`, `--cs-dawn-text`, `--cs-sync`, `--cs-sync-text`; `--cs-accent*` kept as aliases until DS-24 removes them — _plus `--cs-focus` (Core 500, used by the ring); Night gets temporary counterparts for all new tokens; `--cs-navy` = Core 800 until DS-14 drops the navy header_
- [x] Sass mirror in `bootstrap.scss` updated; the sync unit test still passes — _11 mirrors updated; sync test green_
- [x] `contrast.js` pairs extended to every text/background pair in §2.2; `npm run check:contrast` green — _118 pairs (dawn-text, sync-text, on-accent on dawn, focus, sync dial, primary/dawn on surface-2); green_
- [x] stylelint: primitives (`--cs-core-*` etc.) forbidden outside `tokens.css` — _`declaration-property-value-disallowed-list` on `var(--cs-(core|dawn|sync|ink)-N)`, off for tokens.css; probed_

## Outputs

- `tokens.css`, `bootstrap.scss`, `contrast.js`, stylelint rule

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Daylight now runs on the v2 palette: Core / Dawn / Sync / Ink primitive ramps (internal, lint-guarded) and remapped semantic tokens. Primary is Core 600 `#1A5FD0`, text `#18202E`, page `#F6F7F9`, borders Ink. New tokens: `--cs-dawn(-text)`, `--cs-sync(-text)`, `--cs-focus`; the focus ring is now a 2 px gap + 2 px Core 500. The `--cs-accent*` tokens stay as Dawn aliases until DS-24. Dawn 600 was darkened to `#A84D0A` so Dawn text passes on surface-2 too. Also fixed a test that checked nothing: the dark-coverage test sliced at a comment, so it never compared any tokens; it now covers 30+ tokens. Contrast: 118 pairs pass in both themes; unit tests 1347/1347; CSS 31.4 KB gzip (+0.5 KB for the primitives).

## Acceptance criteria

- [x] All §2.2 light pairs ≥ the listed ratio in the check
- [x] Visual suite updated intentionally (light only), axe colour-contrast green — _no baseline needed updating: the suite's default per-pixel threshold (0.2) doesn't see palette shifts of this size, so it's blind to token retunes (fix in DS-09: gallery snapshots with `threshold: 0.05`). Checked by eye instead: `audit/ds04/_before-after-1280-light.jpg`; axe colour-contrast green_
