# Job / webhook backlog

Background work runs on Dramatiq (Redis broker, namespace `coresync`) in the `worker` service; the `scheduler`
service enqueues the periodic jobs (reminders, digests, bounce mailbox, retention…). Queues: `default`, `email`,
`analytics`. Inbound webhooks (Stripe, plan 10) will be enqueued as jobs too, so a webhook backlog is handled the
same way. Tested on the E2E stack. Shorthand (`C`, `redis`): [README](README.md).

## Symptoms

- Grafana: "Jobs in progress" stuck, job errors/retries rising, or users report late emails/reminders.
- `$C ps worker scheduler` not healthy, or worker logs show repeated tracebacks.

## 1. Measure

```sh
for q in default email analytics; do echo "$q: $(redis llen coresync:$q) queued, $(redis zcard coresync:$q.XQ) dead"; done
redis zrange coresync:__heartbeats__ 0 -1           # one entry per live worker process
$C logs --since 15m worker | grep -iE "error|exception|retry" | tail -50
```

- **Queued grows, no errors** → not enough workers. Scale: `$C up -d --no-build --scale worker=3 worker`, or raise
  `--threads` in the worker command. Check Redis memory: `redis info memory | grep used_memory_human`.
- **Errors/retries** → a job fails. Find the actor in the logs; fix forward or roll back
  ([deploy-rollback.md](deploy-rollback.md)). Messages retry with backoff (`max_retries` per job) and then land in the
  dead-letter queue `coresync:<queue>.XQ`.
- **Nothing queued but work isn't happening** → the scheduler is down (`$C logs scheduler`). Only one scheduler
  enqueues at a time (leader election, I-08.14); restarting it is safe: `$C restart scheduler`.

## 2. Pause one queue (e.g. stop email while fixing SMTP)

Run the worker without that queue; its messages stay in Redis until a normal worker comes back:

```sh
$C stop worker
$C run -d --no-deps --name worker-no-email worker dramatiq jobs.registry --processes 1 --threads 4 --queues default analytics
# … fix the problem …
docker rm -fv worker-no-email && $C start worker      # the email queue drains; -v drops its anonymous volumes
```

Tested: 3 queued emails stayed queued while paused and were delivered (Mailpit) within seconds of the restart.

## 3. Dead letters

**Without a shell (I-12.10):** the admin API shows the same numbers and acts on single messages (staff with MFA, a
fresh login; every retry/discard is audited as `job.retry` / `job.discard`):

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/jobs/queues` | Per queue: `waiting`, `delayed` (scheduled retries), `in_progress`, `dead` |
| `GET /api/v1/admin/jobs/failed?queue=email&limit=50` | Dead letters, newest first: `id`, actor, retries, correlation id, arguments preview, traceback tail |
| `POST /api/v1/admin/jobs/failed/<id>/retry` | Enqueue it again with the retry count reset |
| `POST /api/v1/admin/jobs/failed/<id>/discard` | Delete it |

The duplicate warning below applies to a retry from the API too. With a shell, for many messages at once:

```sh
redis zcard coresync:email.XQ                          # how many
redis zrange coresync:email.XQ 0 9                     # message ids
redis hget coresync:email.XQ.msgs <message id>         # the message (actor, args) as JSON
```

Dead letters expire after 7 days (Dramatiq default). To retry them after a fix, re-enqueue from the API container
(the message JSON carries `actor_name`, `args`, `kwargs`):

```sh
$C exec -T api python - <<'PY'
import json, redis, os
from jobs import runtime, registry  # noqa: F401  (registers the actors)
import dramatiq
r = redis.Redis.from_url(os.environ["REDIS_URL"])
for mid, raw in r.hgetall("coresync:email.XQ.msgs").items():
    msg = json.loads(raw)
    dramatiq.get_broker().get_actor(msg["actor_name"]).send_with_options(args=msg["args"], kwargs=msg["kwargs"])
    r.hdel("coresync:email.XQ.msgs", mid); r.zrem("coresync:email.XQ", mid)
    print("requeued", msg["actor_name"], mid.decode())
PY
```

Before requeueing, think about duplicates: notification emails go through the `deliveries` ledger (I-11.06) and a
delivery already marked `sent` is never sent again, but plain templated emails (verification, password reset,
security alerts) have no such guard and would go out a second time. Emails to `undeliverable` addresses are skipped
on retry ([mass-bounce.md](mass-bounce.md)). Tested with a synthetic dead letter: requeued, run by the
worker, removed from the DLQ.
