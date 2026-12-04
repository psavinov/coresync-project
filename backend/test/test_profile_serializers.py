"""One serializer per audience (I-05.02): exact key sets and `show` visibility."""
import datetime as dt

from db.model.profile import Profile
from db.serializers import admin_view, anonymous_card, contact_view, self_view

SIGNALS = {"intents", "languages", "streak_days", "goals_achieved", "member_since"}
ALL_GATED = {"bio", "life_stage", "country", "city_id", "age_bracket", "top_values", "focus_areas"}


def profile(**show):
    doc = Profile(_id="u1", display_name="Ada", handle="ada", bio="Building things", pronouns="she/her",
                  intents=["mentor"], life_stage="established_career", languages=["en"], country="GB",
                  city_id="2643743", avatar_key="avatars/u1.webp",
                  created_at=dt.datetime(2024, 3, 5)).model_dump(by_alias=True)
    doc["derived"].update(top_values=["health"], focus_areas=["wellbeing"], age_bracket="35-44", streak_days=4)
    doc["social"]["show"].update(show)
    doc["password"] = "hash"                     # fields the serializers don't know must never leak
    doc["shadow_ban_reason"] = "secret"
    return doc


def test_self_view_key_set(app_ctx):
    view = self_view(profile())
    assert set(view) == {"id", "display_name", "handle", "handle_changed_at", "avatar_url", "bio", "pronouns",
                         "intents", "life_stage", "languages", "country", "city_id", "focus_areas_override",
                         "created_at", "updated_at", "social", "notify", "derived"}
    assert set(view["social"]) == {"discoverable", "invites_from", "show", "consent_matching_values", "safety_tips_seen"}
    assert set(view["notify"]) == {"invites", "messages", "email_digest"}
    assert set(view["derived"]) == {"top_values", "focus_areas", "age_bracket", "streak_days", "goals_achieved"}
    assert view["avatar_url"].startswith("http") and "avatars/u1.webp" not in view["avatar_url"]   # I-05.12: no key


def test_contact_view_honours_default_visibility(app_ctx):
    view = contact_view(profile())             # defaults: city and age bracket hidden
    assert set(view) == {"id", "display_name", "handle", "avatar_url", "pronouns", "bio", "life_stage",
                         "top_values", "focus_areas"} | SIGNALS
    assert view["member_since"] == "2024-03" and view["top_values"] == ["health"]


def test_anonymous_card_never_identifies():
    everything = anonymous_card(profile(city=True, age_bracket=True), "c-1")
    assert set(everything) == {"card_id"} | SIGNALS | ALL_GATED
    nothing = anonymous_card(profile(values=False, goals_categories=False, life_stage=False, bio=False), "c-2")
    assert set(nothing) == {"card_id"} | SIGNALS
    assert "u1" not in str(everything) and "Ada" not in str(everything) and "ada" not in str(everything)


def test_admin_view_has_no_matching_signals(app_ctx):
    assert set(admin_view(profile())) == {"id", "display_name", "handle", "avatar_url", "bio", "discoverable",
                                          "consent_matching_values", "created_at", "updated_at"}


def test_unknown_fields_are_exposed_nowhere(app_ctx):
    doc = profile(city=True, age_bracket=True)
    for view in (self_view(doc), contact_view(doc), anonymous_card(doc, "c"), admin_view(doc)):
        flat = str(view)
        assert "password" not in view and "hash" not in flat and "secret" not in flat


def test_override_focus_areas_win(app_ctx):
    doc = profile()
    doc["focus_areas_override"] = ["career"]
    assert contact_view(doc)["focus_areas"] == ["career"]
