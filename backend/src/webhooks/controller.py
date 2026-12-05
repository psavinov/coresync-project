"""`/users/<id>/webhooks` (I-15.13): manage outgoing webhook endpoints and read their delivery log (Premium)."""
import json
from typing import Annotated, Literal, Optional

from flask import Blueprint, current_app
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.decorators import require_enabled, requires_feature
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from webhooks import service

bp = Blueprint("webhooks", __name__)

Event = Literal["action.completed", "goal.achieved", "report.ready"]
Url = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=2000)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
DELIVERY_PAGE = 50


class WebhookCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: Url
    events: list[Event] = Field(min_length=1, max_length=len(service.EVENTS))
    description: Optional[Description] = None


class WebhookUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: Optional[Url] = None
    events: Optional[list[Event]] = Field(default=None, min_length=1, max_length=len(service.EVENTS))
    description: Optional[Description] = None
    active: Optional[bool] = None


def _unsafe(exc):
    return error(400, f"The webhook URL {exc}.", code="WEBHOOK_URL_NOT_ALLOWED")


def _check(url):
    service.check_url(url, allow_http=bool(current_app.config.get("webhooks_allow_http")))


def _dump(data, status=200):
    return json.dumps(data, default=custom_json_util), status


def _own(user_id, webhook_id):
    return get_db()[service.COLLECTION].find_one({"_id": webhook_id, "user_id": user_id})


@bp.route("/users/<user_id>/webhooks", methods=["GET"])
@returns_json
@token_required
def list_webhooks(user_id):
    """Endpoints, newest first (listing works on any plan, so a downgraded account still sees and can delete them)."""
    docs = get_db()[service.COLLECTION].find({"user_id": user_id}).sort("created_at", -1)
    return _dump({"items": [service.public(d) for d in docs]})


@bp.route("/users/<user_id>/webhooks", methods=["POST"])
@rate_limit(20, 3600, "webhook_write")
@returns_json
@token_required
@requires_feature(service.FEATURE)
def create_webhook(user_id):
    """New endpoint. The response holds `secret` (whsec_…) for verifying signatures: it's shown only this once."""
    data = WebhookCreate(**json_body())
    db = get_db()
    if db[service.COLLECTION].count_documents({"user_id": user_id}) >= service.MAX_PER_USER:
        return error(400, f"You can have up to {service.MAX_PER_USER} webhooks.", code="WEBHOOK_LIMIT")
    try:
        _check(data.url)
    except service.UnsafeURL as exc:
        return _unsafe(exc)
    doc, secret = service.create(db, user_id, data.url, data.events, data.description)
    return _dump({**service.public(doc), "secret": secret}, 201)


@bp.route("/users/<user_id>/webhooks/<webhook_id>", methods=["PATCH"])
@rate_limit(20, 3600, "webhook_write")
@returns_json
@token_required
def update_webhook(user_id, webhook_id):
    """Change the URL, events, description or `active`. Re-enabling (also after automatic disabling) needs Premium."""
    data = WebhookUpdate(**json_body())
    doc = _own(user_id, webhook_id)
    if not doc:
        return not_found("Webhook")
    changes = data.model_dump(exclude_none=True)
    if "url" in changes:
        try:
            _check(changes["url"])
        except service.UnsafeURL as exc:
            return _unsafe(exc)
    if changes.get("active") or "url" in changes:
        require_enabled(service.FEATURE)
    if changes.get("active"):
        changes.update(disabled_reason=None, consecutive_failures=0)
    if "events" in changes:
        changes["events"] = sorted(set(changes["events"]))
    if changes:
        changes["updated_at"] = service.utcnow()
        get_db()[service.COLLECTION].update_one({"_id": webhook_id}, {"$set": changes})
    return _dump(service.public(_own(user_id, webhook_id)))


@bp.route("/users/<user_id>/webhooks/<webhook_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_webhook(user_id, webhook_id):
    db = get_db()
    if not db[service.COLLECTION].delete_one({"_id": webhook_id, "user_id": user_id}).deleted_count:
        return not_found("Webhook")
    db[service.DELIVERIES].delete_many({"webhook_id": webhook_id})
    return "", 204


@bp.route("/users/<user_id>/webhooks/<webhook_id>/secret", methods=["POST"])
@rate_limit(20, 3600, "webhook_write")
@returns_json
@token_required
@requires_feature(service.FEATURE)
def rotate_webhook_secret(user_id, webhook_id):
    """A new signing secret, shown once; the old one stops working immediately."""
    doc = _own(user_id, webhook_id)
    if not doc:
        return not_found("Webhook")
    return _dump({"secret": service.rotate_secret(get_db(), doc)})


@bp.route("/users/<user_id>/webhooks/<webhook_id>/test", methods=["POST"])
@rate_limit(10, 3600, "webhook_test")
@returns_json
@token_required
@requires_feature(service.FEATURE)
def test_webhook(user_id, webhook_id):
    """Send a `ping` event now and return the logged attempt (works for inactive endpoints too)."""
    db = get_db()
    doc = _own(user_id, webhook_id)
    if not doc:
        return not_found("Webhook")
    delivery_id = service.queue_delivery(db, {**doc, "active": True}, service.TEST_EVENT,
                                         {"webhook_id": webhook_id, "message": "Hello from CoreSync"})
    hook_state = {k: doc.get(k) for k in ("active", "disabled_reason")}
    db[service.COLLECTION].update_one({"_id": webhook_id}, {"$set": {"active": True, "disabled_reason": None}})
    try:
        service.deliver(db, delivery_id)
    finally:
        db[service.COLLECTION].update_one({"_id": webhook_id}, {"$set": hook_state})
    delivery = db[service.DELIVERIES].find_one({"_id": delivery_id})
    if delivery["status"] == "pending":             # a test isn't retried
        db[service.DELIVERIES].update_one({"_id": delivery_id}, {"$set": {"status": "failed", "next_attempt_at": None}})
        delivery["status"] = "failed"
    return _dump(service.public_delivery(delivery, with_payload=True))


@bp.route("/users/<user_id>/webhooks/<webhook_id>/deliveries", methods=["GET"])
@returns_json
@token_required
def list_webhook_deliveries(user_id, webhook_id):
    """The delivery log (last 30 days), newest first: status, every attempt with its HTTP status, error and time."""
    if not _own(user_id, webhook_id):
        return not_found("Webhook")
    docs = get_db()[service.DELIVERIES].find({"webhook_id": webhook_id}).sort("created_at", -1).limit(DELIVERY_PAGE)
    return _dump({"items": [service.public_delivery(d, with_payload=True) for d in docs]})


@bp.route("/users/<user_id>/webhooks/<webhook_id>/deliveries/<delivery_id>/redeliver", methods=["POST"])
@rate_limit(30, 3600, "webhook_redeliver")
@returns_json
@token_required
@requires_feature(service.FEATURE)
def redeliver_webhook(user_id, webhook_id, delivery_id):
    db = get_db()
    if not _own(user_id, webhook_id) or not db[service.DELIVERIES].find_one({"_id": delivery_id, "webhook_id": webhook_id}):
        return not_found("Delivery")
    service.redeliver(db, delivery_id)
    return _dump(service.public_delivery(db[service.DELIVERIES].find_one({"_id": delivery_id})), 202)
