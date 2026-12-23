# 5. User profile improvement plan

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

## 5.1 Current profile

`users` document: `name, email, source, password(hash), email_verified, token_version, gender, age_range, location (free text), timezone, date_of_birth, agreed_with_terms, subscribed_to_news, create/last_modified dates`.

Problems:
- **Auth/security fields and personal fields share one document.** It's easy to leak something (password hash, token version) or over-share in future social endpoints.
- `date_of_birth` and `age_range` are **redundant** (age range can be derived).
- `location` is free text (unusable for matching, inconsistent), and "Locate me" reverse-geocodes precise coordinates.
- `gender` is collected "to personalise the report" but isn't used anywhere.
- Nothing describes **why** someone is here or **how they'd like to connect**, which is the most useful signal for a social product.
- No avatar, display name vs. legal name, or handle.

## 5.2 Principles
1. **Social is opt-in.** The default profile is private; nothing is discoverable until the user turns it on.
2. **Few typed fields, mostly derived signals.** The best matching data (values, goals, activity) already exists. Ask only for what can't be derived.
3. **Per-field visibility** for anything shown to others.
4. **Progressive profiling.** Ask at the moment it's needed (e.g. when enabling Community), not at sign-up.
5. **Privacy by design (GDPR).** Data minimisation, explicit consent for using values (which can reveal health or religion, a *special category* under GDPR Art. 9) in matching, export and deletion.

## 5.3 Proposed fields

### Identity (shown to accepted contacts only)
| Field | Type | Notes |
|-------|------|-------|
| `display_name` | str ≤ 40 | Replaces `name` in the UI; can differ from the legal name |
| `handle` | slug ≤ 20, unique, case-insensitive | `@handle`, revealed only after an invite is accepted (plan 6); reserved words blocked; at most 1 change per 30 days |
| `avatar` | image (object key in the deployment platform's storage, or MongoDB **GridFS** as the in-house fallback) or generated | Upload via a presigned URL, ≤ 2 MB, JPEG/PNG/WebP, re-encoded to 256 px; default is a generated pattern in the user's favourite value colour |
| `bio` | str ≤ 160 | "What I'm working on" |
| `pronouns` | optional str ≤ 20 | Free text, optional |

### Matching signals (opt-in, each with visibility)
| Field | Type | Why it's worth asking |
|-------|------|-----------------------|
| `intents` | multi: `accountability_partner`, `mentor`, `mentee`, `discussion`, `local_meetups`, `just_browsing` | **The single most valuable social field**: it tells the engine what kind of connection to propose (mentor ↔ mentee are complementary) |
| `life_stage` | single: `student`, `early_career`, `established_career`, `career_change`, `parent_young_kids`, `entrepreneur`, `retired`, `other` | Strong similarity signal with low sensitivity |
| `languages` | multi ISO codes | Hard filter for matching (people must be able to talk) |
| `country`, `city` | ISO country + city id (structured, from a picker) | City-level only, never coordinates; drives "local meetups" |
| `focus_areas` | **derived** from value categories (plan 3), override allowed | No typing needed |
| `top_values` | **derived** (user's 5 highest-importance values with `template_key`) | Primary matching vector |
| `age_bracket` | **derived** from `date_of_birth` (18–24, 25–34, …) | Replaces `age_range`; exact DOB never shown |

### Social preferences
| Field | Default | Meaning |
|-------|---------|---------|
| `discoverable` | **false** | Appear in others' "People like you" |
| `invites_from` | `matches` | `matches` / `same_country` / `nobody` |
| `show` | `{values:true, goals_categories:true, life_stage:true, city:false, age_bracket:false, bio:true}` | What anonymous cards and contacts see |
| `consent_matching_values` | false (required for discoverable) | Explicit GDPR Art. 9 consent: "Use my values and goals to find similar people" |
| `notify` | `{invites:true, messages:true, email_digest:"weekly"}` | Notification preferences |

### Derived activity (display opt-in)
`streak_days`, `goals_achieved_count`, `member_since`. These are motivating badges on cards, with no extra input.

### Deliberately **not** collected
Exact address or coordinates, phone, employer, income, religion or political views as fields, sexual orientation, and **gender as a matching filter** (keep gender optional for analytics only, or drop it). Minors: **social features are 18+ only**. `date_of_birth` gates it, and users under 18 can't enable Community.

## 5.4 Data model: split auth from profile

```text
users      { _id, email, email_verified, password, source, token_version, roles…, language, timezone,
             date_of_birth, agreed_with_terms(+version, date), subscribed_to_news, created_at }   # private
profiles   { _id (= user_id), display_name, handle, handle_lc (unique), avatar_key, bio, pronouns,
             intents[], life_stage, languages[], country, city_id, focus_areas_override[],
             social: { discoverable, invites_from, show{…}, consent_matching_values: {granted, at, version} },
             notify{…}, derived: { top_values[], focus_areas[], age_bracket, streak_days, goals_achieved }, updated_at }
consents   { user_id, kind: "matching_values" | "terms" | "marketing", version, granted, at, ip_hash }   # audit trail
```
- `derived.*` is recomputed by a job when values, goals or check-ins change (debounced). It's never user-editable.
- Public projections are built by **one serializer per audience** (`self`, `contact`, `anonymous_card`, `admin`), so a field can't leak by accident. Unit tests assert each projection's exact key set.

## 5.5 API

| Endpoint | Description |
|----------|-------------|
| `GET /users/{id}/profile` · `PATCH` | Own profile (validated enums, handle uniqueness, rate-limited handle changes) |
| `POST /users/{id}/avatar/upload-url` → presigned PUT · `POST /users/{id}/avatar/confirm` | Avatar upload (type/size checks, re-encode job) |
| `GET /users/{id}/consents` · `POST` | Grant or withdraw; withdrawing matching consent sets `discoverable=false` and purges match candidates |
| `GET /users/{id}/export` | GDPR export (JSON zip: account, profile, values, goals, actions, logs, reports, contacts, messages) |
| `DELETE /users/{id}` | Existing; extended to profiles, avatars, social data (plan 6) |
| `GET /places?q=&country=&lang=` | City autocomplete from a **locally imported GeoNames dump** (free, CC BY). `cities15000` (~25k cities with alternate names in en/ru/es) is imported by a script into a `places` collection with a text index, so there are no external calls and no browser geolocation. A hosted geocoding API is a last resort and needs the author's consent |

Account essentials to ship alongside (gaps from plan 0): **email verification**, **password reset**, **change password** (bumps `token_version`, revoking sessions), **active sessions list** (from `sessions`, plan 03), **delete account** button, and the **export** above.

## 5.6 UX

Settings becomes tabs: **Profile** (display name, handle, avatar, bio) · **Social & privacy** (discoverable switch, consent, intents, life stage, languages, city, per-field visibility with a live "this is how others see you" card preview) · **Account** (email, password, sessions, export, delete) · **Language**.

- Enabling Community starts a **3-step setup**: consent → intents + languages → preview card.
- A **profile completeness** hint shows only inside Social settings, never as a nag elsewhere.
- Remove "Locate me" coordinates; replace it with a city autocomplete.

## 5.7 Migration
1. Create `profiles` from `users`: `display_name = name`; derive `age_bracket`; parse `location` free text into country/city where it matches confidently, otherwise leave it empty and ask on the first Social setup.
2. Generate a provisional unique `handle` (`ada-lovelace-4821`) that the user can change.
3. `age_range` and `gender`: stop collecting; keep existing values only if the privacy policy covers them, otherwise purge after a notice period.
4. All social defaults off.

## 5.8 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | `profiles` split, serializers per audience, migration, profile API | 3 d |
| 2 | Account essentials: verify email, reset/change password, sessions list, delete/export | 4 d |
| 3 | Avatar upload pipeline (presigned URL, re-encode) | 2 d |
| 4 | Social & privacy settings UI, consent records, city autocomplete, card preview | 4 d |
| 5 | Derived signals job (top values, focus areas, streaks) | 2 d |
| **Total** | | **≈ 15 dev-days** |

Dependencies: plan 3 (`template_key` for top values and categories), plan 1 (localized enums), plan 7 (social feature flags).
