# Feature flags

Short-lived switches: roll a feature out step by step, or turn it off at once. They are not for plan limits; those belong
to [`backend/src/rbac/`](../rbac/README.md).

```python
from flags import is_enabled
```

| File | Contents |
|------|----------|
| [`service.py`](service.py) | Evaluation, fixed buckets per user, cache |
| [`models.py`](models.py) | The flag document |
| [`rollout.py`](rollout.py) | The flags the SPA reads |
| [`admin_controller.py`](admin_controller.py) | Staff API to change them |

How to add, roll out and remove a flag: [feature flags](../../../docs/analytics/feature-flags.md).
