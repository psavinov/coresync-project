# SR-07 · Input handling: injection, XSS sinks, SSRF, ReDoS, deserialization

| Field | Value |
|-------|-------|
| **ID** | SR-07 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P2 · Application surface |
| **Estimate** | 1 d |
| **Depends on** | SR-01 |
| **Standards** | ASVS V1 (encoding/sanitization), V2 (validation), OWASP Top 10 A03/A10 |
| **Related tasks** | B-027 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-009, SF-010, SF-011.
- Done. SF-009 and SF-010 fixed with regression tests; SF-011 open (Low).

## Objective

Untrusted input can't change the meaning of a query, command, template, URL fetch or rendered page.

## Scope

**In:**

- Every input source: JSON bodies, query strings, headers, cookies, inbound email, webhooks, imported files, AI output, Nominatim/third-party responses

**Out:** see README rules of engagement.

## Review checklist

- [x] NoSQL injection: operator objects (`$ne`, `$gt`, `$where`, `$regex`) can't reach Mongo filters; ObjectId parsing strict → ids are UUID strings (no ObjectId); body ids go through `body_id` (string, ≤64, no leading `$`, `test_body_ids.py`); list bodies type-checked (`reorder_values`, batch actions); query-string values are always `str`; one-time tokens type/length-checked then hashed before lookup; every `$regex` built from input uses `re.escape` (`util/users.py`, `places`, `value_controller`, `suggestions/admin`); no `$where` anywhere
- [x] Regex built from user input escaped; no catastrophic patterns (ReDoS) in validators → all escaped; every pattern on user-reachable input timed with adversarial strings: **`_JS_FRAME` on the public client-errors stack was cubic (3,000 chars → 14 s) → SF-009 fixed**; content filter / AI redaction / inbound quote / email patterns ≤ ~60 ms at 2,000 chars with capped inputs
- [x] Server-side templates (emails, PDFs/reports): autoescape on; user text can't inject template syntax → Jinja HTML env `select_autoescape(["html"])` + `StrictUndefined`; text env unescaped by design (plain text); templates are files, user text only as variables (no `render_template_string`/`from_string`); no server-side PDFs; AI prompt templates are repo JSON
- [x] Email header injection (CR/LF in names/subjects/reply-to) → `email.message.EmailMessage` (policy default) refuses CR/LF in header values; names/short text reject control chars at the model (`types._no_control_chars`); inbound mail parsed with `policy.default`
- [x] SSRF: any server-side fetch with user-influenced URL restricted; no internal IPs/metadata endpoints; redirects re-checked → only user-URL fetch is webhook delivery: https only (http in dev), no credentials, all resolved addresses must be `is_global` (blocks 169.254.169.254, RFC1918, loopback, ULA), re-checked before every attempt, `allow_redirects=False`. **Check-then-resolve-again window → SF-011 (Low)**. Other outbound calls go to fixed hosts (Google, Facebook Graph, AI provider); places are a local GeoNames table; avatars are uploaded, never fetched by URL
- [x] Stored XSS: rich text/markdown in values, goals, notes, chat, profile, support tickets rendered safely in SPA *and* admin/support views and emails → no user-supplied rich text anywhere: all user text is plain and rendered by React (escaped); admin/support views are SPA routes too; the two `dangerouslySetInnerHTML` (Help, What's new) render build-time HTML from repo Markdown (`scripts/markdown.mjs`, escapes and restricts link targets); emails autoescaped
- [x] CSV/spreadsheet formula injection in exports and reports → N/A: the only CSV out is `admin/metrics.csv` (aggregate numbers and dates, no user text); the GDPR export is JSON. CSV import parses only (`data_import/parser.py`)
- [x] Unsafe deserialization (pickle/yaml.load) and `eval`/`exec`/`subprocess` with user data → none in `backend/src` (grep); Dramatiq messages are JSON; session/unsubscribe tokens are itsdangerous/HMAC, not pickle
- [x] Path traversal in any file name/key handling → no filesystem storage backend (S3 / GridFS object keys, server-generated, `KEY_RE`); import templates are a fixed dict; source maps by strict `_BUNDLE_NAME`; avatar images decoded from bytes
- [x] Unicode/normalisation issues in usernames/emails (homoglyph impersonation, case-folding collisions) → handles ASCII `[A-Za-z0-9_-]` only, unique on `handle_lc`; emails stripped + lower-cased, legacy case-insensitive fallback lookup; display names are free Unicode but never unique or used for auth (expected)
- [x] Request size and depth limits (Flask `MAX_CONTENT_LENGTH`, JSON nesting) not only in nginx → **none in the app; deep JSON gave 500 + error events → SF-010 fixed** (12 MiB cap, depth guard). Per-field limits already in pydantic models; route-level caps in storage/support/CSP

## Method & tools

Semgrep custom rules, ZAP active scan, manual payloads

## Outputs

- Input-source table: Summary below
- Findings filed: SF-009 (fixed), SF-010 (fixed), SF-011

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-009](Findings/SF-009-client-error-stack-redos.md) | Public client-error stack regex backtracks cubically (ReDoS) | Medium | ✅ Fixed |
| [SF-010](Findings/SF-010-no-app-body-size-json-depth-limit.md) | No app-level body size / JSON depth limit: deep JSON → 500 | Low | ✅ Fixed |
| [SF-011](Findings/SF-011-webhook-dns-rebinding-window.md) | Webhook check-then-resolve-again (DNS rebinding window) | Low | ⬜ Open |

## Summary

**Input sources**

| Source | Validation | Status |
|---|---|---|
| JSON bodies | pydantic models (types, lengths, no control chars), `body_id`, `create_body` strips server fields; now 12 MiB / depth guard | ✅ (SF-010 fixed) |
| Query strings | `str` only; ints parsed with bounds; enums allowlisted | ✅ |
| Path params | owner-filtered lookups; ids sliced to 64 | ✅ |
| Headers | `X-Request-ID` regex, `Idempotency-Key` regex, `If-Match` ETag regex, `X-Timezone` validated | ✅ |
| Cookies | refresh cookie `sid.secret` hashed lookup | ✅ |
| Client error / CSP / analytics beacons (public) | pydantic + size caps + rate limits | ✅ (SF-009 fixed) |
| Inbound email (support, bounces, complaints) | `policy.default`, VERP HMAC, fixed regexes, size caps | ✅ (deep dive SR-14) |
| Imported files | CSV sniffed + parsed, preview before commit, row caps | ✅ (deep dive SR-15) |
| Webhook targets | https, global addresses, no redirects | ⚠ SF-011 |
| AI output | JSON schema (`ai/schemas.py`), rendered as text | ✅ (deep dive SR-11) |
| Third-party responses (Google, Facebook) | library verification / fixed fields | ✅ |

**Solid:** Mongo filters can't take operators from input; escaping everywhere regexes are built; no dangerous
deserialization or shelling out; no user rich text; email headers safe by construction.

**Fixed here:** SF-009 (ReDoS on a public route), SF-010 (body/depth limits). **Open:** SF-011.

**Not done:** ZAP active scan (dynamic testing is SR-24); Semgrep custom rules not written — the manual greps above
are the evidence.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
