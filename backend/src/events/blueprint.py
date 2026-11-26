"""`/events/*` blueprint (I-08.08). The stream endpoint itself is I-08.09."""
from flask import Blueprint

bp = Blueprint("events", __name__)


@bp.route("/events/health", methods=["GET"])
def events_health():
    from events.streams import get_router
    router = get_router()
    return {"status": "ok", "streams": len(router.all_streams())}
