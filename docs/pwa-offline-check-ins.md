# Offline check-ins (I-15.12)

Today works without a connection: Done/Skip are saved on the device and sent when the connection returns.

* `frontend/coresync/src/util/offlineQueue.js`: IndexedDB database `coresync-offline`, store `check-ins` (memory
  where IndexedDB isn't available), one entry per occurrence `user:action:date` with the status and the
  `Idempotency-Key` it was queued with. A later different status for the same occurrence replaces it (new key).
* When: the browser is offline or the app started offline (`profile.offline`), or an online check-in fails with a
  network error (status 0; the client already retried once, I-15.05).
* Flush: `useCheckInQueue` on mount, when `online` fires and when a token appears (offline start → signed in
  again). Oldest first; stops at the first network error. 2xx and final 4xx remove the entry; 401/408/429/5xx keep
  it. One flush at a time per tab; across tabs the shared Idempotency-Key makes a double send harmless.
* No duplicates: the same key → the server's stored response (24 h), so a check-in whose answer was lost isn't
  created twice (`offlineQueue.test.js`).
* Today counts queued check-ins as done/skipped, shows "N check-ins saved on this device" (or "Syncing…"), offers
  Undo (removes the queued entry) and a toast when they sync. Logout clears the queue.
* Not queued: undoing a check-in that already reached the server, editing, deleting: those still need a connection.
