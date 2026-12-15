"""B-115: goals get the user's own order among their siblings (same value, same parent goal): `goals.position`, 0
first. Existing goals are numbered by creation date, which is the order they were shown in. Idempotent: groups that
already have positions keep them; a goal without one goes after its positioned siblings."""
from collections import defaultdict


def up(db):
    groups = defaultdict(list)
    for goal in db.goals.find({}, {"user_id": 1, "value_id": 1, "parent_goal_id": 1, "create_date": 1, "position": 1}):
        groups[(goal["user_id"], goal.get("value_id"), goal.get("parent_goal_id"))].append(goal)
    for siblings in groups.values():
        siblings.sort(key=lambda g: (g.get("position") is None, g.get("position") or 0, g.get("create_date") or 0, g["_id"]))
        for position, goal in enumerate(siblings):
            if goal.get("position") != position:
                db.goals.update_one({"_id": goal["_id"]}, {"$set": {"position": position}})


def down(db):
    db.goals.update_many({"position": {"$exists": True}}, {"$unset": {"position": ""}})
