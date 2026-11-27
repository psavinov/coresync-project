"""Compare two report snapshots (I-02.19) and explain the score change (I-02.24).

`diff(older, newer)` works on stored snapshots only, so it's reproducible. `explain()` adds what the change log
(I-02.23) says happened in between. Both return codes + params; the frontend renders the sentences (plan 1).
"""
from report import rules
from util.time_util import iso_utc


def _by_id(items):
    return {item["_id"]: item for item in items}


def _delta(new, old):
    if new is None or old is None:
        return None
    return round(new - old, 4)


def diff(older, newer):
    ov, nv = _by_id(older["inputs"]["values"]), _by_id(newer["inputs"]["values"])
    og, ng = _by_id(older["inputs"]["goals"]), _by_id(newer["inputs"]["goals"])
    om, nm = older["metrics"], newer["metrics"]
    status_changes, by_value = [], {}
    for vid, value in nv.items():
        old_m, new_m = om["by_value"].get(vid), nm["by_value"].get(vid)
        if old_m and new_m:
            if old_m["status"] != new_m["status"]:
                status_changes.append({"value_id": vid, "title": value.get("title"), "from": old_m["status"],
                                       "to": new_m["status"]})
            by_value[vid] = {"importance": _delta(new_m["importance"], old_m["importance"]),
                             "effort": _delta(new_m["effort"], old_m["effort"])}
    achieved = [gid for gid, goal in ng.items() if goal.get("achieved") and not (og.get(gid) or {}).get("achieved")]
    targets_added = [gid for gid, goal in ng.items() if gid in og and sum(
        goal.get(f"has_{lvl}") and not og[gid].get(f"has_{lvl}") for lvl in ("min", "mid", "max"))]
    old_ft, new_ft = om.get("follow_through_counts") or {}, nm.get("follow_through_counts") or {}
    return {
        "a": {"id": older["_id"], "created_at": older["created_at"], "period": older["period"]},
        "b": {"id": newer["_id"], "created_at": newer["created_at"], "period": newer["period"]},
        "same_algorithm": older.get("algorithm_version") == newer.get("algorithm_version"),
        "values_added": [{"id": i, "title": nv[i].get("title")} for i in nv.keys() - ov.keys()],
        "values_removed": [{"id": i, "title": ov[i].get("title")} for i in ov.keys() - nv.keys()],
        "goals_added": sorted(ng.keys() - og.keys()),
        "goals_removed": sorted(og.keys() - ng.keys()),
        "goals_achieved": sorted(achieved),
        "goals_with_new_targets": sorted(targets_added),
        "status_changes": sorted(status_changes, key=lambda c: c["value_id"]),
        "by_value": by_value,
        "alignment": {"from": om.get("alignment"), "to": nm.get("alignment"),
                      "delta": _delta(nm.get("alignment"), om.get("alignment"))},
        "follow_through": {"from": om.get("follow_through"), "to": nm.get("follow_through"),
                           "delta": _delta(nm.get("follow_through"), om.get("follow_through"))},
        "check_ins_done": {"from": old_ft.get("done"), "to": new_ft.get("done")},
    }


def explain(older, newer, changes):
    """Ranked reasons for the score change: [{code, params}]. `changes` = entity_changes between the snapshots."""
    d = diff(older, newer)
    reasons = []
    delta = d["alignment"]["delta"]
    if delta is not None:
        reasons.append({"code": "SCORE_CHANGED", "params": {"delta": delta, "since": iso_utc(older["created_at"])}})
    if d["goals_with_new_targets"]:
        reasons.append({"code": "TARGETS_ADDED", "params": {"count": len(d["goals_with_new_targets"])}})
    done = d["check_ins_done"]["to"]
    if done:
        reasons.append({"code": "CHECK_INS_DONE", "params": {"count": done,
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
    for change in d["status_changes"]:
        reasons.append({"code": "VALUE_STATUS_CHANGED", "params": change})
    return reasons
