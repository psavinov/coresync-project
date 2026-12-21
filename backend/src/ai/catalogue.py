"""Catalogue material for the context (I-16.02): suggestion-library texts, never user data.

`for_goal_sharpening(db, user_id, value_id, lang)` → `{"goals": [{id, title, min, mid, max}],
"actions": {goal_template_id: [{summary, target_level}]}}` for the value the draft goal belongs to (the same
matching as plan 3's goal suggestions, I-03.09/I-03.10). With the API's embedder (I-16.12) the material also
carries `similarity`: {goal id: cosine of the draft title and the goal title}, which the rules blend with word overlap.
"""
from suggestions import embeddings, personal, repository
from util.archive import ACTIVE

GOALS = 10
ACTIONS_PER_GOAL = 3
# I-16.12 custom-value ideas: goals of the value's nearest templates by meaning (looser than the mapping's 0.45,
# since these are only drafts to accept or dismiss), the closest to the value's title first.
NEARBY_KEYS = 2
NEARBY_GOALS = 2
NEARBY_MIN = 0.35


def similarity(title, goals, embedder):
    """{goal id: cosine(draft title, goal title)}; {} without an embedder, a title or goals."""
    if embedder is None or not (title or "").strip() or not goals:
        return {}
    query = embedder.encode([title.strip()])[0]
    vectors = embeddings.encode_cached(embedder, [g["title"] for g in goals])
    return {g["id"]: round(embeddings.cosine(query, v), 4) for g, v in zip(goals, vectors)}


def for_goal_sharpening(db, user_id, value_id, lang, title=None, embedder=None):
    value = db.values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE}) if value_id else None
    if not value:
        return {"goals": [], "actions": {}}
    goals = personal.goal_suggestions(db, user_id, value, lang, GOALS)["items"]
    ids = {g["id"] for g in goals}
    _, action_templates = repository.active_templates(db, "action_templates")
    actions = {}
    for doc in action_templates:
        for gid in doc.get("goal_template_ids") or []:
            if gid in ids and len(actions.setdefault(gid, [])) < ACTIONS_PER_GOAL:
                item = personal.localize_action(doc, lang)
                actions[gid].append({"summary": item["summary"], "target_level": item["target_level"] or "min"})
    material = {"goals": [{k: g[k] for k in ("id", "title", "min", "mid", "max")} for g in goals],
                "actions": {gid: actions[gid] for gid in sorted(actions)}}
    sim = similarity(title, material["goals"], embedder)
    if sim:
        material["similarity"] = sim
    return material


def _first_actions(db, goal_ids, lang):
    _, action_templates = repository.active_templates(db, "action_templates")
    first = {}
    for doc in action_templates:
        for gid in doc.get("goal_template_ids") or []:
            if gid in goal_ids and gid not in first:
                first[gid] = personal.localize_action(doc, lang)["summary"]
    return first


def nearby_goals(db, value, lang, embedder, skip=()):
    """Catalogue goals for a custom value from its nearest value templates by meaning (stored template vectors):
    [{id, title, min, mid, max, action}], at most NEARBY_GOALS, none whose id or title is in `skip`."""
    title = (value.get("title") or "").strip()
    if embedder is None or not title:
        return []
    templates = embeddings.active_template_vectors(db)
    if not templates:
        return []
    query = embeddings.encode_cached(embedder, [title])[0]
    keys = {k for k, _ in embeddings.nearest(query, templates, k=NEARBY_KEYS, min_score=NEARBY_MIN)}
    if not keys:
        return []
    skip = {" ".join(str(s).casefold().split()) for s in skip}
    _, goal_templates = repository.active_templates(db, "goal_templates")
    goals = [personal.localize_goal(doc, lang) for doc in goal_templates if keys & set(doc.get("value_keys") or [])]
    goals = [g for g in goals if g["id"] not in skip and " ".join(g["title"].casefold().split()) not in skip
             and all(g.get(k) for k in ("min", "mid", "max"))]
    if not goals:
        return []
    vectors = embeddings.encode_cached(embedder, [g["title"] for g in goals])
    ranked = sorted(zip(goals, vectors), key=lambda gv: (-embeddings.cosine(query, gv[1]), gv[0]["id"]))
    picked = [g for g, _ in ranked[:NEARBY_GOALS]]
    actions = _first_actions(db, {g["id"] for g in picked}, lang)
    return [{**{k: g[k] for k in ("id", "title", "min", "mid", "max")}, "action": actions.get(g["id"])}
            for g in picked]
