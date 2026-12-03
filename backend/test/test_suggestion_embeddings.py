"""Local embeddings for custom-value mapping (I-03.18). A fake embedder stands in for the model: the test venv has
no torch, and the real model is checked by backend/scripts/eval_custom_value_mapping.py."""
import copy
import math
import sys
import types

import pytest

from conftest import auth
from jobs import suggestions as suggestion_jobs
from suggestions import embeddings, repository
from suggestions.importer import plan_changes, run_import, summary
from suggestions.models import validate_catalogue
from suggestions.personal import value_keys_for
from test_suggestions_personal import RAW, add_value, suggest

# Words that mean the same thing share a dimension, so "Staying in shape" lands near Health without sharing a word.
CONCEPTS = {
    "health": ("health", "fitness", "shape", "fit", "wellness", "здоровье", "спорт", "run", "sleep"),
    "energy": ("energy", "vitality", "stamina", "stretch", "strength"),
    "family": ("family", "kids", "parents", "familia", "home", "dinner", "hogar", "kinship"),
}


class FakeEmbedder:
    def __init__(self):
        self.calls = 0

    def encode(self, texts):
        self.calls += 1
        out = []
        for text in texts:
            folded = text.casefold()
            vec = [float(sum(word in folded for word in words)) for words in CONCEPTS.values()]
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0   # no known word: the zero vector matches nothing
            out.append([x / norm for x in vec])
        return out


@pytest.fixture
def catalogue(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    return db


@pytest.fixture
def embedder(catalogue):
    fake = FakeEmbedder()
    assert embeddings.refresh_template_vectors(catalogue, fake) == 3
    return fake


def test_template_texts_cover_every_language_and_keywords_and_goal_titles_are_kept_apart(catalogue):
    doc = catalogue.value_templates.find_one({"_id": "health"})
    goals = embeddings.goal_titles_by_value(catalogue.goal_templates.find())
    texts = embeddings.template_texts(doc)
    assert texts[:3] == ["Health", "Health: Physical and mental well-being.", "wellness"]
    assert "Здоровье" in texts and "спорт" in texts and "Run a 10 km race" not in texts
    assert len(texts) == len(set(texts))
    assert "Run a 10 km race" in goals["health"]
    assert goals["energy"] == ["Walk 8,000 steps a day", "Stretch for 10 minutes every morning"]


def test_vectors_are_stored_once_and_redone_only_when_text_changes(catalogue, embedder):
    doc = catalogue.value_templates.find_one({"_id": "family"})
    assert doc["embedding"]["model"] == embeddings.MODEL_ID and len(doc["embedding"]["vectors"]) >= 3
    health = catalogue.value_templates.find_one({"_id": "health"})["embedding"]
    assert health["goal_vectors"] and "goal_vectors" in doc["embedding"]
    assert embeddings.refresh_template_vectors(catalogue, embedder) == 0
    catalogue.value_templates.update_one({"_id": "family"}, {"$set": {"i18n.en.title": "Family life"}})
    assert embeddings.refresh_template_vectors(catalogue, embedder) == 1
    goal = catalogue.goal_templates.find_one({"value_keys": "health"})
    catalogue.goal_templates.update_one({"_id": goal["_id"]}, {"$set": {"i18n.en.title": "A new goal title"}})
    # A goal title change re-encodes exactly the values that goal belongs to.
    assert embeddings.refresh_template_vectors(catalogue, embedder) == len(goal["value_keys"])


def test_a_reimport_does_not_count_vectors_as_a_content_change(catalogue, embedder):
    catalogue_model, errors = validate_catalogue(copy.deepcopy(RAW), required_languages=("en",))
    assert not errors
    assert summary(plan_changes(catalogue, catalogue_model))["values"]["updated"] == 0


def test_the_api_template_cache_leaves_the_vectors_out(catalogue, embedder):
    repository.clear_cache()
    _, docs = repository.active_templates(catalogue, "value_templates")
    assert docs and all("embedding" not in d for d in docs)


def test_nearest_needs_a_minimum_score_and_drops_far_runners_up():
    templates = [{"_id": "a", "embedding": {"vectors": [[1.0, 0.0]]}},
                 {"_id": "b", "embedding": {"vectors": [[0.0, 1.0], [0.9, 0.4359]]}},
                 {"_id": "c", "embedding": {"vectors": [[0.6, 0.8]]}}]
    assert embeddings.nearest([1.0, 0.0], templates) == [("a", 1.0), ("b", 0.9)]   # c (0.6) is below 85 % of best
    assert embeddings.nearest([1.0, 0.0], templates, relative=0) == [("a", 1.0), ("b", 0.9), ("c", 0.6)]
    assert embeddings.nearest([0.0, -1.0], templates) == []


def test_goal_titles_support_a_match_but_one_goal_title_cannot_outrank_the_value():
    # "b" has one goal title identical to the query; "a" is close on its own text and on several goals.
    templates = [{"_id": "a", "embedding": {"vectors": [[0.9, 0.4359]], "goal_vectors": [[0.8, 0.6]] * 3}},
                 {"_id": "b", "embedding": {"vectors": [[0.0, 1.0]], "goal_vectors": [[1.0, 0.0], [0.0, 1.0], [0.0, 1.0]]}}]
    ranked = embeddings.nearest([1.0, 0.0], templates, min_score=0, relative=0)
    assert [key for key, _ in ranked] == ["a", "b"]
    assert ranked[0][1] == round(0.75 * 0.9 + 0.25 * 0.8, 4)
    assert embeddings.template_score([1.0, 0.0], {"vectors": [[1.0, 0.0]]}) == 1.0   # no goals: own score only


def test_a_custom_value_maps_by_meaning_and_suggestions_use_it(client, catalogue, embedder, user):
    add_value(catalogue, "v1", "Staying in shape")
    assert suggest(client, "v1").get_json()["matched_by"] == "keywords"   # no map yet
    assert embeddings.map_user_value(catalogue, "u1", "v1", embedder) == ["health"]
    body = suggest(client, "v1").get_json()
    assert body["matched_by"] == "embeddings" and body["value_keys"] == ["health"]
    assert body["items"] and all("health" in i["value_keys"] for i in body["items"])


def test_a_renamed_value_falls_back_to_keywords_until_remapped(catalogue, embedder):
    add_value(catalogue, "v1", "Staying in shape")
    embeddings.map_user_value(catalogue, "u1", "v1", embedder)
    catalogue.values.update_one({"_id": "v1"}, {"$set": {"title": "Family time"}})
    value = catalogue.values.find_one({"_id": "v1"})
    assert embeddings.mapped_keys(value) is None
    assert value_keys_for(catalogue, value) == (["family"], "keywords")


def test_linked_values_and_values_without_a_match_are_left_alone(catalogue, embedder):
    add_value(catalogue, "v1", "Familia", template_key="family")
    assert embeddings.map_user_value(catalogue, "u1", "v1", embedder) is None
    assert "embedding_map" not in catalogue.values.find_one({"_id": "v1"})
    add_value(catalogue, "v2", "Origami")
    assert embeddings.map_user_value(catalogue, "u1", "v2", embedder) == []
    value = catalogue.values.find_one({"_id": "v2"})
    assert embeddings.mapped_keys(value) is None and value_keys_for(catalogue, value)[1] == "keywords"
    assert embeddings.map_user_value(catalogue, "u2", "v2", embedder) is None   # another user's value


def test_the_model_loads_from_local_files_only(monkeypatch, tmp_path):
    seen = []

    class Loader:
        @staticmethod
        def from_pretrained(path, **kwargs):
            seen.append((path, kwargs))
            return types.SimpleNamespace(eval=lambda: "model")

    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(set_num_threads=lambda n: None))
    monkeypatch.setitem(sys.modules, "transformers", types.SimpleNamespace(AutoModel=Loader, AutoTokenizer=Loader))
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    embeddings.Embedder(str(tmp_path))
    import os
    assert os.environ["HF_HUB_OFFLINE"] == "1" and os.environ["TRANSFORMERS_OFFLINE"] == "1"
    assert seen == [(str(tmp_path), {"local_files_only": True})] * 2


def test_jobs_are_a_noop_when_embeddings_are_off(catalogue, monkeypatch):
    monkeypatch.setattr(suggestion_jobs, "_db", lambda: catalogue)
    monkeypatch.delenv("SUGGESTIONS_EMBEDDINGS", raising=False)
    assert suggestion_jobs.refresh_suggestion_embeddings.fn() == {"status": "disabled"}
    assert suggestion_jobs.request_value_mapping("u1", "v1") is False


def test_jobs_without_the_packages_report_disabled(catalogue, monkeypatch):
    monkeypatch.setenv("SUGGESTIONS_EMBEDDINGS", "on")

    def missing():
        raise ImportError("No module named 'torch'")
    monkeypatch.setattr(embeddings, "get_embedder", missing)
    assert suggestion_jobs.refresh_suggestion_embeddings.fn() == {"status": "disabled"}


def test_refresh_job_encodes_templates_and_maps_stale_values(catalogue, monkeypatch):
    fake = FakeEmbedder()
    monkeypatch.setenv("SUGGESTIONS_EMBEDDINGS", "on")
    monkeypatch.setattr(embeddings, "get_embedder", lambda: fake)
    monkeypatch.setattr(suggestion_jobs, "_db", lambda: catalogue)
    add_value(catalogue, "v1", "Staying in shape")
    add_value(catalogue, "v2", "Familia", template_key="family")
    assert suggestion_jobs.refresh_suggestion_embeddings.fn() == {"status": "ok", "templates": 3, "values": 1}
    assert catalogue.values.find_one({"_id": "v1"})["embedding_map"]["keys"] == ["health"]
    assert suggestion_jobs.refresh_suggestion_embeddings.fn() == {"status": "ok", "templates": 0, "values": 0}
    catalogue.values.update_one({"_id": "v1"}, {"$set": {"title": "Time with my kids"}})
    assert suggestion_jobs.refresh_suggestion_embeddings.fn()["values"] == 1
    assert catalogue.values.find_one({"_id": "v1"})["embedding_map"]["keys"] == ["family"]


def test_creating_or_renaming_a_custom_value_requests_a_mapping(client, catalogue, user, monkeypatch):
    calls = []
    monkeypatch.setattr("controller.value_controller.request_value_mapping", lambda u, v: calls.append((u, v)))
    body = {"title": "Staying in shape", "weight": 3, "color": "#123456", "custom": True}
    created = client.post("/users/u1/values", json=body, headers=auth("u1")).get_json()
    linked = client.post("/users/u1/values", json={**body, "title": "Health", "custom": False,
                                                    "template_key": "health"}, headers=auth("u1")).get_json()
    client.patch(f"/users/u1/values/{created['_id']}", json={"weight": 4}, headers=auth("u1"))
    client.patch(f"/users/u1/values/{created['_id']}", json={"title": "Keeping fit"}, headers=auth("u1"))
    assert calls == [("u1", created["_id"]), ("u1", created["_id"])]
    assert linked["template_key"] == "health"
