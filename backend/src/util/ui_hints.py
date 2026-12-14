"""Contextual tips (DS-20, plans/2026-Improvements/Design/UX-Hints.md §4–§5): which tips the user dismissed for good
and whether tips are off. Stored on the user as `ui_hints: {off, dismissed[]}`; absent on older documents.

HINT_IDS is the closed catalogue; the SPA registry (frontend/coresync/src/hints/registry.js) must list the same ids
(test_ui_hints.py checks)."""

HINT_IDS = ("values.reorder", "goal.targets", "today.swipe", "map.overview", "community.privacy", "settings.tips")
MAX_DISMISSED = 50


def ui_hints_json(state):
    """The stored state with defaults; unknown ids (a tip retired since) are dropped."""
    state = state if isinstance(state, dict) else {}
    dismissed = [h for h in state.get("dismissed") or [] if h in HINT_IDS]
    return {"off": bool(state.get("off", False)), "dismissed": dismissed}
