# Calendar feed

A private subscription link that shows the user's actions in any calendar app, read-only.

| File | Contents |
|------|----------|
| [`controller.py`](controller.py) | Create, replace and serve the link |
| [`ics.py`](ics.py) | Builds the calendar file (RFC 5545) |

The secret in the link is the only protection, so it is never logged and the user can replace it at any time. More:
[calendar feed](../../../docs/api/calendar-feed.md).
