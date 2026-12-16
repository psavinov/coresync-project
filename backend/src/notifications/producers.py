"""Notification producers (I-08.18): the app events that put something in the inbox. Each calls `notify()` only.

    report_ready(user_id, report)          weekly / review snapshot stored (report/store.py)
    ai_weekly_summary(user_id, report_id, summary)   weekly AI recap stored (ai/weekly.py, I-16.09)
    role_changed(user_id, old, new)        role assignment changed (called by plan 7 billing / admin)
    new_login(user_id, device)             login from a new device (auth/security_alerts.py)
    password_changed(user_id)              password changed or reset (auth/password_reset.py)
    email_changed(user_id)                 email change confirmed (auth/email_change.py, B-018)
    mfa_enabled / mfa_disabled / mfa_recovery_codes_changed / recovery_code_used   (auth/mfa.py, I-13.04)
    passkey_added / passkey_removed        (auth/passkeys.py, I-13.20)

Social producers (invites, messages) come with plan 6. A producer never breaks its caller: errors are logged.
"""
import logging

from notifications.service import notify

log = logging.getLogger(__name__)


def _safe(fn):
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            log.exception("notification producer %s failed", fn.__name__)
            return None
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


@_safe
def report_ready(user_id, report, db=None):
    m = report.get("metrics") or {}
    counts = m.get("follow_through_counts") or {}            # RP-05: the in-app line says the numbers
    return notify(user_id, "report.ready", "REPORT_READY",
                  {"alignment": m.get("alignment"), "follow_through": m.get("follow_through"),
                   "done": counts.get("done"), "expected": counts.get("expected")},
                  data={"report_id": report["_id"], "trigger": report.get("trigger")},
                  dedupe_key=f"report:{report['_id']}", db=db)


@_safe
def ai_weekly_summary(user_id, report_id, summary, db=None):
    """I-16.09: the weekly AI recap is ready (stored on the weekly report). No text in the notification itself."""
    return notify(user_id, "insight.new", "AI_WEEKLY_SUMMARY", {},
                  data={"report_id": report_id, "kind": "ai_weekly_summary"},
                  dedupe_key=f"ai-weekly:{report_id}", db=db)


@_safe
def role_changed(user_id, old_role, new_role, db=None):
    return notify(user_id, "system.notice", "ROLE_CHANGED", {"old": old_role, "new": new_role},
                  data={"role": new_role}, db=db)


@_safe
def new_login(user_id, device, db=None):
    return notify(user_id, "security.alert", "NEW_LOGIN", {"device": device}, priority="high", db=db)


@_safe
def password_changed(user_id, db=None):
    return notify(user_id, "security.alert", "PASSWORD_CHANGED", priority="high", db=db)


@_safe
def email_changed(user_id, db=None):
    return notify(user_id, "security.alert", "EMAIL_CHANGED", priority="high", db=db)


@_safe
def mfa_enabled(user_id, db=None):
    return notify(user_id, "security.alert", "MFA_ENABLED", priority="high", db=db)


@_safe
def mfa_disabled(user_id, db=None):
    return notify(user_id, "security.alert", "MFA_DISABLED", priority="high", db=db)


@_safe
def mfa_recovery_codes_changed(user_id, db=None):
    return notify(user_id, "security.alert", "MFA_RECOVERY_CODES_CHANGED", priority="high", db=db)


@_safe
def recovery_code_used(user_id, db=None):
    return notify(user_id, "security.alert", "RECOVERY_CODE_USED", priority="high", db=db)


@_safe
def passkey_added(user_id, db=None):
    return notify(user_id, "security.alert", "PASSKEY_ADDED", priority="high", db=db)


@_safe
def passkey_removed(user_id, db=None):
    return notify(user_id, "security.alert", "PASSKEY_REMOVED", priority="high", db=db)
