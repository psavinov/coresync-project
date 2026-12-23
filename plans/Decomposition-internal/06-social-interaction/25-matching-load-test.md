# I-06.25 · Matching load test on 100k synthetic users

| Field | Value |
|-------|-------|
| **ID** | I-06.25 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.08 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.8 |
| **Owner** | — |
| **Last updated** | (done: 8.0 min) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Synthetic data generator (100k users, realistic value distributions)
- [x] 2. Time the job locally; profile hotspots
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Result on this laptop (10 cores, 16 GB, throwaway local `mongod` 27018 — the compose app user can't create `*_loadtest`): `--users 100000 --workers 8` → nightly path over the **44,863 active discoverable** users (activity spread over 60 days, ACTIVE_DAYS = 30) in **481 s = 8.0 min, PASS**; p50 68 ms, p95 160 ms per user, avg list 49.9, 2.98M rows. 4 workers ≈ same throughput (~100 users/s): the local mongod is the bottleneck. Recomputing all 100k would be ~18 min at this rate.
- First measurement was ~17 users/s (≈ 90 min). Profile: `candidate_ids` aggregation ~0.4 s/user (popular values match much of the population), then scoring ~2,000 candidates with the full `score()`, then repeated loads of the same people.
- Fixes (`social/matching.py`, `social/candidates.py`, `social/scoring.py`, `jobs/matching.py`): `BatchCache` per run (facts + match profiles loaded once per person, bounded at 300k); `CandidateIndex` = in-memory bitsets per value key (exactly the aggregation's answer, order and cap; test compares on 400 generated users); rank with `score_total` (equals `score()["score"]`, test), full `score()` only for written rows; live re-check of facts + pair facts for the shortlist only (walks down 2 × TOP_N at a time), so blocks/suspensions during a run are never written back; step 4 (others' rows) skipped for people recomputed in the same run; bulk writes tolerant of duplicate pairs. Nightly job fans out in chunks of 2,000 (`recompute_match_chunk`) when > 2,000 users; small runs stay inline. Load test: `--workers N` (spawned processes, one chunk each).
- Follow-ups if real data grows: more workers on a separate DB host scales roughly linearly until Mongo saturates; per-user DB round trips (≈ 6 queries) are the next lever.

## Value

Proves the nightly matching job fits in < 10 minutes before real users depend on it.

## Acceptance criteria

- [x] < 10 min on a laptop-class machine, results recorded (8.0 min for the 44,863-user nightly run; see notes)

