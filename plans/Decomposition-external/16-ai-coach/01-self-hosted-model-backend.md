# E-16.01 · Self-hosted open-weight model back-end via Ollama (consent-gated, optional)

| Field | Value |
|-------|-------|
| **ID** | E-16.01 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 2 d |
| **Depends on** | I-16.10, I-16.05 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 back-end 2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Record the author's consent decision (compute budget, model choice, licence) in the resume notes
- [ ] 2. Ollama container in a compose profile with a small multilingual instruct model
- [ ] 3. Adapter implementation behind the existing AI module interface
- [ ] 4. Eval comparison vs the rule engine on the same set
- [ ] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Richer coaching while keeping all data inside our infrastructure. It needs extra CPU/GPU capacity, a cost decision for the author. **Do not start without the author's written consent.**

## Acceptance criteria

- [ ] Consent documented before any code is merged
- [ ] Eval scores ≥ rule engine on the same set
- [ ] No data leaves our infrastructure

