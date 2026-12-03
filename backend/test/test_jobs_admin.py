"""Admin API for background jobs (I-12.10): queue depth, dead letters, retry and discard; admin-only, audited."""
import fakeredis
import pytest
from dramatiq import Message, Worker

from conftest import APP, auth, insert_user, make_admin
from jobs import enqueue, job
from jobs import runtime as broker_module
from jobs.inspect import RedisInspector, StubInspector, inspector

API = "/api/v1/admin/jobs"
STATE = {"fail": True, "runs": 0}


@job(queue="admin_test", max_retries=0, min_backoff_ms=1, max_backoff_ms=2)
def sometimes_fails(value):
    STATE["runs"] += 1
    if STATE["fail"]:
        raise RuntimeError(f"boom {value}")


@pytest.fixture
def stub(db):
    broker = broker_module.broker
    broker_module.set_app(APP)
    broker.flush_all()
    broker.dead_letters_by_queue.pop("admin_test", None)
    STATE.update(fail=True, runs=0)
    worker = Worker(broker, worker_timeout=50)
    worker.start()
    yield broker
    worker.stop()
    broker.flush_all()
    broker.dead_letters_by_queue.pop("admin_test", None)


def _fail_one(stub, value="x"):
    enqueue(sometimes_fails, value, correlation_id="req-1")
    stub.join("admin_test", fail_fast=False)


def test_queues_and_failed_list(client, stub, admin_headers):
    _fail_one(stub)
    queues = {q["queue"]: q for q in client.get(f"{API}/queues", headers=admin_headers).get_json()["items"]}
    assert queues["admin_test"]["dead"] == 1 and queues["admin_test"]["waiting"] == 0
    items = client.get(f"{API}/failed?queue=admin_test", headers=admin_headers).get_json()["items"]
    assert len(items) == 1
    item = items[0]
    assert item["actor"] == "sometimes_fails" and item["queue"] == "admin_test"
    assert item["correlation_id"] == "req-1" and "boom x" in item["traceback"] and "'x'" in item["arguments"]


def test_retry_requeues_and_audits(client, db, stub, admin_headers):
    _fail_one(stub)
    failed_id = client.get(f"{API}/failed", headers=admin_headers).get_json()["items"][0]["id"]
    STATE["fail"] = False
    res = client.post(f"{API}/failed/{failed_id}/retry", headers=admin_headers)
    assert res.status_code == 200 and res.get_json()["actor"] == "sometimes_fails"
    stub.join("admin_test", fail_fast=False)
    assert STATE["runs"] == 2 and not stub.dead_letters_by_queue["admin_test"]
    entry = db.audit_log.find_one({"action": "job.retry"})
    assert entry["target_id"] == failed_id and entry["after"]["queue"] == "admin_test"
    assert client.post(f"{API}/failed/{failed_id}/retry", headers=admin_headers).status_code == 404


def test_discard_deletes_and_audits(client, db, stub, admin_headers):
    _fail_one(stub)
    failed_id = client.get(f"{API}/failed", headers=admin_headers).get_json()["items"][0]["id"]
    assert client.post(f"{API}/failed/{failed_id}/discard", headers=admin_headers).status_code == 200
    assert client.get(f"{API}/failed", headers=admin_headers).get_json()["items"] == []
    assert db.audit_log.count_documents({"action": "job.discard", "target_id": failed_id}) == 1
    assert STATE["runs"] == 1


def test_only_admin_access(client, db, stub, user, headers):
    insert_user(db, user_id="m1", email="m1@example.com", email_verified=True, mfa={"enabled": True})
    from rbac.assignments import grant
    grant(db, "m1", "moderator", granted_by="t")
    for h in (headers, auth("m1", mfa=True)):                 # a regular user and a moderator
        assert client.get(f"{API}/queues", headers=h).status_code == 403
        assert client.post(f"{API}/failed/x/retry", headers=h).status_code == 403
    assert client.get(f"{API}/queues").status_code == 401


def test_inspector_picks_the_broker():
    assert isinstance(inspector(broker_module.broker), StubInspector)


class FakeRedisBroker:
    """Enough of RedisBroker for the inspector: fakeredis can't run Dramatiq's Lua script without lupa."""
    namespace = "coresync"

    def __init__(self):
        self.client = fakeredis.FakeRedis()
        self.enqueued = []

    def get_declared_queues(self):
        return {"default", "default.DQ"}

    def enqueue(self, message):
        self.enqueued.append(message)


def test_redis_inspector_reads_dramatiq_keys():
    broker = FakeRedisBroker()
    r = broker.client
    r.rpush("coresync:default", "a", "b")
    r.hset("coresync:default.DQ.msgs", "c", "{}")
    r.sadd("coresync:__acks__.w1.default", "d")
    dead = Message(queue_name="default", actor_name="send_email", args=("u1",), kwargs={},
                   options={"retries": 5, "traceback": "Traceback…\nSMTPError", "redis_message_id": "r1",
                            "correlation_id": "c1"})
    r.zadd("coresync:emails.XQ", {"r1": 1_700_000_000_000})
    r.hset("coresync:emails.XQ.msgs", "r1", dead.encode())
    ins = RedisInspector(broker)
    queues = {q["queue"]: q for q in ins.queues()}
    assert queues["default"] == {"queue": "default", "waiting": 2, "delayed": 1, "in_progress": 1, "dead": 0}
    assert queues["emails"]["dead"] == 1
    [item] = ins.failed()
    assert (item["id"], item["actor"], item["retries"], item["queue"]) == ("r1", "send_email", 5, "emails")
    assert item["failed_at"].year == 2023
    assert ins.retry("r1") == {"actor": "send_email", "queue": "emails"}
    [again] = broker.enqueued
    assert again.queue_name == "default" and "retries" not in again.options and "redis_message_id" not in again.options
    assert again.options["correlation_id"] == "c1"
    assert ins.failed() == [] and ins.retry("r1") is None and ins.discard("r1") is None


@pytest.fixture
def admin_headers(db):
    return make_admin(db)
