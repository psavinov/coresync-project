# Retired profile fields (I-05.21, data minimisation)

`users.gender` and `users.age_range` were asked for in Settings but nothing uses them any more (the derived
`profiles.derived.age_bracket` comes from the date of birth). Since I-05.21:

- No screen asks for them (Settings, sign-up).
- The API ignores them in sign-up and `PATCH /users/<id>` (old clients sending them still work) and no longer
  returns them, nor derives `age_range` from the date of birth.
- Values stored before stay in the database until the purge below. Data exports and erasure still cover them.

The free-text `users.location` was retired the same way by I-05.19 (city picker, `profiles.city_id`; no browser
geolocation, no reverse geocoding): ignored by the API, not returned, purged with `--field location`.

## Purge plan

1. **Notice.** Add an entry to the privacy policy changelog ("We no longer collect gender or age range and will
   delete the values you gave us on <date>") and show it with the next consent/what's-new notice. Owner decides the
   date; at least 30 days after the notice goes out.
2. **Dry run** on production after the date: `backend/.venv/bin/python backend/scripts/purge_retired_fields.py`
   prints how many users still hold the fields.
3. **Purge:** the same command with `--confirm` (`$unset` of both fields; `--field location` for the old location
   once I-05.19 has been live for the notice period).
4. **Backups** age out on their normal schedule (docs/privacy/retention.md); restores go through the deletion
   ledger as usual, and a restored value is ignored by the app and removed by re-running step 3.
5. Remove `gender`, `age_range` (and later `location`) from `db.model.user.User` after the purge.
