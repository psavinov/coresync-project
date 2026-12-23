# I-06.02 · Opaque signed user/candidate references

| Field | Value |
|-------|-------|
| **ID** | I-06.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. HMAC(viewer, target, expiry) tokens; encode/verify helpers
- [x] 2. Tests: tamper, expiry, wrong viewer
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/refs.py`: `make_ref(viewer, target, kind="candidate"|"user", ttl=7 d)` / `verify(ref, viewer, kind)` → target id or None. **Deviation from "HMAC(viewer, target, expiry)":** AES-256-GCM (key = HKDF of SECRET_KEY) instead of a bare HMAC, because a signed token still shows the target id; the viewer id and kind are authenticated data (bound, not stored), expiry is inside the ciphertext, nonce is random (same target → different refs, not trackable). SECRET_KEY_PREVIOUS still verifies during rotation. Callers should answer None with the same 404 as an unknown user. Tests `backend/test/test_social_refs.py` (round trip, unreadable, other viewer, tamper of nonce/ciphertext/tag, expiry, kind, rotation).

## Value

Raw user ids are never exposed before an invite is accepted, preventing enumeration and tracking.

## Acceptance criteria

- [x] A ref can't be reused by another viewer

