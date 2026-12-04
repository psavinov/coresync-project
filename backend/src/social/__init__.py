"""Social interaction (plan 06): matching, anonymous invites, contacts, chat, blocking.

Collections (I-06.01, plans/06 §6.3); documents are validated by `social.models`, indexes are `db.indexes.SOCIAL_INDEXES`:

    match_candidates  a user's scored suggestions (top 50), refreshed by the matching job; TTL 7 days on computed_at
    invites           one *pending* invite per unordered pair (unique partial index on pair_key)
    contacts          one *active* contact per pair (unique partial index on pair_key where active)
    blocks            unique (blocker, blocked); checked in both directions
    cooldowns         no re-match until `until` (TTL); one row per pair, the latest end wins
    conversations     one per contact
    messages          ≤ 2000 characters, newest first per conversation
    abuse_reports     moderation queue

"Unordered pair" = `pair_key(a, b)` = "<smaller id>:<larger id>", so (a, b) and (b, a) collide in a unique index.
User ids never contain ":" (they're [A-Za-z0-9_-]). Pair documents also carry `users: [a, b]` so a user's rows can be
found (and erased) without parsing keys.

Partial indexes use `status: "pending"` and `active: true` rather than `removed_at: null`: MongoDB partial filters
can't test for null or a missing field.
"""

MATCH_CANDIDATES = "match_candidates"
INVITES = "invites"
CONTACTS = "contacts"
BLOCKS = "blocks"
COOLDOWNS = "cooldowns"
CONVERSATIONS = "conversations"
MESSAGES = "messages"
ABUSE_REPORTS = "abuse_reports"
COLLECTIONS = (MATCH_CANDIDATES, INVITES, CONTACTS, BLOCKS, COOLDOWNS, CONVERSATIONS, MESSAGES, ABUSE_REPORTS)

CANDIDATES_TTL_SECONDS = 7 * 24 * 3600
INVITE_TTL_DAYS = 14
COOLDOWN_DAYS = 90


def pair_key(a, b):
    """The same key for (a, b) and (b, a)."""
    if not a or not b or a == b:
        raise ValueError("a pair needs two different users")
    if ":" in a or ":" in b:
        raise ValueError("user ids can't contain ':'")
    low, high = sorted((a, b))
    return f"{low}:{high}"


def pair_users(a, b):
    return sorted((a, b))
