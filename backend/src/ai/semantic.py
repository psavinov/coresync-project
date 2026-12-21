"""Meaning-based matching in the API (I-16.12): which embedder a request may use.

`embedder_for(user)` is the process-wide embedder (`suggestions.embeddings.semantic()`: ONNX in the API image, torch
in the worker) unless embeddings are off or the `ai_semantic` rollout flag is off for this user. None means: keep
the word-overlap and phrase-list behaviour.
"""
from suggestions import embeddings

FLAG = "ai_semantic"


def embedder_for(user, db=None):
    if not embeddings.enabled():
        return None
    from flags.service import evaluate
    if evaluate(FLAG, user, db=db) is False:
        return None
    return embeddings.semantic()
