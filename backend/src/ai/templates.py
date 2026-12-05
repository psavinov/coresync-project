"""Versioned prompt/template files (I-16.01, plans/16 §16.3).

`templates/<use_case>.v<N>.json`:

    {"use_case": "...", "version": 2,
     "prompt": "instructions for model back-ends (English; the answer language is a parameter)",
     "languages": {"en": {...strings for the in-house engine...}, "ru": {...}, "es": {...}}}

The highest version is used unless the `ai_template_versions` setting pins one (`{"weekly_summary": 1}`). The version
is part of the cache key and of every result, so changing a template never serves an old answer and evals can tell
versions apart. A file missing a language falls back to English string by string.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent / "templates"
LANGS = ("en", "ru", "es")
DEFAULT_LANG = "en"
_NAME = re.compile(r"^(?P<use_case>[a-z_]+)\.v(?P<version>[0-9]+)\.json$")


class Template:
    def __init__(self, use_case, version, prompt, languages):
        self.use_case, self.version, self.prompt, self.languages = use_case, version, prompt, languages

    def strings(self, lang):
        """The language's strings with English filling any gaps."""
        base = dict(self.languages.get(DEFAULT_LANG) or {})
        base.update(self.languages.get(resolve_lang(lang)) or {})
        return base


def resolve_lang(lang):
    lang = (lang or "").split("-")[0].lower()
    return lang if lang in LANGS else DEFAULT_LANG


@lru_cache(maxsize=None)
def available():
    """{use_case: {version: path}} of the files on disk."""
    found = {}
    for path in DIR.glob("*.json"):
        match = _NAME.match(path.name)
        if match:
            found.setdefault(match["use_case"], {})[int(match["version"])] = path
    return found


@lru_cache(maxsize=None)
def _load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Template(data["use_case"], int(data["version"]), data.get("prompt", ""), data.get("languages") or {})


def load(use_case, pinned=None):
    """The template for `use_case` (highest version, or `pinned`). KeyError for an unknown use case or version."""
    versions = available()[use_case]
    template = _load(str(versions[int(pinned) if pinned else max(versions)]))
    if template.use_case != use_case:
        raise ValueError(f"{use_case}: template file names a different use case ({template.use_case})")
    return template
