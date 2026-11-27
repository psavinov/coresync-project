"""`/events/*` (I-08.08/I-08.09, plans/08 §8.3.4): the Server-Sent Events stream.

    GET /events/stream     Authorization: Bearer <access token>   [Last-Event-ID: <ulid>]

Frames: `id:` (notification ULID) / `event:` / `data:` (JSON). On connect: replay of stored notifications after
`Last-Event-ID` (or `?last_event_id=`, cap REPLAY_LIMIT), else an `unread.count` snapshot; then live events, a
`: keep-alive` comment every SSE_HEARTBEAT_SECONDS (20), and `session.reauth` when the token expires (the client
refreshes and reconnects with Last-Event-ID, so nothing is lost). Notifications already replayed are not sent
again live.
"""
import json
import queue
import time

from flask import Blueprint, Response, current_app, request, stream_with_context

from auth.tokens import AuthError, authenticate
from events import metrics
from db.connection import get_db
from notifications import repository
from notifications.service import public
from util.http import error

bp = Blueprint("events", __name__)

REPLAY_LIMIT = 100
HEARTBEAT_SECONDS = 20
HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


def frame(event, data, event_id=None):
    lines = [f"id: {event_id}"] if event_id else []
    lines += [f"event: {event}", f"data: {json.dumps(data, separators=(',', ':'), default=str)}"]
    return "\n".join(lines) + "\n\n"


@bp.route("/events/health", methods=["GET"])
def events_health():
    from events.streams import get_router
    return {"status": "ok", "streams": len(get_router().all_streams())}


@bp.route("/events/stream", methods=["GET"])
def event_stream():
    from events.streams import CLOSE, Stream, TooManyStreams, get_router
    try:
        user, claims = authenticate(with_claims=True)        # token + session (`sid`) checks
    except AuthError as exc:
        metrics.connection("unauthorized")
        return error(401, str(exc))
    router = get_router()
    max_per_ip = int(current_app.config.get("sse_max_streams_per_ip") or 0) or None
    try:
        stream = router.register(Stream(user["_id"], claims.get("sid"), request.remote_addr),
                                 **({"max_per_ip": max_per_ip} if max_per_ip else {}))
    except TooManyStreams:
        metrics.connection("rejected")
        return error(429, "Too many open connections.", code="RATE_LIMITED")
    last_id = request.headers.get("Last-Event-ID") or request.args.get("last_event_id")
    metrics.connection("opened", resumed=bool(last_id))
    expires_at = float(claims["exp"])
    heartbeat = float(current_app.config.get("sse_heartbeat_seconds") or HEARTBEAT_SECONDS)
    db = get_db()

    def generate():
        newest_sent = last_id or ""
        reason = "client_gone"          # unless the loop ends for a known reason
        try:
            if last_id:
                replay = list(db[repository.COLLECTION].find({"user_id": user["_id"], "_id": {"$gt": last_id}})
                              .sort("_id", 1).limit(REPLAY_LIMIT))
                for doc in replay:
                    metrics.sent("notification.created")
                    yield frame("notification.created", public(doc), doc["_id"])
                    newest_sent = doc["_id"]
            else:
                metrics.sent("unread.count")
                yield frame("unread.count", {"unread": repository.unread_count(db, user["_id"])})
            while True:
                remaining = expires_at - time.time()
                if remaining <= 0:
                    reason = "reauth"
                    metrics.sent("session.reauth")
                    yield frame("session.reauth", {})
                    return
                try:
                    message = stream.queue.get(timeout=min(heartbeat, remaining))
                except queue.Empty:
                    yield ": keep-alive\n\n"
                    continue
                if message is CLOSE:
                    reason = stream.close_reason or "shutdown"
                    if stream.close_reason == "replaced":   # tell the client why, so it doesn't reconnect at once
                        yield frame("stream.closed", {"reason": "replaced"})
                    return
                event_id = message.get("id")
                if event_id and event_id <= newest_sent:      # already replayed
                    continue
                metrics.sent(message["event"], message.get("published_at"))   # as the frame goes to the server
                yield frame(message["event"], message.get("data") or {}, event_id)
                if event_id:
                    newest_sent = event_id
        finally:
            metrics.closed(reason)
            router.unregister(stream)

    return Response(stream_with_context(generate()), mimetype="text/event-stream", headers=HEADERS)
