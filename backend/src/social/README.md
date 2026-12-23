# Community

People with similar values can find each other, connect and support each other. Matches stay anonymous until an invite is
accepted. The feature is closed during the private beta (flag `social`).

| Topic | Files |
|-------|-------|
| Who may take part | [`eligibility.py`](eligibility.py), [`rollout.py`](rollout.py), [`rules.py`](rules.py) |
| Matching | [`candidates.py`](candidates.py), [`scoring.py`](scoring.py), [`matching.py`](matching.py), [`match_weights.json`](match_weights.json) |
| Anonymous cards | [`discover.py`](discover.py), [`aliases.py`](aliases.py), [`alias_words.py`](alias_words.py), [`refs.py`](refs.py) |
| Invites and contacts | [`invites.py`](invites.py), [`contacts.py`](contacts.py), [`cooldowns.py`](cooldowns.py) |
| Chat (encrypted at rest) | [`chat.py`](chat.py), [`retention.py`](retention.py) |
| Safety | [`content_filter.py`](content_filter.py) with [`content_lists/`](content_lists/README.md), [`blocking.py`](blocking.py), [`reports.py`](reports.py), [`moderation_controller.py`](moderation_controller.py) |
| Endpoints, documents, deletion | [`controller.py`](controller.py), [`models.py`](models.py), [`erasure.py`](erasure.py) |
| Load test | [`load_test.py`](load_test.py) |

Two rules hold everywhere: whether two people may see each other is decided only in `rules.py`, and a user id is never sent
to someone who isn't a contact. Moderation: [runbook](../../../docs/runbooks/moderation.md).
