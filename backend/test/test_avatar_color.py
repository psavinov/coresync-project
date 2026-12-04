"""Generated default avatar (I-05.13): the session profile carries the favourite value's colour."""
import base64

from conftest import insert_user


def login(client):
    creds = base64.b64encode(b"ann@example.com:secret123").decode()
    return client.post("/auth/login", headers={"Authorization": f"Basic {creds}"}).get_json()


def test_avatar_color_is_the_most_important_values_colour(client, db):
    insert_user(db, user_id="u1", email="ann@example.com")
    assert login(client)["avatar_color"] is None                       # no values yet: the SPA picks a palette colour
    db.values.insert_many([
        {"_id": "v1", "user_id": "u1", "title": "Work", "weight": 3, "color": "#1565C0", "position": 1},
        {"_id": "v2", "user_id": "u1", "title": "Family", "weight": 5, "color": "#1F9D6B", "position": 2},
        {"_id": "v3", "user_id": "u1", "title": "Old", "weight": 9, "color": "#C2185B", "position": 0,
         "archived_at": __import__("datetime").datetime(2026, 1, 1)},
        {"_id": "v4", "user_id": "u1", "title": "Health", "weight": 5, "color": "#E5533D", "position": 0},
    ])
    assert login(client)["avatar_color"] == "#E5533D"                   # weight 5, first in the user's order
