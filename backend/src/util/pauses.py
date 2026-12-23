"""Pauses (I-04.30): local days on which an action isn't due (db.model.action.Pause: `from` inclusive, `until` = the
first active day again, missing = until resumed). `util.date_util.is_paused` reads them, so Today, reminders, the
calendar feed and the report all leave the same days out.

`source` says who paused: `action` (that action), `account` ("Pause everything", also kept as `users.paused`) or `renew`
(the gap closed by renewing an ended action, I-04.28). Resuming everything ends the account pauses only, so an action
that was paused on its own stays paused.
"""
import datetime as dt

from util.archive import ACTIVE
from util.time_util import utcnow

DAY = dt.timedelta(days=1)


def is_open(pause, today):
    """True while the pause runs or is still ahead."""
    return bool(pause) and (not pause.get("until") or pause["until"] > today.isoformat())


def start_day(db, action, today):
    """The first paused day: today, or tomorrow when today is checked in already (that check-in keeps counting)."""
    logged = db.action_logs.find_one({"action_id": action["_id"], "occurrence_date": today.isoformat()}, {"_id": 1})
    return today + DAY if logged else today


def started(pauses, source, first, until, today):
    """`pauses` with an open pause of `source`: a running one keeps its start and gets the new end."""
    out, running = [], None
    for pause in pauses or []:
        if pause.get("source") == source and is_open(pause, today):
            running = running or pause
        else:
            out.append(pause)
    begin = running["from"] if running else first.isoformat()
    if until and until.isoformat() <= begin:                  # nothing left to pause
        return out
    return [*out, {"from": begin, **({"until": until.isoformat()} if until else {}), "source": source}]


def ended(pauses, today, source=None):
    """`pauses` with the open ones (of `source`, or all) ending today, so today is due again."""
    out = []
    for pause in pauses or []:
        if is_open(pause, today) and source in (None, pause.get("source")):
            if pause["from"] >= today.isoformat():
                continue                                       # hadn't started: nothing to remember
            pause = {**pause, "until": today.isoformat()}
        out.append(pause)
    return out


def _update_all(db, user_id, change):
    """Write `change(action)` → new pauses on the user's active actions; their versions move on (I-15.06)."""
    for action in db.actions.find({"user_id": user_id, **ACTIVE}):
        pauses = change(action)
        if pauses != (action.get("pauses") or []):
            db.actions.update_one({"_id": action["_id"]}, {"$set": {"pauses": pauses, "last_modified_date": utcnow()},
                                                           "$inc": {"version": 1}})


def pause_everything(db, user, today, until=None):
    """Pause all active actions; returns the account's pause `{from, until?}`."""
    user_id = user["_id"]
    _update_all(db, user_id, lambda a: started(a.get("pauses"), "account", start_day(db, a, today), until, today))
    begin = user["paused"]["from"] if is_open(user.get("paused"), today) else today.isoformat()
    paused = {"from": begin, **({"until": until.isoformat()} if until else {})}
    db.users.update_one({"_id": user_id}, {"$set": {"paused": paused}})
    return paused


def resume_everything(db, user, today):
    _update_all(db, user["_id"], lambda a: ended(a.get("pauses"), today, "account"))
    db.users.update_one({"_id": user["_id"]}, {"$unset": {"paused": ""}})
