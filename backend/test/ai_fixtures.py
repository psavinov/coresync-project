"""Planning data for the AI tests (I-16.01–16.03): two values, goals, daily actions and a week of check-ins."""
import datetime as dt

from conftest import insert_user

TODAY = dt.date(2026, 12, 6)          # a Sunday


def day(n):
    return (TODAY - dt.timedelta(days=n)).isoformat()


def seed(db, private_titles=False):
    user = insert_user(db, name="Ada Lovelace", email="ada.lovelace@example.com",
                       date_of_birth=dt.datetime(1990, 1, 2), gender="female",
                       location={"city": "Lisbon", "country": "PT", "lat": 38.72, "lng": -9.14},
                       timezone="Europe/Lisbon", phone="+351 912 345 678")
    family = "Call Ada's mum at +351 912 345 678" if private_titles else "Family"
    db.values.insert_many([
        {"_id": "val-family", "user_id": "u1", "title": family, "weight": 5},
        {"_id": "val-health", "user_id": "u1", "title": "Health", "weight": 3},
    ])
    db.goals.insert_many([
        {"_id": "goal-dinner", "user_id": "u1", "value_id": "val-family", "title": "Weekly dinner with lovelace family",
         "weight": 4, "min": "Once a month", "mid": "Every week", "max": "Twice a week"},
        {"_id": "goal-run", "user_id": "u1", "value_id": "val-health", "title": "Run 5k see https://run.example/plan",
         "weight": 3},
    ])
    start = (TODAY - dt.timedelta(days=40)).isoformat()
    db.actions.insert_many([
        {"_id": "act-call", "user_id": "u1", "goal_id": "goal-dinner", "value_id": "val-family",
         "summary": "Call mom (ada.lovelace@example.com)", "repeat": True, "repeat_rule": "daily", "start_date": start},
        {"_id": "act-run", "user_id": "u1", "goal_id": "goal-run", "value_id": "val-health", "summary": "Evening run",
         "repeat": True, "repeat_rule": "daily", "start_date": start},
    ])
    logs = [{"user_id": "u1", "action_id": "act-call", "occurrence_date": day(n), "status": "done"} for n in range(6)]
    logs += [{"user_id": "u1", "action_id": "act-run", "occurrence_date": day(n), "status": "done"} for n in (0,)]
    db.action_logs.insert_many(logs)
    return user
