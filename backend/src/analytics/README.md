# Product analytics

In-house analytics: which features are used. With the user's consent an event carries a pseudonymous id; without it, no id
at all, so it only counts in totals.

| File | Contents |
|------|----------|
| [`events.json`](events.json) | The closed list of events and their properties |
| [`events.py`](events.py) | Checks an event against that list |
| [`tracking.py`](tracking.py) | `track()`: record an event from the server |
| [`metrics.py`](metrics.py) | Turns raw events into one row per day (`metrics_daily`) |
| [`plan_stats.py`](plan_stats.py) | Daily figures about how plans are built, for Prometheus |
| [`dashboard.py`](dashboard.py), [`admin_controller.py`](admin_controller.py) | Data for the admin KPI page |

A new event goes into `events.json` here and in the SPA ([`frontend/coresync/src/analytics/`](../../../frontend/coresync/src/analytics/README.md)); the two files must be
identical. Never put text written by a user into an event. See [`docs/analytics/`](../../../docs/analytics/README.md).
