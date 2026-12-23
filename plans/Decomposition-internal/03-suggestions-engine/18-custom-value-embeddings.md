# I-03.18 · Local embeddings for custom-value mapping (optional)

| Field | Value |
|-------|-------|
| **ID** | I-03.18 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-03.08, I-12.08 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Run `paraphrase-multilingual-MiniLM-L12-v2` locally in the worker; store template vectors
- [x] 2. Nearest-template lookup for custom values; fallback to keywords
- [x] 3. Evaluate on a labelled sample
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (owner allowed PyTorch). `suggestions/embeddings.py`: `paraphrase-multilingual-MiniLM-L12-v2` pinned to revision `e8f8c211…`, mean-pooled unit vectors. Template vectors (title, title+description, keywords, goal titles; every language) on `value_templates.embedding`, re-encoded only when the text hash changes (importer ignores the field; the API cache projects it out). Custom value → `values.embedding_map` (keys, scores, title, model); `personal.value_keys_for` uses a fresh map (`matched_by: "embeddings"`), keywords otherwise. Jobs: `map_custom_value_embedding` (queued by the value controller on create/rename when `SUGGESTIONS_EMBEDDINGS=on` and a real broker), `refresh_suggestion_embeddings` hourly. Worker image: `backend/Dockerfile --target worker` → `coresync-worker` 1.84 GB (API 244 MB), CPU torch 2.15.0+cpu + transformers 5.25.1 from `requirements-embeddings.lock` (`make lock-embeddings`, Linux container, shared packages pinned to requirements.lock), model baked in, `HF_HUB_OFFLINE=1`.
- (I-03.17): with the full catalogue (10 goals per value) scoring changed to own-text max blended with the top-3 goal-title mean (`GOAL_WEIGHT` 0.25); eval now top-1 73 % / top-3 84 %. See I-03.17 resume notes.
- Eval (`scripts/eval_custom_value_mapping.py`, 99 labelled titles EN/RU/ES in `test/data/custom_value_mapping_sample.yaml`), run **inside the worker image with `--network none`**: keywords top-1 52 % / top-3 61 %; embeddings top-1 70 % / top-3 85 %. Compose end to end: API create → worker maps in ≈ 150 ms → suggestions `matched_by: embeddings`. Tests: `test_suggestion_embeddings.py` (fake embedder; local-files-only load).
- Docker disk was full during the build: pruned build cache and dangling images (no volumes). Commit 561d6bc.

## Value

Custom values in any language map to the right templates even without keyword overlap, with no external API.

## Acceptance criteria

- [x] Mapping accuracy improves over keywords on the sample
- [x] No network calls at runtime

