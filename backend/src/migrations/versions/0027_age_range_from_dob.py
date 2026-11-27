"""B-008: back-fill `users.age_range` from `date_of_birth` for users who have one (the age range used to be a
separate choice and could be empty or contradict the date). Users without a date of birth keep their choice."""
import datetime

from util.age import age_range_for


def up(db):
    today = datetime.date.today()
    for user in db.users.find({"date_of_birth": {"$ne": None}}, {"date_of_birth": 1, "age_range": 1}):
        derived = age_range_for(user["date_of_birth"], today)
        if derived != user.get("age_range"):
            db.users.update_one({"_id": user["_id"]}, {"$set": {"age_range": derived}})


def down(db):
    pass   # the previous (empty or hand-picked) values aren't recoverable, and the derived ones are correct
