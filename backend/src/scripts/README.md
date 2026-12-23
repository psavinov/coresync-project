# Operator commands

Run them from `backend/src`, or inside the API container:

```sh
cd backend/src && ../.venv/bin/python -m scripts.<name>
docker compose exec api python -m scripts.<name>
```

| Command | What it does |
|---------|--------------|
| [`grant_role.py`](grant_role.py), [`revoke_role.py`](revoke_role.py) | Give or take a role; the way to make the first admin |
| [`seed_roles.py`](seed_roles.py) | Create or update the built-in roles |
| [`vapid_keys.py`](vapid_keys.py) | New key pair for browser notifications |
| [`rotate_chat_key.py`](rotate_chat_key.py), [`rotate_webhook_key.py`](rotate_webhook_key.py) | Re-encrypt under a new key |
| [`consistency_check.py`](consistency_check.py) | Find broken references between collections |
| [`backup_tool.py`](backup_tool.py) | Encryption and pruning, used by the backup scripts |
| [`stripe_sync.py`](stripe_sync.py), [`stripe_lifecycle.py`](stripe_lifecycle.py) | Put the price list into Stripe; test a subscription's life |
| [`seed_coaching_demo.py`](seed_coaching_demo.py) | Demo data for the AI coach |
| [`dump_openapi.py`](dump_openapi.py), [`api_diff.py`](api_diff.py) | Used by `make api-diff` |
| [`postman_collection.py`](postman_collection.py) | Used by `make api-postman`: the [Postman collection](../../../docs/api/postman/README.md) |
| [`metrics_catalog.py`](metrics_catalog.py), [`measure_series.py`](measure_series.py) | The metric list, and how many series the app exports |

Key rotation step by step: [runbook](../../../docs/runbooks/secret-rotation.md).
