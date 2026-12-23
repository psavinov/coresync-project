"""Compare two report snapshots (I-02.19) and explain the score change (I-02.24).

`diff(older, newer)` works on stored snapshots only, so it's reproducible. `explain()` adds what the change log
(I-02.23) says happened in between. Both return codes + params; the frontend renders the sentences (plan 1).
"""
from report import rules
from report.engine import points_lost
from util.time_util import iso_utc


def _by_id(items):
    return {item["_id"]: item for item in items}


def _delta(new, old):
    if new is None or old is None:
        return None
    return round(new - old, 4)


def _points(metrics):
    return points_lost(metrics.get("importance"), metrics.get("effort")) if metrics else 0.0


def _goal_events(vid, og, ng, achieved, targets_added):
    """What happened to one value's goals between the snapshots (RP-02: the reasons next to its waterfall step)."""
    def mine(ids, *docs):
        return sum(1 for gid in ids if any((d.get(gid) or {}).get("value_id") == vid for d in docs))
    return {"goals_achieved": mine(achieved, ng), "goals_added": mine(ng.keys() - og.keys(), ng),
            "goals_removed": mine(og.keys() - ng.keys(), og), "goals_with_new_targets": mine(targets_added, ng)}


def _side(metrics):
    if not metrics:
        return None
    return {"importance": metrics.get("importance"), "effort": metrics.get("effort"), "status": metrics.get("status")}


def diff(older, newer):
    ov, nv = _by_id(older["inputs"]["values"]), _by_id(newer["inputs"]["values"])
    og, ng = _by_id(older["inputs"]["goals"]), _by_id(newer["inputs"]["goals"])
    om, nm = older["metrics"], newer["metrics"]
    achieved = [gid for gid, goal in ng.items() if goal.get("achieved") and not (og.get(gid) or {}).get("achieved")]
    targets_added = [gid for gid, goal in ng.items() if gid in og and sum(
        goal.get(f"has_{lvl}") and not og[gid].get(f"has_{lvl}") for lvl in ("min", "mid", "max"))]
    status_changes, by_value = [], {}
    for vid in sorted(nv.keys() | ov.keys()):
        old_m, new_m = om["by_value"].get(vid), nm["by_value"].get(vid)
        title = (nv.get(vid) or ov.get(vid)).get("title")
        if old_m and new_m and old_m["status"] != new_m["status"]:
            status_changes.append({"value_id": vid, "title": title, "from": old_m["status"], "to": new_m["status"]})
        # RP-01: per value before → after, so the compare view can draw it without another request.
        # RP-02: points it cost on each side (0 where it didn't exist); the deltas add up to the score change.
        before, after = _points(old_m), _points(new_m)
        by_value[vid] = {"title": title,
                         "importance": _delta((new_m or {}).get("importance"), (old_m or {}).get("importance")),
                         "effort": _delta((new_m or {}).get("effort"), (old_m or {}).get("effort")),
                         "before": _side(old_m), "after": _side(new_m),
                         "points": {"from": before, "to": after, "delta": round(after - before, 4)},
                         "weight": {"from": (ov.get(vid) or {}).get("weight"), "to": (nv.get(vid) or {}).get("weight")},
                         "events": _goal_events(vid, og, ng, achieved, targets_added)}
    same = older.get("algorithm_version") == newer.get("algorithm_version")
    old_ft, new_ft = om.get("follow_through_counts") or {}, nm.get("follow_through_counts") or {}
    named = set(ng.keys() ^ og.keys()) | set(achieved) | set(targets_added)
    return {
        "a": {"id": older["_id"], "created_at": older["created_at"], "period": older["period"]},
        "b": {"id": newer["_id"], "created_at": newer["created_at"], "period": newer["period"]},
        "same_algorithm": same,
        "values_added": [{"id": i, "title": nv[i].get("title")} for i in nv.keys() - ov.keys()],
        "values_removed": [{"id": i, "title": ov[i].get("title")} for i in ov.keys() - nv.keys()],
        "goals_added": sorted(ng.keys() - og.keys()),
        "goals_removed": sorted(og.keys() - ng.keys()),
        "goals_achieved": sorted(achieved),
        "goals_with_new_targets": sorted(targets_added),
        # RP-01: titles as each snapshot stored them (snapshots before RP-01 have none: the frontend falls back)
        "goal_titles": {gid: (ng.get(gid) or og.get(gid)).get("title") for gid in sorted(named)},
        "status_changes": sorted(status_changes, key=lambda c: c["value_id"]),
        "by_value": by_value,
        "alignment": {"from": om.get("alignment"), "to": nm.get("alignment"),
                      "delta": _delta(nm.get("alignment"), om.get("alignment")) if same else None},
        "follow_through": {"from": om.get("follow_through"), "to": nm.get("follow_through"),
                           "delta": _delta(nm.get("follow_through"), om.get("follow_through"))},
        "check_ins_done": {"from": old_ft.get("done"), "to": new_ft.get("done")},
    }


def explain(older, newer, changes):
    """Reasons for the score change: [{code, params}], the score first, then value status changes, then the events
    behind them. `changes` = entity_changes between the snapshots."""
    d = diff(older, newer)
    reasons = []
    delta = d["alignment"]["delta"]
    if delta is not None:
        reasons.append({"code": "SCORE_CHANGED", "params": {"delta": delta, "since": iso_utc(older["created_at"])}})
    if not d["same_algorithm"]:               # I-02.26: the scores (and the statuses behind them) aren't comparable
        reasons.append({"code": "CALCULATION_CHANGED", "params": {}})
    for change in d["status_changes"] if d["same_algorithm"] else []:        # RI-001: what changed for a value before the events behind it
        reasons.append({"code": "VALUE_STATUS_CHANGED", "params": change})
    if d["goals_with_new_targets"]:
        reasons.append({"code": "TARGETS_ADDED", "params": {"count": len(d["goals_with_new_targets"])}})
    before, after = d["check_ins_done"]["from"] or 0, d["check_ins_done"]["to"] or 0
    if before or after:                       # RI-001: the change, not the newer total; nothing when both are 0
        reasons.append({"code": "CHECK_INS_CHANGED", "params": {"from": before, "to": after,
                                                                 "days": rules.FOLLOW_THROUGH_WINDOW_DAYS}})
    if d["goals_achieved"]:
        reasons.append({"code": "GOALS_ACHIEVED", "params": {"count": len(d["goals_achieved"])}})
    if d["goals_added"]:
        reasons.append({"code": "GOALS_ADDED", "params": {"count": len(d["goals_added"])}})
    if d["values_added"]:
        reasons.append({"code": "VALUES_ADDED", "params": {"count": len(d["values_added"])}})
    importance = {c["entity_id"] for c in changes if c["entity_type"] == "value" and c["field"] == "weight"}
    if importance:
        reasons.append({"code": "IMPORTANCE_CHANGED", "params": {"count": len(importance)}})
    archived = [c for c in changes if c["field"] in ("archived", "deleted") and c["entity_type"] in ("goal", "value")]
    if archived:
        reasons.append({"code": "ITEMS_REMOVED", "params": {"count": len(archived)}})
    return reasons
