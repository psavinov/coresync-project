"""`/users/<id>/devices` (I-15.10, I-11.15): register / list / unregister devices and browsers for push, and
`GET /push/config`, the key a browser needs to subscribe."""
import json
from typing import Annotated, Literal, Optional

from flask import Blueprint, g
from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator, model_validator

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from devices import service
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from web_push import crypto
from web_push import service as web_push

bp = Blueprint("devices", __name__)


class SubscriptionKeys(BaseModel):
    """`PushSubscription.toJSON().keys`."""
    model_config = ConfigDict(extra="forbid")

    p256dh: Annotated[str, StringConstraints(max_length=100)]
    auth: Annotated[str, StringConstraints(max_length=40)]

    @field_validator("p256dh")
    @classmethod
    def _point(cls, value):
        crypto.load_public_key(value)
        return value

    @field_validator("auth")
    @classmethod
    def _secret(cls, value):
        if len(crypto.b64decode(value)) != 16:
            raise ValueError("the auth secret is 16 bytes")
        return value


class DeviceRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    platform: Literal["ios", "android", "web"]
    # FCM registration tokens are ~160 chars, APNs device tokens 64 hex; leave room for both. A browser's
    # token is its push endpoint.
    token: Annotated[str, StringConstraints(min_length=16, max_length=4096, pattern=r"^[\x21-\x7e]+$")]
    app_version: Optional[Annotated[str, StringConstraints(max_length=32, pattern=r"^[0-9A-Za-z.+-]+$")]] = None
    locale: Optional[Annotated[str, StringConstraints(max_length=35, pattern=r"^[A-Za-z]{2,8}([-_][A-Za-z0-9]{1,8})*$")]] = None
    keys: Optional[SubscriptionKeys] = None

    @model_validator(mode="after")
    def _browser(self):
        if (self.platform == "web") != (self.keys is not None):
            raise ValueError("keys are for platform web, and required there")
        if self.platform == "web" and not web_push.is_push_endpoint(self.token):
            raise ValueError("token must be the endpoint of a browser push service")
        return self


def _session():
    return (getattr(g, "auth_claims", None) or {}).get("sid")


@bp.route("/push/config", methods=["GET"])
@returns_json
def push_config():
    """Whether browser notifications are available, and the `applicationServerKey` to subscribe with."""
    key = web_push.public_key()
    return json.dumps({"enabled": key is not None, "public_key": key})


@bp.route("/users/<user_id>/devices", methods=["POST"])
@rate_limit(30, 3600, "device_register")
@returns_json
@token_required
def register_device(user_id):
    """Register this device's push token (or refresh it: same token = same device). Call it after sign-in and
    whenever the OS hands out a new token or the app version or language changes."""
    data = DeviceRegistration(**json_body())
    vapid_key = web_push.public_key() if data.platform == "web" else None
    if data.platform == "web" and vapid_key is None:
        return error(409, "Browser notifications aren't available.", code="PUSH_UNAVAILABLE")
    doc = service.register(get_db(), user_id, _session(), data.platform, data.token, data.app_version, data.locale,
                           data.keys.model_dump() if data.keys else None, vapid_key)
    return json.dumps(service.public(doc, _session()), default=custom_json_util)


@bp.route("/users/<user_id>/devices", methods=["GET"])
@returns_json
@token_required
def list_devices(user_id):
    docs = get_db()[service.COLLECTION].find({"user_id": user_id}).sort("last_seen_at", -1)
    return json.dumps({"items": [service.public(d, _session()) for d in docs]}, default=custom_json_util)


@bp.route("/users/<user_id>/devices/<device_id>", methods=["DELETE"])
@returns_json
@token_required
def unregister_device(user_id, device_id):
    """Stop pushes to a device (the app calls it on sign-out; also from a device list in Settings)."""
    removed = get_db()[service.COLLECTION].delete_one({"_id": device_id, "user_id": user_id})
    if not removed.deleted_count:
        return not_found("Device")
    return "", 204
