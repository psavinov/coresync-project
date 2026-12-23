"""Rollout flags for features that shipped in waves A–B (I-14.09, plans/14 §14.3). The SPA reads them with
`useFlag(key, fallback)`; turning one off (`PATCH /api/v1/admin/flags/<key> {"enabled": false}`) restores the old
path on the next entitlements reload (login, token refresh ≤ 15 min, or a page load).

The fallback (used when the flag doesn't exist or the entitlements haven't loaded) is the shipped behaviour, so a
missing flag never hides a feature. `social` is seeded off: Community is frozen (I-06.27) until the criteria in
docs/beta.md are met, then it opens for the `beta` cohort first.
"""
from flags.models import Flag
from flags.service import bump_version
from util.time_util import utcnow

SEED_ACTOR = "seed"

ROLLOUT_FLAGS = {
    "sse": ("Live updates over Server-Sent Events (I-08.13). Off: the app polls the unread count every 60 s.", True),
    "canvas_map": ("Map view of values → goals (/app/map, I-04.25). Off: the route redirects to the values grid "
                   "and the link is hidden.", True),
    "report_v2": ("Report history chart and weekly review (/app/report/history, /app/review, I-02.18/22). Off: "
                  "both redirect to the report and their links are hidden.", True),
    "social": ("Social features (plan 6). Dark until built; roll out to the `beta` cohort first.", False),
    # RI-002 (2026-12-16): free and paid plans both get these; the flags are the switch. Paid only: targeting
    # roles ["premium"]. Off: the endpoints answer 404 and the UI hides them (docs/analytics/feature-flags.md).
    "report_simulator": ("Report \"Try it yourself\" simulator (RP-04, POST /users/{id}/report/simulate). Off: 404 "
                         "and the card is hidden.", True),
    "report_recap": ("Weekly recap and this week's focus (RP-05: /app/report/:id/recap, GET …/recap, GET /focus). "
                     "Off: 404, recap links open the saved report, no focus strip or review pre-fill.", True),
    # AI v2 (plans/16-ai-coach-v2.md, 2026-12-21): best times, slip risk, skip reasons and reflection prompts, quick add
    "ai_coaching": ("AI coaching v2 (I-16.13–16.16): best-time drafts, at-risk actions, skip reasons and reflection "
                    "prompts on Today, quick add from a sentence. Off: those endpoints answer 404 and the UI hides "
                    "them.", True),
    "ai_semantic": ("Meaning-based matching in the API (I-16.12): goal sharpening picks catalogue goals by meaning, "
                    "custom-value ideas borrow the nearest templates' goals, the safety check also catches crisis "
                    "paraphrases. Off: word overlap and phrase lists only.", True),
}


def seed(db, now=None):
    """Create missing rollout flags (never touches an existing one). Returns the keys created."""
    now = now or utcnow()
    created = []
    for key, (description, on) in ROLLOUT_FLAGS.items():
        doc = Flag(_id=key, description=description, enabled=on, rollout=100 if on else 0,
                   targeting={"cohorts": [] if on else ["beta"]}, updated_at=now, updated_by=SEED_ACTOR).to_bson()
        if db.flags.update_one({"_id": key}, {"$setOnInsert": doc}, upsert=True).upserted_id is not None:
            created.append(key)
    if created:
        bump_version(db)
    return created
