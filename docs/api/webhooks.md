# Outgoing webhooks (I-15.13, Premium)

Users on a plan with `integrations.webhooks` (Premium) can have CoreSync call their own HTTPS endpoints, e.g. to
log completed actions in Notion through an automation tool.

## Events

| Event | When | `data` |
|-------|------|--------|
| `action.completed` | a check-in is marked **done** (once per action and day, however often it's re-sent) | `action_id`, `goal_id`, `value_id`, `summary`, `date` |
| `goal.achieved` | a goal becomes achieved (once per goal) | `goal_id`, `value_id`, `title` |
| `report.ready` | a report snapshot is stored (manual, weekly, review) | `report_id`, `trigger`, `alignment`, `follow_through`, `period` |
| `ping` | the "Send test" button | `webhook_id`, `message` |

Request: `POST <url>` with `Content-Type: application/json`, `User-Agent: CoreSync-Webhooks/1` and

```
CoreSync-Event: action.completed
CoreSync-Delivery: 3f2a…            (same as the body's "id"; use it to ignore duplicates)
CoreSync-Signature: t=1796457079,v1=5d41402abc4b2a76b9719d911017c592…
```

```json
{"id": "3f2a…", "event": "action.completed", "created_at": "YYYY-MM-DDTHH:MM:SSZ",
 "data": {"action_id": "…", "goal_id": "…", "value_id": "…", "summary": "Evening run", "date": "YYYY-MM-DD"}}
```

Answer with any 2xx within 10 seconds. Redirects aren't followed.

## Verifying the signature

1. Split the `CoreSync-Signature` header on `,` into `t=<unix seconds>` and one or more `v1=<hex>`.
2. Compute `HMAC-SHA256(key = your secret (the whole "whsec_…" string, UTF-8), message = "<t>." + raw request body)`
   as lowercase hex. Use the **raw** body bytes, before any JSON parsing.
3. Compare it with each `v1` in constant time. Reject the request if none matches, or if `t` is more than 5 minutes
   from your clock (replay protection).

```python
import hashlib, hmac, time

def verify(secret: str, header: str, raw_body: bytes, tolerance=300) -> bool:
    pairs = [item.split("=", 1) for item in header.split(",")]
    t = int(dict(pairs)["t"])
    if abs(time.time() - t) > tolerance:
        return False
    expected = hmac.new(secret.encode(), f"{t}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return any(k == "v1" and hmac.compare_digest(expected, v) for k, v in pairs)
```

```js
// Node.js (express.raw({type: 'application/json'}) so req.body is a Buffer)
const crypto = require('crypto');
function verify(secret, header, rawBody, tolerance = 300) {
  const pairs = header.split(',').map((p) => p.split('='));
  const t = Number(Object.fromEntries(pairs).t);
  if (Math.abs(Date.now() / 1000 - t) > tolerance) return false;
  const expected = crypto.createHmac('sha256', secret).update(`${t}.`).update(rawBody).digest('hex');
  return pairs.some(([k, v]) => k === 'v1' && v.length === expected.length
    && crypto.timingSafeEqual(Buffer.from(v), Buffer.from(expected)));
}
```

`backend/src/webhooks/service.py` has the same `sign()` / `verify()`; `test_webhooks.py` checks a delivery against
an independent implementation of steps 1–3.

## Retries and the delivery log

A failed attempt (non-2xx, timeout, connection error) is retried after 1 min, 5 min, 30 min, 2 h, 6 h and 24 h
(7 attempts). Then the delivery is `failed`. `410 Gone` disables the endpoint at once, and so do 10 failed
deliveries in a row (`disabled_reason: "gone" | "failing"`). Re-enable it with `PATCH {"active": true}`.
Every attempt is logged (status code, error, duration, the first 300 characters of the response) for 30 days.

Delivery runs in the `webhooks` job queue (`jobs/webhooks.py`). A periodic sweep every minute catches due retries
and anything queued while no worker was running.

## API

All under `/api/v1/users/<id>/webhooks`. Creating, rotating, testing, redelivering and re-enabling need Premium.
Listing and deleting work on any plan, so a downgraded account can still clean up; its endpoints get no events.

| Method | Path | |
|--------|------|-|
| GET | `/webhooks` | `{items}` (never the secret) |
| POST | `/webhooks` | `{url, events[], description?}` → 201 with `secret` (**shown once**); at most 5 |
| PATCH | `/webhooks/<id>` | `url`, `events`, `description`, `active` |
| DELETE | `/webhooks/<id>` | 204; its log goes too |
| POST | `/webhooks/<id>/secret` | a new secret (shown once); the old one stops working |
| POST | `/webhooks/<id>/test` | sends `ping` now and returns the logged attempt (not retried) |
| GET | `/webhooks/<id>/deliveries` | the last 50 deliveries with payload and attempts |
| POST | `/webhooks/<id>/deliveries/<delivery_id>/redeliver` | 202, same id and payload |

URL rules: `https` only, no `user:password@`, and the host must resolve to public addresses only. This is checked
on save and again before every attempt, so a host that later resolves to a private address isn't called. Errors:
400 `WEBHOOK_URL_NOT_ALLOWED`, `WEBHOOK_LIMIT`, `VALIDATION_ERROR`; 403 `FEATURE_NOT_AVAILABLE`.

## Settings

`WEBHOOK_ENCRYPTION_KEY` encrypts the stored signing secrets (default: derived from `SECRET_KEY`); rotate it with
`WEBHOOK_ENCRYPTION_KEY_PREVIOUS` and `scripts.rotate_webhook_key` ([secret-rotation.md](../runbooks/secret-rotation.md)).
`WEBHOOKS_ALLOW_HTTP=true` allows plain-http endpoints, for local development with `DEV_MODE` only.
