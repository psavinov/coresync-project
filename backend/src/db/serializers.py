"""Profile projections, one per audience (I-05.02, plans/05 §5.4).

The avatar is exposed as `avatar_url`, a signed, expiring link (I-05.12, `storage/avatars.py`), never as its storage
key. Every function copies an explicit allow-list of fields, so a field added to the model or the document is exposed
nowhere until someone adds it here on purpose (and the key-set tests in test_profile_serializers.py change).

| Audience         | Who                                    | Identity | Gated by `social.show` |
|------------------|----------------------------------------|----------|------------------------|
| `self_view`      | the owner (settings)                   | all      | everything shown       |
| `contact_view`   | accepted contacts (plan 6)             | yes      | bio, life stage, city, age bracket, values, goal categories |
| `anonymous_card` | "People like you" suggestions          | no       | same flags; never name, handle, avatar, pronouns |
| `admin_view`     | moderation / support                   | yes      | no matching signals (Art. 9 data stays private) |
"""
SELF_FIELDS = ("display_name", "handle", "handle_changed_at", "bio", "pronouns", "intents",
               "life_stage", "languages", "country", "city_id", "focus_areas_override", "created_at", "updated_at")
SOCIAL_FIELDS = ("discoverable", "invites_from", "safety_tips_seen")
SHOW_DEFAULTS = {"values": True, "goals_categories": True, "life_stage": True, "city": False, "age_bracket": False,
                 "bio": True}
NOTIFY_FIELDS = ("invites", "messages", "email_digest")
DERIVED_FIELDS = ("top_values", "focus_areas", "age_bracket", "streak_days", "goals_achieved")


def _avatar(profile):
    from storage.avatars import profile_avatar_url
    return profile_avatar_url(profile)


def _show(profile):
    show = ((profile.get("social") or {}).get("show") or {})
    return {key: bool(show.get(key, default)) for key, default in SHOW_DEFAULTS.items()}


def _derived(profile):
    return profile.get("derived") or {}


def _member_since(profile):
    created = profile.get("created_at")
    return created.strftime("%Y-%m") if hasattr(created, "strftime") else None


def _focus_areas(profile):
    return list(profile.get("focus_areas_override") or _derived(profile).get("focus_areas") or [])


def _shared_signals(profile):
    """Matching signals for contacts and anonymous cards, each behind its visibility flag."""
    show, derived = _show(profile), _derived(profile)
    out = {
        "intents": list(profile.get("intents") or []),
        "languages": list(profile.get("languages") or []),
        "streak_days": derived.get("streak_days", 0),
        "goals_achieved": derived.get("goals_achieved", 0),
        "member_since": _member_since(profile),
    }
    if show["bio"]:
        out["bio"] = profile.get("bio")
    if show["life_stage"]:
        out["life_stage"] = profile.get("life_stage")
    if show["city"]:
        out["country"], out["city_id"] = profile.get("country"), profile.get("city_id")
    if show["age_bracket"]:
        out["age_bracket"] = derived.get("age_bracket")
    if show["values"]:
        out["top_values"] = list(derived.get("top_values") or [])
    if show["goals_categories"]:
        out["focus_areas"] = _focus_areas(profile)
    return out


def self_view(profile):
    social = profile.get("social") or {}
    consent = social.get("consent_matching_values") or {}
    notify = profile.get("notify") or {}
    out = {"id": profile["_id"], **{key: profile.get(key) for key in SELF_FIELDS}, "avatar_url": _avatar(profile)}
    out["social"] = {**{key: social.get(key) for key in SOCIAL_FIELDS}, "show": _show(profile),
                     "consent_matching_values": {key: consent.get(key) for key in ("granted", "at", "version")}}
    out["notify"] = {key: notify.get(key) for key in NOTIFY_FIELDS}
    out["derived"] = {key: _derived(profile).get(key) for key in DERIVED_FIELDS}
    return out


def contact_view(profile):
    return {"id": profile["_id"], "display_name": profile.get("display_name"), "handle": profile.get("handle"),
            "avatar_url": _avatar(profile), "pronouns": profile.get("pronouns"), **_shared_signals(profile)}


def anonymous_card(profile, card_id, city_counts=None):
    """`card_id` is an opaque, per-viewer reference (plan 6); the user id is never on a card.
    With `city_counts` ({city_id: discoverable people}, I-06.07) a city shared by too few people becomes the
    country only; without it the city follows the `show.city` flag alone."""
    card = {"card_id": card_id, **_shared_signals(profile)}
    if city_counts is not None and "country" in card:
        from social.aliases import card_location
        card.update(card_location(profile, city_counts))
    return card


def admin_view(profile):
    social = profile.get("social") or {}
    return {"id": profile["_id"], "display_name": profile.get("display_name"), "handle": profile.get("handle"),
            "avatar_url": _avatar(profile), "bio": profile.get("bio"),
            "discoverable": bool(social.get("discoverable")),
            "consent_matching_values": bool((social.get("consent_matching_values") or {}).get("granted")),
            "created_at": profile.get("created_at"), "updated_at": profile.get("updated_at")}
