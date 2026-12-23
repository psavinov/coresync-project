# B-127 · Feedback screenshots over about 1.5 MB are refused by the proxy

| Field | Value |
|-------|-------|
| **ID** | B-127 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Ops (`proxy/`) |
| **Found in** | ASVS assessment of file uploads |
| **Related tasks** | I-14.12, I-08.19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. The limit is 3 MB now; a test compares it with the largest allowed request.

## Description

The feedback form accepts screenshots up to 2 MB, but behind the reverse proxy anything over about 1.5 MB failed.

## Steps to reproduce

1. Send a 2 MB screenshot with the feedback form through https://localhost:8443.

## Expected

The ticket is created.

## Actual

413 from nginx, before the request reaches the API.

## Analysis

The picture travels as base64 inside JSON, which makes it a third larger (2.8 MB). `client_max_body_size` was 2 MB in `proxy/default.conf`
and for the API host in `proxy/18-app-vhosts.sh`.

## Acceptance criteria

- [x] The largest screenshot the app allows passes the proxy, locally and in production
- [x] A test fails when the proxy limit is below the API's limit
