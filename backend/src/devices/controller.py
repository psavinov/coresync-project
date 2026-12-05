"""`/users/<id>/devices` (I-15.10): register / list / unregister native-app devices for push."""
import json
from typing import Annotated, Literal, Optional

from flask import Blueprint, g
from pydantic import BaseModel, ConfigDict, StringConstraints

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from devices import service
from util.http import json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit

bp = Blueprint("devices", __name__)


class DeviceRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    platform: Literal["ios", "android"]
    # FCM registration tokens are ~160 chars, APNs device tokens 64 hex; leave room for both.
    token: Annotated[str, StringConstraints(min_length=16, max_length=4096, pattern=r"^[\x21-\x7e]+$")]
    app_version: Optional[Annotated[str, StringConstraints(max_length=32, pattern=r"^[0-9A-Za-z.+-]+$")]] = None
    locale: Optional[Annotated[str, StringConstraints(max_length=35, pattern=r"^[A-Za-z]{2,8}([-_][A-Za-z0-9]{1,8})*$")]] = None


def _session():
    return (getattr(g, "auth_claims", None) or {}).get("sid")


@bp.route("/users/<user_id>/devices", methods=["POST"])
@rate_limit(30, 3600, "device_register")
@returns_json
@token_required
def register_device(user_id):
    """Register this device's push token (or refresh it: same token = same device). Call it after sign-in and
    whenever the OS hands out a new token or the app version or language changes."""
    data = DeviceRegistration(**json_body())
    doc = service.register(get_db(), user_id, _session(), data.platform, data.token, data.app_version, data.locale)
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
