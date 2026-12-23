# E-16.02 · Hosted LLM back-end (consent-gated, optional)

| Field | Value |
|-------|-------|
| **ID** | E-16.02 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 1 d |
| **Depends on** | I-16.10, I-16.05 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 back-end 3, §16.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Record the author's consent decision
- [ ] 2. Provider adapter (EU processing / zero retention); DPA signed
- [ ] 3. Explicit user opt-in consent recorded in `consents`
- [ ] 4. Run the eval set vs other back-ends
- [ ] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Higher-quality coaching if the author explicitly approves an external provider. **Do not start without the author's written consent.**

## Acceptance criteria

- [ ] Consent documented before any code is merged
- [ ] Evals pass at least as well as the self-hosted option

