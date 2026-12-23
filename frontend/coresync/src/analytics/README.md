# Usage events

| File | Contents |
|------|----------|
| [`client.js`](client.js) | Collects events and sends them in batches |
| [`events.json`](events.json) | The closed list of events. Identical to the backend's file |
| [`events.js`](events.js) | Checks an event against that list |

Event properties never contain text written by the user, and the server drops the user's id without consent. The other side: [`backend/src/analytics/`](../../../../backend/src/analytics/README.md).
