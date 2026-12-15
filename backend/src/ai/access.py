"""Who may get an AI draft right now (I-16.04 quotas and kill switch, plans/16 §16.3 "Cost control").

Endpoints don't call `service.generate` directly; they call `run()`:

    try:
        result = ai.access.run(db, user, "report_explanation", {"value_id": vid}, language=lang)
    except access.Blocked as exc:
        return exc.response                 # 503 AI_DISABLED / 403 AI_OPT_IN_REQUIRED / LIMIT_REACHED
    except service.AIUnavailable:
        ...                                 # fall back to catalogue suggestions

Checks, in order:

1. **Kill switch**: flag `ai_kill_switch` (I-14.08; seeded off). Turning it on (`PATCH /api/v1/admin/flags/
   ai_kill_switch {"enabled": true}`) stops every AI call on the next request in every process; use it when the
   monthly budget is spent or a back-end misbehaves. Targeting/rollout work as usual (e.g. kill for one locale).
   Setting `AI_DISABLED=1` does the same without a database write.
2. **Opt-in** (I-16.05): consent kind `ai_suggestions` (`users.ai_opt_in`), off by default → 403
   `AI_OPT_IN_REQUIRED`. Background jobs check it too: nobody gets AI output without opting in.
3. **Daily quota** `ai.requests_per_day` (RBAC, I-07.06): Premium 30, Advanced 10, Free 3. One unit is taken before
   the call and given back when the answer was a cache hit, a safety (resources) answer or no answer at all, so
   only fresh drafts count. Background jobs (the weekly summary) pass `quota=False`.
"""
import logging

from flags import is_enabled
from rbac import usage as counters
from rbac.decorators import Denied, check_limit
from util.http import error

log = logging.getLogger(__name__)

KILL_SWITCH = "ai_kill_switch"
QUOTA = "ai.requests_per_day"
KILL_SWITCH_DESCRIPTION = ("AI coaching kill switch (I-16.04). On: every AI draft endpoint answers 503 AI_DISABLED and "
                           "the weekly AI summary is skipped. Use it when the monthly AI budget is spent.")


class Blocked(Exception):
    """The user can't get an AI draft now; `response` is the `(json, status)` to return."""

    def __init__(self, response, reason):
        super().__init__(reason)
        self.response = response
        self.reason = reason


def _settings():
    try:
        from flask import current_app
        return current_app.config
    except RuntimeError:
        return {}


def killed(user=None, db=None):
    """True when AI is switched off (globally, or for this user by the flag's targeting)."""
    if str(_settings().get("ai_disabled") or "").lower() in ("1", "true", "yes"):
        return True
    try:
        return is_enabled(KILL_SWITCH, user, db)
    except Exception:                           # flags must never break a request; fail closed for AI
        log.warning("ai: kill switch unreadable, treating AI as off", exc_info=True)
        return True


def disabled_error():
    return error(503, "AI suggestions are switched off for now. Please try again later.", code="AI_DISABLED")


def opted_in(user):
    """The user turned AI suggestions on in Settings (consent `ai_suggestions`)."""
    return (user or {}).get("ai_opt_in") is True


def opt_in_error():
    return error(403, "Turn on AI suggestions in Settings to use this.", code="AI_OPT_IN_REQUIRED")


def check(db, user, quota=True):
    """Raise Blocked unless `user` may get a draft now. With `quota`, one unit is consumed (see `refund`)."""
    if killed(user, db):
        raise Blocked(disabled_error(), "killed")
    if not opted_in(user):
        raise Blocked(opt_in_error(), "opt_in")
    if quota:
        try:
            check_limit(QUOTA)
        except Denied as exc:
            raise Blocked(exc.response, "quota") from None


def refund(db, user_id):
    """Give back the unit `check` took (cache hit, safety answer, no answer)."""
    if counters.usage(db, user_id, QUOTA) > 0:
        counters.increment(db, user_id, QUOTA, -1)


def run(db, user, use_case, request=None, language="en", quota=True, **kwargs):
    """`check` + `service.generate`; fresh drafts keep their quota unit, everything else is refunded."""
    from ai import service
    try:
        check(db, user, quota=quota)
    except Blocked as exc:
        if exc.reason == "quota":                       # OB-07: counted without the user
            import metrics
            metrics.count("ai_requests_total", use_case=use_case,
                          provider=_settings().get("ai_provider") or "rules", outcome="quota")
        raise
    try:
        result = service.generate(db, user, use_case, request, language=language, **kwargs)
    except Exception:
        if quota:
            refund(db, user["_id"])
        raise
    if quota and (result.get("cached") or result.get("kind") != "draft"):
        refund(db, user["_id"])
    return result


def seed_flag(db, now=None):
    """Create the kill-switch flag, off (never touches an existing one). Returns True when created."""
    from flags.models import Flag
    from flags.service import bump_version
    from util.time_util import utcnow
    doc = Flag(_id=KILL_SWITCH, description=KILL_SWITCH_DESCRIPTION, enabled=False, rollout=100,
               updated_at=now or utcnow(), updated_by="seed").to_bson()
    created = db.flags.update_one({"_id": KILL_SWITCH}, {"$setOnInsert": doc}, upsert=True).upserted_id is not None
    if created:
        bump_version(db)
    return created
