"""Local sentence embeddings for custom-value mapping (I-03.18, plans/03 §3.5).

A custom value ("Staying in shape", "Душевное спокойствие") is mapped to the nearest value templates by meaning,
not only by shared words. The model is `paraphrase-multilingual-MiniLM-L12-v2` (Apache-2.0, 50+ languages,
384-dim vectors), run on CPU in the **worker** only:

* the worker image bakes the model files in at build time and runs with `HF_HUB_OFFLINE=1`; loading uses
  `local_files_only=True`, so nothing is fetched at runtime;
* `refresh_template_vectors` stores a few vectors per value template on the template as `embedding`: `vectors`
  for its own text (title, title + description, keywords, in every language) and `goal_vectors` for the titles of
  its goal templates; it re-encodes only templates whose text changed;
* a template scores its best cosine over `vectors`, blended (GOAL_WEIGHT) with the mean of its GOAL_TOP best
  goal-title cosines. A plain max over goal titles too let one specific goal title outrank the value itself once
  every value had 10 goals (I-03.17: top-1 70 → 60 %); the blend gives 73 % / 84 % (scripts/eval_…);
* `map_user_value` encodes the user's value title and stores the best template keys on the value as
  `embedding_map` (with the title it was computed for, so a rename falls back to keywords until the job reruns);
* the API never loads the model: `personal.value_keys_for` reads `embedding_map` and falls back to the keyword
  mapping when it is missing, stale or empty.

Switched on with `SUGGESTIONS_EMBEDDINGS=on` (compose sets it for api and worker). torch and transformers live in
`requirements-embeddings.txt`, installed into the worker image only.
"""
import hashlib
import logging
import math
import os

from util.time_util import utcnow

log = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
MODEL_FILES = ("config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
               "special_tokens_map.json")
MODEL_DIR = os.environ.get("EMBEDDINGS_MODEL_DIR", "/opt/models/paraphrase-multilingual-MiniLM-L12-v2")
MODEL_ID = f"{MODEL_NAME}@{MODEL_REVISION[:12]}"
TOP_K = 3
# Below this cosine the nearest template is not a meaningful match; the keyword mapping is used instead.
MIN_SCORE = 0.45
# A further key is kept only when it is close to the best one (avoids padding with unrelated values).
RELATIVE_SCORE = 0.85
# Goal titles support a match but do not decide it: score = (1 - w) * best own cosine + w * mean of top goal cosines.
GOAL_WEIGHT = 0.25
GOAL_TOP = 3


def enabled():
    return os.environ.get("SUGGESTIONS_EMBEDDINGS", "").strip().lower() in ("1", "on", "true", "yes")


class Embedder:
    """Mean-pooled, L2-normalised sentence vectors from the local model files (no network)."""

    def __init__(self, model_dir=MODEL_DIR):
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        import torch
        from transformers import AutoModel, AutoTokenizer
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
        self._torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
        self.model = AutoModel.from_pretrained(model_dir, local_files_only=True).eval()

    def encode(self, texts, batch_size=64):
        torch = self._torch
        out = []
        for start in range(0, len(texts), batch_size):
            batch = self.tokenizer(list(texts[start:start + batch_size]), padding=True, truncation=True,
                                   max_length=128, return_tensors="pt")
            with torch.no_grad():
                tokens = self.model(**batch).last_hidden_state
            mask = batch["attention_mask"].unsqueeze(-1).float()
            pooled = (tokens * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
            out.extend(torch.nn.functional.normalize(pooled, p=2, dim=1).tolist())
        return out


_embedder = None


def get_embedder():
    """The process-wide model (loaded on first use: ~1 s and ~500 MB RAM)."""
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder


def template_texts(doc):
    """The strings a value template is known by: per language its title, title + description and keywords."""
    texts = []
    for lang in sorted((doc.get("i18n") or {})):
        t = doc["i18n"][lang] or {}
        title = (t.get("title") or "").strip()
        if title:
            texts.append(title)
            if t.get("description"):
                texts.append(f"{title}: {t['description'].strip()}")
        texts.extend(k.strip() for k in t.get("keywords") or [] if k and k.strip())
    return list(dict.fromkeys(texts))


def goal_titles_by_value(goal_docs):
    """{value key: [goal titles in every language]} from goal templates."""
    out = {}
    for goal in goal_docs:
        titles = [(t or {}).get("title") for _, t in sorted((goal.get("i18n") or {}).items())]
        for key in goal.get("value_keys") or []:
            out.setdefault(key, []).extend(x for x in titles if x)
    return out


def _hash(texts):
    return hashlib.sha256("\n".join([MODEL_ID, *texts]).encode("utf-8")).hexdigest()[:16]


def refresh_template_vectors(db, embedder):
    """Encode active value templates whose text (or the model) changed. Returns how many were updated."""
    updated = 0
    goals = goal_titles_by_value(db.goal_templates.find({"active": {"$ne": False}}, {"i18n": 1, "value_keys": 1}))
    for doc in db.value_templates.find({"active": {"$ne": False}}, {"i18n": 1, "embedding.hash": 1}):
        texts = template_texts(doc)
        goal_texts = list(dict.fromkeys(g.strip() for g in goals.get(doc["_id"], ()) if g and g.strip()))
        digest = _hash(texts + ["\x00goals"] + goal_texts)
        if not texts or (doc.get("embedding") or {}).get("hash") == digest:
            continue
        db.value_templates.update_one({"_id": doc["_id"]}, {"$set": {"embedding": {
            "model": MODEL_ID, "hash": digest, "vectors": embedder.encode(texts),
            "goal_vectors": embedder.encode(goal_texts) if goal_texts else [], "at": utcnow()}}})
        updated += 1
    return updated


def _cosine(a, b):
    # Vectors are unit length, so the dot product is the cosine.
    return math.fsum(x * y for x, y in zip(a, b))


def template_score(query_vector, embedding, goal_weight=GOAL_WEIGHT, goal_top=GOAL_TOP):
    """Best cosine over the template's own vectors, blended with the mean of its best goal-title cosines."""
    own = max(_cosine(query_vector, v) for v in embedding["vectors"])
    goals = sorted((_cosine(query_vector, v) for v in embedding.get("goal_vectors") or []), reverse=True)[:goal_top]
    return (1 - goal_weight) * own + goal_weight * (math.fsum(goals) / len(goals)) if goals else own


def nearest(query_vector, templates, k=TOP_K, min_score=MIN_SCORE, relative=RELATIVE_SCORE):
    """[(key, score)] best first, scored by `template_score`."""
    scored = []
    for doc in templates:
        embedding = doc.get("embedding") or {}
        if embedding.get("vectors"):
            scored.append((template_score(query_vector, embedding), doc["_id"]))
    scored.sort(key=lambda s: (-s[0], s[1]))
    if not scored or scored[0][0] < min_score:
        return []
    best = scored[0][0]
    return [(key, round(score, 4)) for score, key in scored[:k] if score >= max(min_score, best * relative)]


def map_title(title, templates, embedder):
    return nearest(embedder.encode([title])[0], templates) if (title or "").strip() else []


def active_template_vectors(db):
    return list(db.value_templates.find({"active": {"$ne": False}, "embedding.model": MODEL_ID},
                                        {"embedding.vectors": 1, "embedding.goal_vectors": 1}))


def map_user_value(db, user_id, value_id, embedder, templates=None):
    """Store `embedding_map` on a custom value. Returns the keys, or None when there is nothing to map."""
    value = db.values.find_one({"_id": value_id, "user_id": user_id}, {"title": 1, "template_key": 1})
    if not value or value.get("template_key"):
        return None
    templates = active_template_vectors(db) if templates is None else templates
    if not templates:
        log.warning("embeddings: no template vectors yet; run refresh_suggestion_embeddings")
        return None
    matches = map_title(value.get("title"), templates, embedder)
    db.values.update_one({"_id": value_id, "user_id": user_id}, {"$set": {"embedding_map": {
        "title": value.get("title"), "keys": [k for k, _ in matches], "scores": [s for _, s in matches],
        "model": MODEL_ID, "at": utcnow()}}})
    return [k for k, _ in matches]


def mapped_keys(value):
    """Keys from a fresh `embedding_map`, or None (missing, computed for another title, or no match)."""
    mapping = value.get("embedding_map") or {}
    if mapping.get("model") != MODEL_ID or mapping.get("title") != value.get("title"):
        return None
    return list(mapping.get("keys") or []) or None
