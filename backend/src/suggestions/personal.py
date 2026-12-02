"""Goal and action suggestions for a user's own items (I-03.08, I-03.09, plans/03 §3.5).

* Goals for a value: the value's `template_key`, or, for a custom value, the value templates whose words overlap
  the value's title in any language (titles, keywords, descriptions and their goal titles; a light stemmer
  folds "running" onto "run"). With embeddings on (I-03.18) the worker stores the nearest templates by meaning
  on the value (`embedding_map`); a fresh map is used first and keywords stay the fallback.
* Goals the user already has are left out: same `template_id`, or a title that is nearly the same.
* Actions for a goal: the goal's `template_id`, else the goal templates of the goal's value; the requested
  target level first. Actions the user already has under that goal are left out the same way.
"""
import difflib
import re

from suggestions import embeddings, repository
from suggestions.events import dismissed_by
from suggestions.ranking import rank
from util.archive import ACTIVE

DEFAULT_LANG = repository.DEFAULT_LANG
MAX_MAPPED_VALUES = 3
FUZZY_TITLE_RATIO = 0.85
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_STOP = {
    "the", "and", "for", "with", "your", "you", "my", "our", "more", "less", "being", "life", "from", "into",
    "что", "как", "для", "мой", "моя", "мои", "это", "или", "при", "над", "под", "без",
    "los", "las", "del", "con", "por", "para", "una", "uno", "mis", "más", "que",
}
_SUFFIXES = ("ing", "ers", "er", "ed", "es", "s")


def _stem(word):
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            if len(word) >= 4 and word[-1] == word[-2]:   # running → runn → run
                word = word[:-1]
            break
    return word


def words(text):
    """Folded, stemmed content words of `text` (any language)."""
    return {_stem(w) for w in _WORD.findall(str(text or "").casefold()) if len(w) >= 3 and w not in _STOP}


def _overlap(a, b):
    """How many words of `a` match a word of `b` (equal, or a prefix of at least 4 letters)."""
    return sum(1 for x in a if any(x == y or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x)))
                                   for y in b))


def _texts(doc, *fields):
    """Every language's text for `fields`, as one list of strings."""
    out = []
    for texts in (doc.get("i18n") or {}).values():
        for field in fields:
            value = texts.get(field)
            out.extend(value if isinstance(value, list) else [value] if value else [])
    return out


def map_custom_value(title, value_templates, goal_templates):
    """[value template keys] best matching a custom value title, best first (at most MAX_MAPPED_VALUES)."""
    query = words(title)
    if not query:
        return []
    goals_by_value = {}
    for goal in goal_templates:
        for key in goal.get("value_keys") or []:
            goals_by_value.setdefault(key, []).extend(_texts(goal, "title"))
    scored = []
    for doc in value_templates:
        score = (4 * _overlap(query, set().union(*map(words, _texts(doc, "title"))))
                 + 3 * _overlap(query, set().union(*map(words, _texts(doc, "keywords"))))
                 + 1 * _overlap(query, set().union(*map(words, _texts(doc, "description"))))
                 + 2 * min(_overlap(query, set().union(*map(words, goals_by_value.get(doc["_id"], [])))), 1))
        if score:
            scored.append((-score, doc["_id"]))
    return [key for _, key in sorted(scored)[:MAX_MAPPED_VALUES]]


def _fold(text):
    return " ".join(_WORD.findall(str(text or "").casefold()))


def _similar(title, others):
    title = _fold(title)
    return bool(title) and any(difflib.SequenceMatcher(None, title, o).ratio() >= FUZZY_TITLE_RATIO for o in others)


def _already_have(template, field, used_ids, own_titles):
    """True when the user has an item from this template, or one whose wording is nearly the same."""
    if template["_id"] in used_ids:
        return True
    return any(_similar(t, own_titles) for t in _texts(template, field))


def localize_goal(doc, lang):
    i18n = doc.get("i18n") or {}
    own, en = i18n.get(lang) or {}, i18n.get(DEFAULT_LANG) or {}
    return {
        "id": doc["_id"],
        "value_keys": doc.get("value_keys") or [],
        "title": own.get("title") or en.get("title"),
        **{level: own.get(level) or en.get(level) for level in ("min", "mid", "max")},
        "horizon": doc.get("horizon", "ongoing"),
        "default_weight": doc.get("default_weight", 3),
        "tags": doc.get("tags") or [],
        "lang": lang if own.get("title") else DEFAULT_LANG,
    }


def localize_action(doc, lang):
    i18n = doc.get("i18n") or {}
    own, en = i18n.get(lang) or {}, i18n.get(DEFAULT_LANG) or {}
    return {
        "id": doc["_id"],
        "goal_template_ids": doc.get("goal_template_ids") or [],
        "summary": own.get("summary") or en.get("summary"),
        "target_level": doc.get("target_level"),
        "repeat_rule": doc.get("repeat_rule"),
        "duration_minutes": doc.get("duration_minutes"),
        "lang": lang if own.get("summary") else DEFAULT_LANG,
    }


def value_keys_for(db, value):
    """(keys, how): the template keys a user value stands for and whether they were linked or mapped."""
    if value.get("template_key"):
        return [value["template_key"]], "template"
    mapped = embeddings.mapped_keys(value)
    if mapped:
        return mapped, "embeddings"
    _, value_templates = repository.active_templates(db, "value_templates")
    _, goal_templates = repository.active_templates(db, "goal_templates")
    return map_custom_value(value.get("title"), value_templates, goal_templates), "keywords"


def goal_suggestions(db, user_id, value, lang, limit, horizon=None):
    keys, how = value_keys_for(db, value)
    _, goal_templates = repository.active_templates(db, "goal_templates")
    priority = {key: i for i, key in enumerate(keys)}
    own = list(db.goals.find({"user_id": user_id, **ACTIVE}, {"template_id": 1, "title": 1}))
    used = {g.get("template_id") for g in own if g.get("template_id")}
    titles = [_fold(g.get("title")) for g in own]
    candidates = []
    for doc in goal_templates:
        matched = [priority[k] for k in doc.get("value_keys") or [] if k in priority]
        if matched and not _already_have(doc, "title", used, titles):
            horizon_rank = 0 if not horizon or doc.get("horizon", "ongoing") == horizon else 1
            candidates.append(((horizon_rank, min(matched)), doc))
    ranked = rank(candidates, dismissed_by(db, user_id, "goal"))
    return {"value_id": value["_id"], "value_keys": keys, "matched_by": how,
            "items": [localize_goal(doc, lang) for doc in ranked[:limit]]}


def action_suggestions(db, user_id, goal, level, lang, limit):
    _, goal_templates = repository.active_templates(db, "goal_templates")
    if goal.get("template_id"):
        source_goals, how = [goal["template_id"]], "template"
    else:
        value = db.values.find_one({"_id": goal["value_id"], "user_id": user_id}) or {"_id": goal["value_id"]}
        keys, _ = value_keys_for(db, value)
        source_goals = [g["_id"] for g in goal_templates if set(g.get("value_keys") or []) & set(keys)]
        how = "value"
    priority = {gid: i for i, gid in enumerate(source_goals)}
    _, action_templates = repository.active_templates(db, "action_templates")
    own = list(db.actions.find({"user_id": user_id, "goal_id": goal["_id"], **ACTIVE},
                               {"template_id": 1, "summary": 1}))
    used = {a.get("template_id") for a in own if a.get("template_id")}
    summaries = [_fold(a.get("summary")) for a in own]
    candidates = []
    for doc in action_templates:
        matched = [priority[g] for g in doc.get("goal_template_ids") or [] if g in priority]
        if matched and not _already_have(doc, "summary", used, summaries):
            # The requested level outranks which source goal it came from (I-03.09: level-matching first).
            level_rank = 0 if not level or doc.get("target_level") == level else 1
            candidates.append(((level_rank, min(matched)), doc))
    ranked = rank(candidates, dismissed_by(db, user_id, "action"))
    return {"goal_id": goal["_id"], "level": level, "matched_by": how,
            "items": [localize_action(doc, lang) for doc in ranked[:limit]]}
