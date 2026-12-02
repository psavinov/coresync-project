"""Password policy (plans/11 I-13.07)."""
import pytest

from conftest import APP
from util import passwords
from util.passwords import BREACHED, TOO_LONG, TOO_SHORT, TOO_WEAK, is_breached, password_problem


@pytest.mark.parametrize("password, problem", [
    ("short", TOO_SHORT),
    ("é" * 257, TOO_LONG),                 # B-023: 256 characters in any script
    ("password123", BREACHED),
    ("PASSWORD123", BREACHED),            # case-insensitive match
    ("qwertyuiop", BREACHED),
    ("s3cure-Pa55word", None),
    ("correct horse battery staple", None),
])
def test_password_problem(password, problem):
    assert password_problem(password) == problem


def test_weak_but_not_listed_password():
    assert not is_breached("aaaaaaaabbbb")
    assert password_problem("aaaaaaaabbbb") == TOO_WEAK


def test_user_inputs_are_penalised():
    assert password_problem("zebrastrudel", ()) is None
    assert password_problem("zebrastrudel", ("Zebra Strudel", "zebra.strudel@example.com")) == TOO_WEAK


def test_min_score_is_configurable():
    with APP.app_context():
        APP.config["password_min_score"] = 4
        try:
            assert password_problem("validPass1x") == TOO_WEAK
        finally:
            APP.config.pop("password_min_score")


def test_missing_blocklist_file_means_empty(tmp_path):
    assert passwords.load_blocklist(str(tmp_path / "nope")) == frozenset()


def test_blocklist_builder(tmp_path, monkeypatch):
    import importlib.util
    import os
    spec = importlib.util.spec_from_file_location(
        "build_blocklist", os.path.join(os.path.dirname(__file__), "..", "scripts", "build_password_blocklist.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    out = tmp_path / "out.sha1"
    extra = tmp_path / "extra.txt"
    extra.write_text("my-very-unique-leak-2026\n")
    monkeypatch.setattr(module, "OUT", str(out))
    module.main([str(extra)])
    hashes = set(out.read_text().split())
    assert passwords.sha1_hex("my-very-unique-leak-2026") in hashes
    assert len(hashes) > 30000


# ------------------------------------------------------------ context words (B-026)

@pytest.mark.parametrize("password", [
    "Coresync2026!", "coresync123", "c0reSync#99", "values+goals", "CoreSync-goals", "ЦелиЦенности2026",
    "Valores&Metas99",
])
def test_product_words_with_digits_and_symbols_are_refused(password):
    assert password_problem(password) == TOO_WEAK


@pytest.mark.parametrize("password", ["MisMetas2026!", "core values guide my week", "correct horse battery staple"])
def test_product_words_inside_a_real_phrase_are_fine(password):
    assert password_problem(password) is None


def test_context_words_are_documented_and_lowercase_letters():
    assert {"coresync", "values", "goals", "ценности", "valores"} <= set(passwords.CONTEXT_WORDS)
    assert all(w == w.lower() and w.isalpha() for w in passwords.CONTEXT_WORDS)


def test_context_words_reach_zxcvbn(monkeypatch):
    seen = {}

    def fake_zxcvbn(password, user_inputs=()):
        seen["inputs"] = list(user_inputs)
        return {"score": 4}

    import zxcvbn
    monkeypatch.setattr(zxcvbn, "zxcvbn", fake_zxcvbn)
    assert password_problem("an unrelated phrase", ("Ann Lee",)) is None
    assert "Ann Lee" in seen["inputs"] and set(passwords.CONTEXT_WORDS) <= set(seen["inputs"])


def test_frontend_meter_uses_the_same_words():
    import os
    import re
    path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "coresync", "src", "util", "passwordStrength.js")
    if not os.path.isfile(path):
        pytest.skip("frontend sources not present (backend-only checkout)")
    block = re.search(r"CONTEXT_WORDS = \[(.*?)\];", open(path, encoding="utf-8").read(), re.S).group(1)
    assert tuple(re.findall(r"'([^']+)'", block)) == passwords.CONTEXT_WORDS
