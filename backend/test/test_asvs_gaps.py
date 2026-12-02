"""B-021 (Cache-Control: no-store on API responses) and B-022 (security event logging), from the I-13.15 ASVS pass."""
import logging


def test_api_responses_are_not_stored(client):
    assert client.get("/ping").headers["Cache-Control"] == "no-store"


def test_failed_login_is_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="coresync.security"):
        client.post("/auth/login", headers={"Authorization": "Basic bm9ib2R5QGV4YW1wbGUuY29tOnh4eHh4eHh4"})
    events = [getattr(r, "event", None) for r in caplog.records]
    assert "login_failed" in events
