# Devices

The browsers and phones that can receive push notifications.

| File | Contents |
|------|----------|
| [`service.py`](service.py) | One document per push token, removed with its session or account |
| [`controller.py`](controller.py) | Register, list and remove devices; the public key for browser push |

Sending is done by [`backend/src/web_push/`](../web_push/README.md). API: [devices](../../../docs/api/devices.md).
