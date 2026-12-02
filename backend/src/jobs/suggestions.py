"""Suggestion jobs: nightly popularity (I-03.10) and local embeddings for custom values (I-03.18)."""
import logging

from jobs import _db, enqueue, job

log = logging.getLogger(__name__)


@job(queue="default", max_retries=1, time_limit_seconds=600)
def update_suggestion_popularity():
    from suggestions.events import update_popularity
    return update_popularity(_db())


def _embedder():
    """The local model, or None when embeddings are off or the packages/model aren't in this image."""
    from suggestions import embeddings
    if not embeddings.enabled():
        return None
    try:
        return embeddings.get_embedder()
    except (ImportError, OSError) as exc:   # API image (no torch) or model files missing
        log.warning("embeddings unavailable: %s", exc)
        return None


@job(queue="default", max_retries=2, time_limit_seconds=1800)
def refresh_suggestion_embeddings():
    """Encode changed value templates, then (re)map custom values whose map is missing or stale."""
    from suggestions import embeddings
    embedder = _embedder()
    if embedder is None:
        return {"status": "disabled"}
    db = _db()
    templates_updated = embeddings.refresh_template_vectors(db, embedder)
    templates = embeddings.active_template_vectors(db)
    remapped = 0
    # Values without a template link. After a template change every map is redone; otherwise only missing or
    # stale ones (renamed value, other model).
    for value in db.values.find({"template_key": {"$in": [None, ""]}}, {"user_id": 1, "title": 1, "embedding_map": 1}):
        mapping = value.get("embedding_map") or {}
        stale = mapping.get("title") != value.get("title") or mapping.get("model") != embeddings.MODEL_ID
        if templates_updated or stale:
            embeddings.map_user_value(db, value["user_id"], value["_id"], embedder, templates)
            remapped += 1
    return {"status": "ok", "templates": templates_updated, "values": remapped}


@job(queue="default", max_retries=3, time_limit_seconds=120)
def map_custom_value_embedding(user_id, value_id):
    from suggestions import embeddings
    embedder = _embedder()
    if embedder is None:
        return None
    embeddings.map_user_value(_db(), user_id, value_id, embedder)


def request_value_mapping(user_id, value_id):
    """Called by the API after a custom value is created or renamed; a no-op unless embeddings are on and a
    real broker is configured."""
    from dramatiq.brokers.stub import StubBroker

    from jobs import runtime
    from suggestions import embeddings
    if not embeddings.enabled() or isinstance(runtime.broker, StubBroker):
        return False
    enqueue(map_custom_value_embedding, user_id, value_id)
    return True
