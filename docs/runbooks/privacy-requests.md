# Failed data export / erasure request

Alert: `PrivacyRequestFailed`. Export and erasure run inside the request, so nothing is "pending"; a failure means the user got an error and the request is still owed within **30 days** (GDPR Art. 12).

1. Find the failure in the API logs (`$C logs --since 1h api | grep -iE "export|erasure|delete"`), fix the cause, ask the user to retry or run it for them.
2. Record the case in the breach/request register if the deadline is at risk ([breach-register.md](breach-register.md)).
3. After an erasure, confirm the deletion ledger holds the account ([backup-restore.md](backup-restore.md) §restore).
