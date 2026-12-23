# Outgoing webhooks

Signed HTTP calls to a user's own address when something happens in their account (Premium).

| File | Contents |
|------|----------|
| [`service.py`](service.py) | Events, signatures, delivery and retries |
| [`controller.py`](controller.py) | Manage endpoints and read the delivery log |

Addresses in private networks are refused. Format and signature check for receivers: [webhooks](../../../docs/api/webhooks.md).
