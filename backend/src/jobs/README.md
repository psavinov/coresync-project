# Background jobs

Work that doesn't belong in a request. The **worker** (Dramatiq, Redis) runs jobs; the **scheduler** starts the periodic ones.

| File | Contents |
|------|----------|
| [`__init__.py`](__init__.py) | The `@job` decorator and the conventions |
| [`registry.py`](registry.py) | Imports every job module; a job that's missing here never runs |
| [`scheduler.py`](scheduler.py) | The periodic jobs and their times |
| [`schedules.py`](schedules.py) | "Every Sunday at 18:00 in the user's time zone" |
| [`runtime.py`](runtime.py) | Broker setup |
| [`inspect.py`](inspect.py), [`observability.py`](observability.py) | Queue depth, failed jobs, metrics |

| Jobs | Files |
|------|-------|
| Reminders, delivery, digests | [`reminders.py`](reminders.py), [`delivery.py`](delivery.py), [`digests.py`](digests.py) |
| Weekly report and AI summary | [`weekly_reports.py`](weekly_reports.py), [`ai.py`](ai.py) |
| Community matching | [`matching.py`](matching.py) |
| Mailboxes | [`bounces.py`](bounces.py), [`support_mailbox.py`](support_mailbox.py) |
| Deleting old data | [`retention.py`](retention.py), [`report_retention.py`](report_retention.py), [`archive.py`](archive.py), [`maintenance.py`](maintenance.py) |
| The rest | [`alerts.py`](alerts.py), [`analytics.py`](analytics.py), [`billing.py`](billing.py), [`derived.py`](derived.py), [`suggestions.py`](suggestions.py), [`webhooks.py`](webhooks.py) |

Every job must be safe to run twice: it can be retried or delivered again. When jobs pile up:
[runbook](../../../docs/runbooks/job-backlog.md).
