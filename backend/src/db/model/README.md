# Database models

Pydantic models of the main documents. They validate what is written and turn it into BSON.

| File | Document |
|------|----------|
| [`user.py`](user.py) | The account |
| [`profile.py`](profile.py) | The profile; new ones start with the most private settings |
| [`value.py`](value.py) | A value with its weight |
| [`goal.py`](goal.py) | A goal with its three levels |
| [`action.py`](action.py) | An action, its repeat rule and pauses |
| [`action_log.py`](action_log.py) | A check-in |
| [`notification.py`](notification.py) | A hidden reminder |
| [`base.py`](base.py), [`types.py`](types.py) | Shared base class and field types |

Other features define their documents in their own package, for example [`backend/src/social/models.py`](../../social/models.py) and
[`backend/src/rbac/models.py`](../../rbac/models.py).
