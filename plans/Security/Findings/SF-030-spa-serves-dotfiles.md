# SF-030 · SPA image shipped and served `/.DS_Store` (no hidden-file rule in nginx)

| Field | Value |
|-------|-------|
| **ID** | SF-030 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Frontend · nginx / build |
| **Found in** | SR-19 (live request on the local stack) |
| **Reference** | ASVS V13.4.1, CWE-538, WSTG-CONF-04 |
| **Related tasks** | SR-19, I-12.02 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in a3530d2 (`[SF-030]`); rebuilt `coresync-web` and re-checked live.

## Description

`frontend/coresync/public/.DS_Store` (untracked Finder metadata) was copied into the build context (`.dockerignore` didn't exclude it), Vite copied it to the build, and nginx served any dotfile.

## Impact

`GET /.DS_Store` → 200, 6 KB: leaks file and folder names from the developer's `public/` directory; any future stray dotfile (`.env`, editor backups) would be served the same way. Low.

## Steps to reproduce / evidence

Before: `curl -o /dev/null -w '%{http_code}' http://localhost:8080/.DS_Store` → `200 application/octet-stream 6148`. After rebuild: `/.DS_Store` 404, `/img/.DS_Store` 404, `/.well-known/security.txt` 200, `/`, `/security.html`, `/dashboard` 200; no `.DS_Store` in `/usr/share/nginx/html`.

## Expected

Hidden files neither shipped nor served; `/.well-known/` stays public.

## Analysis

`.dockerignore`: `.DS_Store`, `**/.DS_Store`. `nginx/default.conf`: `location ~ /\.(?!well-known/) { return 404; }`. Unit test checks the rule matches dotfiles and not `/.well-known/` or assets. The API side never serves static files.

## Acceptance criteria

- [x] Dotfiles 404, security.txt 200 (live check + unit test)
