"""Read the suggestions content tree (I-03.01): `content/suggestions/<category>/<value>.yaml`.

Each file holds one value template (`value:`), its goal templates with nested actions (`goals:`, filled by the
content waves) and `translations_pending:` notes for languages that still need a translator. The import script
(I-03.03) validates the result with `suggestions.models.validate_catalogue`.
"""
import os
from pathlib import Path

import yaml

# The repo checkout by default; containers mount the content and point SUGGESTIONS_CONTENT_DIR at it.
CONTENT_DIR = Path(os.environ.get("SUGGESTIONS_CONTENT_DIR")
                   or Path(__file__).resolve().parents[3] / "content" / "suggestions")


def load_file(path):
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    value = doc.get("value") or {}
    goals, actions = [], []
    for goal in doc.get("goals") or []:
        goal = dict(goal)
        for action in goal.pop("actions", None) or []:
            actions.append({"goal_template_ids": [goal.get("id")], **action})
        goals.append(goal)
    return {"value": value, "goals": goals, "actions": actions, "pending": doc.get("translations_pending") or {}}


def load_tree(root=CONTENT_DIR):
    """{"values": [...], "goals": [...], "actions": [...], "files": {value_id: path}, "pending": {value_id: {...}}}."""
    raw = {"values": [], "goals": [], "actions": [], "files": {}, "pending": {}}
    for path in sorted(Path(root).glob("*/*.yaml")):
        part = load_file(path)
        raw["values"].append(part["value"])
        raw["goals"].extend(part["goals"])
        raw["actions"].extend(part["actions"])
        raw["files"][part["value"].get("id")] = path
        raw["pending"][part["value"].get("id")] = part["pending"]
    return raw
