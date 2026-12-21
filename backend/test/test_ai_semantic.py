"""Meaning-based matching in the API (I-16.12). A fake embedder stands in for the model (the test venv has neither
torch nor the model files); the real ONNX model is measured by `python -m ai.evals.sharpening` and
`python -m ai.evals.safety_semantic` (docs/ai/README.md, plans I-16.12)."""
import copy
import math
import os

import pytest
from ai_fixtures import seed
from test_ai_quick_add import runner  # noqa: F401 — fixture
from test_ai_reflection import _check_in, walker  # noqa: F401 — fixture
from test_suggestions_personal import RAW, add_value

from ai import catalogue, moderation, rules, semantic
from conftest import auth, default_role
from flags.rollout import ROLLOUT_FLAGS
from flags.service import bump_version
from suggestions import embeddings, repository
from suggestions.importer import run_import
from util.time_util import local_now

# Words that mean the same thing share a dimension; anything else is the zero vector (matches nothing).
CONCEPTS = {
    "sleep": ("sleep", "rest", "bed", "night", "wellness"),
    "run": ("run", "jog", "race", "10 km"),
    "walk": ("walk", "steps"),
    "family": ("family", "dinner", "parents", "kids"),
    "crisis": ("vanish", "gone for good", "no point going on", "end my life", "want to die"),
}


class FakeEmbedder:
    def __init__(self):
        self.encoded = []

    def encode(self, texts):
        self.encoded.extend(texts)
        out = []
        for text in texts:
            folded = text.casefold()
            vec = [float(sum(word in folded for word in words)) for words in CONCEPTS.values()]
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out


@pytest.fixture(autouse=True)
def fresh():
    embeddings.reset()
    moderation.prototypes.cache_clear()
    yield
    embeddings.reset()
    moderation.prototypes.cache_clear()


@pytest.fixture
def fake(monkeypatch):
    """Embeddings on, the fake as the process-wide embedder, and crisis prototypes it understands."""
    embedder = FakeEmbedder()
    monkeypatch.setenv("SUGGESTIONS_EMBEDDINGS", "on")
    monkeypatch.setattr(embeddings, "get_embedder", lambda: embedder)
    monkeypatch.setattr(moderation, "prototypes", lambda: {"self_harm": ("I want to end my life",),
                                                           "eating_disorder": (), "abuse": (), "debt_crisis": ()})
    return embedder


# --- runtime switch ------------------------------------------------------------------------------------------------

def test_runtime_switch_and_semantic_degrades_once(monkeypatch):
    monkeypatch.delenv("EMBEDDINGS_RUNTIME", raising=False)
    assert embeddings.runtime() == "torch"
    monkeypatch.setenv("EMBEDDINGS_RUNTIME", "ONNX")
    assert embeddings.runtime() == "onnx"

    monkeypatch.delenv("SUGGESTIONS_EMBEDDINGS", raising=False)
    assert embeddings.semantic() is None                                   # off: never loads
    monkeypatch.setenv("SUGGESTIONS_EMBEDDINGS", "on")
    loads = []

    class Broken:
        def __init__(self):
            loads.append(1)
            raise FileNotFoundError("model.int8.onnx")
    monkeypatch.setattr(embeddings, "OnnxEmbedder", Broken)
    assert embeddings.semantic() is None and embeddings.semantic() is None
    assert loads == [1]                                                    # failed once, not retried per request


def test_get_embedder_loads_the_runtime_once(monkeypatch):
    made = []

    class Onnx:
        def __init__(self):
            made.append("onnx")
    monkeypatch.setenv("EMBEDDINGS_RUNTIME", "onnx")
    monkeypatch.setattr(embeddings, "OnnxEmbedder", Onnx)
    first = embeddings.get_embedder()
    assert embeddings.get_embedder() is first and made == ["onnx"]


def test_encode_cached_encodes_each_text_once():
    fake = FakeEmbedder()
    a = embeddings.encode_cached(fake, ["Run a race", "Sleep well"])
    b = embeddings.encode_cached(fake, ["Sleep well", "Run a race", "Walk"])
    assert fake.encoded == ["Run a race", "Sleep well", "Walk"]
    assert a == b[1::-1] and round(embeddings.cosine(a[0], a[0]), 6) == 1.0


def test_onnx_tokenisation_matches_xlm_r_ids():
    """sentencepiece ids + 1 (fairseq offset), its unknown → <unk> 3, wrapped in <s> 0 … </s> 2, cut at 128."""
    class Pieces:
        def encode(self, text):
            return [5, 0, 7] if text == "short" else list(range(4, 304))
    model = object.__new__(embeddings.OnnxEmbedder)
    model.pieces = Pieces()
    assert model.ids("short") == [0, 6, 3, 8, 2]
    long = model.ids("long")
    assert len(long) == 128 and long[0] == 0 and long[-1] == 2 and long[1] == 5


@pytest.mark.skipif(not os.path.isfile(os.path.join(embeddings.ONNX_DIR, embeddings.ONNX_FILE)),
                    reason="the int8 ONNX model is only in the API image")
def test_real_onnx_model_gives_unit_vectors_offline():  # pragma: no cover - runs in the API image
    model = embeddings.OnnxEmbedder()
    run, jog, tax = model.encode(["I go running", "Voy a correr", "File my tax return"])
    assert abs(embeddings.cosine(run, run) - 1) < 1e-4
    assert embeddings.cosine(run, jog) > embeddings.cosine(run, tax)


def test_ai_semantic_rollout_flag(db, monkeypatch, fake):
    assert ROLLOUT_FLAGS["ai_semantic"][1] is True
    user = {"_id": "u1"}
    assert semantic.embedder_for(user, db) is fake                         # a missing flag counts as on
    db.flags.update_one({"_id": "ai_semantic"}, {"$set": {"enabled": False}}, upsert=True)
    bump_version(db)
    assert semantic.embedder_for(user, db) is None
    monkeypatch.delenv("SUGGESTIONS_EMBEDDINGS")
    assert semantic.embedder_for(user, db) is None


# --- goal sharpening ------------------------------------------------------------------------------------------------

GOALS = [{"id": "health.walk", "title": "Walk 8,000 steps a day", "min": "a", "mid": "b", "max": "c"},
         {"id": "health.sleep", "title": "Sleep 7+ hours a night", "min": "a", "mid": "b", "max": "c"},
         {"id": "health.run", "title": "Run a 10 km race", "min": "a", "mid": "b", "max": "c"}]


def test_pick_without_similarity_is_the_word_overlap_rule():
    assert rules.pick_catalogue_goal("Walk more steps", GOALS)["id"] == "health.walk"
    assert rules.pick_catalogue_goal("Get more rest", GOALS) is None


def test_pick_blends_meaning_with_words_and_keeps_a_floor():
    sim = catalogue.similarity("Get more rest", GOALS, FakeEmbedder())
    assert sim == {"health.walk": 0.0, "health.sleep": 1.0, "health.run": 0.0}
    assert rules.pick_catalogue_goal("Get more rest", GOALS, sim)["id"] == "health.sleep"       # no shared word
    assert rules.pick_catalogue_goal("Learn Python", GOALS, {g["id"]: 0.2 for g in GOALS}) is None   # nothing close
    words_win = {"health.walk": 0.4, "health.sleep": 0.45, "health.run": 0.3}       # close calls: words decide
    assert rules.pick_catalogue_goal("Walk more steps", GOALS, words_win)["id"] == "health.walk"
    assert catalogue.similarity("Get more rest", GOALS, None) == {} == catalogue.similarity(" ", GOALS, FakeEmbedder())


@pytest.fixture
def ada(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    user = seed(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    db.values.update_one({"_id": "val-health"}, {"$set": {"template_key": "health"}})
    default_role(db, "premium")
    yield user
    repository.clear_cache()


def sharpen(client, title):
    return client.post("/api/v1/users/u1/ai/goal-sharpening", headers=auth("u1"),
                       json={"title": title, "value_id": "val-health"}).get_json()


def test_goal_sharpening_finds_the_catalogue_goal_by_meaning(client, db, ada, fake):
    out = sharpen(client, "Get more rest")["output"]
    assert out["note"].endswith("Sleep 7+ hours a night") or "Sleep 7+ hours" in out["note"]
    assert [a["summary"] for a in out["actions"]] == ["Go to bed at the same time"]


def test_goal_sharpening_without_the_model_or_with_the_flag_off_uses_words(client, db, ada, fake, monkeypatch):
    db.flags.update_one({"_id": "ai_semantic"}, {"$set": {"enabled": False}}, upsert=True)
    bump_version(db)
    out = sharpen(client, "Get more rest")["output"]
    assert "Sleep" not in (out["note"] or "") and fake.encoded == []          # generic draft, nothing encoded


# --- semantic safety ------------------------------------------------------------------------------------------------

def test_semantic_pass_only_adds_crisis_flags(fake):
    assert moderation.classify(["I'd rather vanish, gone for good"], moderation.CRISIS) is None   # lists miss it
    assert moderation.classify(["I'd rather vanish, gone for good"], moderation.CRISIS, embedder=fake) == "self_harm"
    assert moderation.classify(["I want to kill myself"], moderation.CRISIS, embedder=fake) == "self_harm"
    assert moderation.classify(["Go to bed early"], embedder=fake) is None
    assert moderation.semantic_scores(["die"], fake) == {}                    # too short to mean anything alone


def test_check_input_reads_only_the_request_text_semantically(fake):
    context = {"request": {"title": "No point going on, I want to end my life", "value_id": "a" * 24},
               "goals": [{"title": "Sleep"}]}
    assert moderation.check_input(context) is None or moderation.check_input(context) == "self_harm"
    assert moderation.check_input(context, fake) == "self_harm"
    stored = {"request": {"title": "Read more"}, "goals": [{"title": "Vanish the clutter, gone for good"}]}
    assert moderation.check_input(stored, fake) is None                       # stored titles: lists only


def test_prototypes_come_from_safety_v2_in_every_language():
    protos = moderation.prototypes()
    assert set(protos) == set(moderation.CRISIS) and all(protos.values())
    assert "I want to end my life" in protos["self_harm"] and "quiero acabar con mi vida" in protos["self_harm"]
    assert any("покончить" in p for p in protos["self_harm"])


def test_quick_add_and_check_in_notes_use_the_semantic_pass(client, db, runner, fake):  # noqa: F811
    data = client.post("/api/v1/users/u1/ai/quick-add", headers=auth("u1"),
                       json={"text": "want to die, no point going on"}).get_json()
    assert data["kind"] == "resources" and data["output"]["category"] == "self_harm"


def test_check_in_note_gets_support_from_the_semantic_pass(client, db, walker, fake):  # noqa: F811
    from test_ai_reflection import MADRID
    body = _check_in(client, local_now(MADRID).date(), note="want to die, no point going on").get_json()
    assert body["support"]["category"] == "self_harm" and body["reason_inferred"] is None


# --- custom-value ideas ---------------------------------------------------------------------------------------------

@pytest.fixture
def vectors(db, fake):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    assert embeddings.refresh_template_vectors(db, fake) == 3
    yield db
    repository.clear_cache()


def test_nearby_goals_come_from_the_nearest_templates_by_meaning(vectors, fake):
    add_value(vectors, "v1", "Rest and sleep")                       # near Health (its keyword "wellness")
    value = vectors.values.find_one({"_id": "v1"})
    goals = catalogue.nearby_goals(vectors, value, "en", fake)
    assert goals[0]["id"] == "health.sleep-7-hours" and goals[0]["action"] == "Go to bed at the same time"
    assert len(goals) <= catalogue.NEARBY_GOALS
    assert catalogue.nearby_goals(vectors, value, "en", fake, skip=["health.sleep-7-hours"])[0]["id"] != \
        "health.sleep-7-hours"
    assert catalogue.nearby_goals(vectors, value, "en", None) == []
    add_value(vectors, "v2", "Origami")
    assert catalogue.nearby_goals(vectors, vectors.values.find_one({"_id": "v2"}), "en", fake) == []


def test_custom_value_ideas_put_nearby_goals_first():
    context = {"request": {"value_ref": "V1"}, "values": [{"ref": "V1", "title": "Rest"}], "goals": [],
               "catalogue": {"goals": [], "nearby": [{"id": "health.sleep", "title": "Sleep 7+ hours a night",
                                                      "min": "6 nights", "mid": "Most nights", "max": "Every night",
                                                      "action": None}]}}
    from ai import templates
    out = rules.RulesProvider._custom_value_ideas(context, templates.load("custom_value_ideas").strings("en"))
    assert out["goals"][0]["title"] == "Sleep 7+ hours a night"
    assert out["goals"][0]["levels"] == {"min": "6 nights", "mid": "Most nights", "max": "Every night"}
    assert out["goals"][0]["actions"][0]["summary"]                         # the routine starter when none is known
    assert len(out["goals"]) == rules.RulesProvider.MAX_IDEAS
