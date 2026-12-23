# I-13.19 · Field-level encryption for chat messages

| Field | Value |
|-------|-------|
| **ID** | I-13.19 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.16 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Data at rest |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Envelope encryption (AES-GCM) of message bodies with a key from config/KMS later
- [x] 2. Key rotation support; tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `util/field_crypto.py` (per-value AES-256-GCM data key wrapped by `CHAT_ENCRYPTION_KEY`, default derived from `SECRET_KEY`; record id as associated data; `kid` picks the key). Messages store `body_enc`, conversations `last_message_preview_enc`; spam fingerprints are now HMAC-keyed. Migration 0049 encrypts older rows; `python -m scripts.rotate_chat_key` re-wraps after a rotation (runbook: docs/runbooks/secret-rotation.md). Tests: test/test_field_crypto.py. KMS: only `chat_keyring()` has to change.

## Value

Private messages stay unreadable even if a database dump leaks.

## Acceptance criteria

- [x] Raw DB shows ciphertext only

