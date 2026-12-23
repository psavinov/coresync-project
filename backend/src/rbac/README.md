# Roles, plans and limits

Answers "may this user do that, and how often?". Code asks about a feature, never about a plan's name.

| File | Contents |
|------|----------|
| [`features.py`](features.py) | Every gated feature and limit |
| [`seed.py`](seed.py) | The built-in roles and what each includes |
| [`service.py`](service.py) | `entitlements(user_id)`: the user's roles merged into one answer |
| [`decorators.py`](decorators.py), [`usage.py`](usage.py) | Enforce a feature or limit in an endpoint, count usage |
| [`upgrades.py`](upgrades.py) | "Available on Premium" hints |
| [`assignments.py`](assignments.py), [`audit.py`](audit.py) | Give and take roles; every change is logged for good |
| [`admin.py`](admin.py), [`admin_controller.py`](admin_controller.py) | The gate for all staff endpoints, and the role API |
| [`me_controller.py`](me_controller.py) | What the signed-in user's plan includes |
| [`models.py`](models.py) | Documents |

Give someone a role with `python -m scripts.grant_role`. Full description: [roles and entitlements](../../../docs/security/rbac.md).
