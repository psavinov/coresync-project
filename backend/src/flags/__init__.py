"""In-house feature flags (I-14.08, plans/14 §14.3): temporary rollout controls and kill switches.

Not RBAC: entitlements are permanent product rules per plan; flags are short-lived switches for risky changes.

    from flags import is_enabled, variant
    if is_enabled("new_canvas", user):          # user doc (or None for anonymous)
        ...
    layout = variant("onboarding_layout", user) # "a" | "b" | … or the flag's default variant

See flags/service.py (evaluation, cache) and flags/models.py (document shape).
"""
from flags.service import evaluate, evaluate_all, is_enabled, variant  # noqa: F401
