"""Cached reads of the suggestion templates (I-03.06, plans/03 §3.5).

The catalogue changes only through the importer, so reads are cached in-process and keyed by a cheap
"catalogue version" (template count + newest `updated_at`): any import or admin edit changes the version and the
next request reloads. Only active templates are served.
"""
import hashlib
import threading

from suggestions.models import LANGUAGES

_lock = threading.Lock()
_cache = {}          # (database, collection) -> (version, [docs])
DEFAULT_LANG = "en"


def catalogue_version(db, collection="value_templates"):
    newest = db[collection].find_one({}, {"updated_at": 1}, sort=[("updated_at", -1)])
    stamp = newest.get("updated_at").isoformat() if newest and newest.get("updated_at") else "-"
    return f"{db[collection].count_documents({})}:{stamp}"


def active_templates(db, collection="value_templates"):
    version = catalogue_version(db, collection)
    with _lock:
        cached = _cache.get((id(db), collection))
        if cached and cached[0] == version:
            return version, cached[1]
    # Template vectors (I-03.18) are for the worker only: keep them out of the API's cache.
    docs = list(db[collection].find({"active": True}, {"embedding": 0}).sort("_id", 1))
    with _lock:
        _cache[(id(db), collection)] = (version, docs)
    return version, docs


def clear_cache():
    with _lock:
        _cache.clear()


def resolve_lang(lang):
    lang = str(lang or "").lower().split("-")[0]
    return lang if lang in LANGUAGES else DEFAULT_LANG


def localize_value(doc, lang):
    """Template → API shape in `lang`; each missing text falls back to English (`lang` says what was used)."""
    i18n = doc.get("i18n") or {}
    own, en = i18n.get(lang) or {}, i18n.get(DEFAULT_LANG) or {}
    texts = {field: own.get(field) or en.get(field) for field in ("title", "description")}
    return {
        "key": doc["_id"],
        "category": doc.get("category"),
        "title": texts["title"],
        "description": texts["description"],
        "keywords": own.get("keywords") or en.get("keywords") or [],
        "suggested_color": doc.get("suggested_color"),
        "lang": lang if own.get("title") else DEFAULT_LANG,
        "popularity": doc.get("popularity", 0),
    }


def _fold(text):
    return " ".join(str(text or "").split()).casefold()


def search_score(doc, query, lang):
    """0 = no match; higher = better. Title prefix > title > keyword > description, in `lang` or English."""
    if not query:
        return 1
    best = 0
    for code in dict.fromkeys((lang, DEFAULT_LANG)):
        texts = (doc.get("i18n") or {}).get(code) or {}
        title = _fold(texts.get("title"))
        if title.startswith(query):
            best = max(best, 4)
        elif query in title:
            best = max(best, 3)
        if any(_fold(k).startswith(query) for k in texts.get("keywords") or []):
            best = max(best, 2)
        if query in _fold(texts.get("description")):
            best = max(best, 1)
    return best


def search_values(db, lang="en", query="", category=None):
    """(catalogue version, [localized templates]) filtered and ordered for the catalogue screen."""
    lang = resolve_lang(lang)
    version, docs = active_templates(db)
    query = _fold(query)
    hits = []
    for doc in docs:
        if category and doc.get("category") != category:
            continue
        score = search_score(doc, query, lang)
        if score:
            hits.append((score, doc))
    hits.sort(key=lambda h: (-h[0], -h[1].get("popularity", 0), _fold(localize_value(h[1], lang)["title"])))
    return version, [localize_value(doc, lang) for _, doc in hits]


def etag(*parts):
    return '"' + hashlib.sha1("|".join(str(p) for p in parts).encode(), usedforsecurity=False).hexdigest()[:20] + '"'
