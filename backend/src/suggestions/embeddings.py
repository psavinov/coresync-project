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

I-16.12: the API encodes too, in-process, with `EMBEDDINGS_RUNTIME=onnx`: the same model exported with pooling and
normalisation to an int8 ONNX file at image build time (scripts/export_embeddings_onnx.py), run by onnxruntime and
tokenised with the model's own sentencepiece file (requirements-onnx.txt; ~2–5 ms a sentence, ~+235 MB per process
once loaded). Its vectors are within cosine
0.96 (mean 0.995) of the torch ones, so they are compared with the stored template vectors directly. `semantic()`
is the API's entry point: the process-wide embedder, or None (switched off, files missing, load failed once) so
every caller keeps its word-overlap path.
"""
import hashlib
import logging
import math
import os
import threading
from collections import OrderedDict

from util.time_util import utcnow

log = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
MODEL_FILES = ("config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
               "special_tokens_map.json", "sentencepiece.bpe.model")
MODEL_DIR = os.environ.get("EMBEDDINGS_MODEL_DIR", "/opt/models/paraphrase-multilingual-MiniLM-L12-v2")
MODEL_ID = f"{MODEL_NAME}@{MODEL_REVISION[:12]}"
ONNX_DIR = os.environ.get("EMBEDDINGS_ONNX_DIR", f"{MODEL_DIR}-onnx")
ONNX_FILE = "model.int8.onnx"
ONNX_THREADS = 2       # per process: gunicorn runs 2 workers × 4 threads; more threads did not lower p95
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


def runtime():
    """`torch` (worker, default) or `onnx` (API image, I-16.12)."""
    return "onnx" if os.environ.get("EMBEDDINGS_RUNTIME", "").strip().lower() == "onnx" else "torch"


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


class OnnxEmbedder:
    """The same vectors from the int8 ONNX export (I-16.12): onnxruntime, local files, no telemetry. Tokenised like
    the HF XLM-R tokenizer (same ids, checked on 5.5k texts): sentencepiece ids shifted by the fairseq offset, <s> …
    </s>, at most MAX_TOKENS; `tokenizers` would cost +281 MB per process for the 250k-piece vocabulary, this +61 MB."""

    BOS, PAD, EOS, UNK, OFFSET = 0, 1, 2, 3, 1
    MAX_TOKENS = 128

    def __init__(self, onnx_dir=ONNX_DIR, threads=ONNX_THREADS):
        import numpy
        import onnxruntime
        import sentencepiece
        onnxruntime.disable_telemetry_events()
        onnxruntime.set_default_logger_severity(3)
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self._np = numpy
        self.session = onnxruntime.InferenceSession(os.path.join(onnx_dir, ONNX_FILE), options,
                                                    providers=["CPUExecutionProvider"])
        self.pieces = sentencepiece.SentencePieceProcessor(model_file=os.path.join(onnx_dir, "sentencepiece.bpe.model"))

    def ids(self, text):
        body = [self.UNK if i == 0 else i + self.OFFSET for i in self.pieces.encode(text)]
        return [self.BOS, *body[:self.MAX_TOKENS - 2], self.EOS]

    def encode(self, texts, batch_size=64):
        np = self._np
        out = []
        for start in range(0, len(texts), batch_size):
            rows = [self.ids(text) for text in texts[start:start + batch_size]]
            width = max(len(r) for r in rows)
            ids = np.full((len(rows), width), self.PAD, dtype=np.int64)
            mask = np.zeros((len(rows), width), dtype=np.int64)
            for i, row in enumerate(rows):
                ids[i, :len(row)] = row
                mask[i, :len(row)] = 1
            out.extend(self.session.run(None, {"input_ids": ids, "attention_mask": mask})[0].tolist())
        return out


_embedder = None
_lock = threading.Lock()
_failed = False


def get_embedder():
    """The process-wide model for this runtime, loaded on first use (torch: ~1 s, ~500 MB; onnx: ~0.5 s, ~235 MB)."""
    global _embedder
    with _lock:
        if _embedder is None:
            _embedder = OnnxEmbedder() if runtime() == "onnx" else Embedder()
        return _embedder


def semantic():
    """The embedder for interactive paths, or None: embeddings off, or the model can't be loaded (logged once, then
    not retried in this process). Callers keep their word-overlap behaviour on None."""
    global _failed
    if not enabled() or _failed:
        return None
    try:
        return get_embedder()
    except Exception:  # noqa: BLE001 — missing files or packages: degrade, never fail the request
        _failed = True
        log.warning("embeddings unavailable (runtime %s); semantic paths use word overlap", runtime(), exc_info=True)
        return None


def reset():
    """Tests: forget the loaded embedder, a past failure and cached vectors."""
    global _embedder, _failed
    with _lock:
        _embedder, _failed = None, False
    with _cache_lock:
        _cache.clear()


TEXT_CACHE = 4096      # catalogue titles and safety prototypes are encoded once per process
_cache = OrderedDict()
_cache_lock = threading.Lock()


def encode_cached(embedder, texts):
    """`embedder.encode(texts)` through a small per-process LRU (keyed by embedder type and text)."""
    kind = type(embedder).__name__
    with _cache_lock:
        missing = [t for t in dict.fromkeys(texts) if (kind, t) not in _cache]
    fresh = dict(zip(missing, embedder.encode(missing))) if missing else {}
    with _cache_lock:
        _cache.update({(kind, t): v for t, v in fresh.items()})
        out = []
        for text in texts:
            vector = _cache.get((kind, text)) or fresh[text]
            _cache[(kind, text)] = vector
            _cache.move_to_end((kind, text))
            out.append(vector)
        while len(_cache) > TEXT_CACHE:
            _cache.popitem(last=False)
    return out


def cosine(a, b):
    """Cosine of two unit vectors."""
    return _cosine(a, b)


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
