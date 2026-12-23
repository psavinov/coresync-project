"""BR-17: while the `social` rollout flag is off, the social API is closed too, not just hidden in the SPA."""
import pytest

from conftest import auth
from flags.service import bump_version
from helpers import body

CLOSED = [("get", "/social/matches"), ("post", "/social/matches/x/dismiss"), ("post", "/social/invites"),
          ("get", "/social/invites"), ("post", "/social/invites/x/accept"), ("get", "/social/contacts"),
          ("delete", "/social/contacts/x"), ("get", "/social/conversations"),
          ("post", "/social/conversations/x/messages"), ("get", "/social/badge")]


def social(db, **fields):
    db.flags.update_one({"_id": "social"}, {"$set": fields})
    bump_version(db)


@pytest.mark.parametrize("method, path", CLOSED)
def test_closed_while_the_flag_is_off(client, db, user, method, path):
    social(db, enabled=False, rollout=0)
    resp = getattr(client, method)(path, headers=auth(user["_id"]), json={})
    assert resp.status_code == 404 and body(resp)["code"] == "SOCIAL_OFF"


def test_a_fresh_database_has_community_off(client, db, user):
    """I-06.27: Community is frozen; only an admin turns it on (docs/beta.md, "When Community comes back")."""
    import mongomock

    from migrations import MigrationRunner
    fresh = mongomock.MongoClient().get_database("fresh")
    MigrationRunner(fresh).upgrade()
    flag = fresh.flags.find_one({"_id": "social"})
    assert (flag["enabled"], flag["rollout"], flag["targeting"]["cohorts"]) == (False, 0, ["beta"])
    social(db, enabled=flag["enabled"], rollout=flag["rollout"], targeting=flag["targeting"])
    db.users.update_one({"_id": user["_id"]}, {"$set": {"cohorts": ["beta"]}})                  # not even for the cohort
    assert body(client.get("/social/matches", headers=auth(user["_id"])))["code"] == "SOCIAL_OFF"
    assert client.get("/me/entitlements", headers=auth(user["_id"])).get_json()["flags"]["social"] is False


def test_safety_tools_stay_open(client, db, user):
    social(db, enabled=False, rollout=0)
    assert client.get("/social/blocks", headers=auth(user["_id"])).status_code == 200


def test_a_beta_cohort_can_be_let_in(client, db, user):
    social(db, enabled=True, rollout=100, targeting={"cohorts": ["beta"]})
    assert body(client.get("/social/contacts", headers=auth(user["_id"])))["code"] == "SOCIAL_OFF"
    db.users.update_one({"_id": user["_id"]}, {"$set": {"cohorts": ["beta"]}})
    assert client.get("/social/contacts", headers=auth(user["_id"])).status_code == 200


def test_open_when_on(client, db, user):
    assert client.get("/social/contacts", headers=auth(user["_id"])).status_code == 200
