# Browser notifications

Web Push without an outside provider: messages are encrypted for the browser and sent to its own push service.

| File | Contents |
|------|----------|
| [`service.py`](service.py) | `send()`: one notification to all of a user's browsers |
| [`crypto.py`](crypto.py) | Encryption (RFC 8291) and the server's signature (VAPID) |
| [`text.json`](text.json) | The sentences, in every app language |

Off until `VAPID_PRIVATE_KEY` is set (`python -m scripts.vapid_keys`). Only known push services are called, because the address
comes from the client. Each attempt is counted in `coresync_push_total`. Subscriptions are stored by [`backend/src/devices/`](../devices/README.md).
