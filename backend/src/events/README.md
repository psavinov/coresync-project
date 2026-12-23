# Live notifications

A small separate service that keeps a connection open to each signed-in browser and pushes new notifications to it
(Server-Sent Events). It runs apart from the API so that open connections don't block requests.

| File | Contents |
|------|----------|
| [`blueprint.py`](blueprint.py) | `GET /events/stream`: login, replay of missed events, heartbeats |
| [`streams.py`](streams.py) | One Redis subscription per process, shared by all its streams |
| [`metrics.py`](metrics.py) | Connection and delivery metrics |

Started by [`backend/src/events_app.py`](../events_app.py). Messages come from `notify()` in [`backend/src/notifications/`](../notifications/README.md) through Redis. The proxy
must not buffer `/events/*`: see [`proxy/`](../../../proxy/README.md).
