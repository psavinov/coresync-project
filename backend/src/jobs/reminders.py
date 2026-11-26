"""Reminder scheduler (I-08.12, plans/08 §8.3.2): every minute, turn due `reminder_schedule` rows into
`reminder.due` notifications. Safe with several workers: rows are leased, and the dedupe key
`reminder:<action>:<local date>` makes a repeated send a no-op."""
import logging
import os
import socket

from jobs import _db, job

log = logging.getLogger("jobs.reminders")
WORKER_ID = f"{socket.gethostname()}:{os.getpid()}"


@job(queue="default", max_retries=1, time_limit_seconds=55)
def send_due_reminders():
    from util.reminder_schedule import run_due
    counts = run_due(_db(), WORKER_ID)
    if counts:
        log.info("reminders: %s", counts)
    return counts
