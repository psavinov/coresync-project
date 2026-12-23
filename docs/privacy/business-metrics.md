# Business metrics in Prometheus/Grafana: definitions and privacy design (OB-10)

Status: **approved by the owner** (every decision in §10, recommended options, thresholds in §9).
OB-11 (live domain counters) and OB-12 (business exporter) build on it. Written against the code at that date.

This note decides which business numbers go to Prometheus/Grafana, where each comes from, how often it changes,
on what legal basis, and which safeguards apply. The technical metrics (OB-03…OB-09) aren't covered: they hold no
user data (`monitoring/metrics.md`).

## 1. Principles (binding for OB-11…OB-13)

1. **One definition per KPI.** Every product KPI is defined in `backend/src/analytics/metrics.py` and stored in
   `metrics_daily`. The exporter copies fields. Neither the exporter nor Grafana defines a KPI a second time.
   Derived values (stickiness, pooled cohort rates, §2) are written as functions in `analytics/metrics.py` and
   read from there.
2. **Aggregates only.** Prometheus never receives a user id, actor hash, e-mail, IP, device id, push token,
   free text, coordinates, a social edge or a timestamp of one person's action (§6).
3. **Closed label lists.** Every label value comes from a list fixed in code (`backend/src/metrics/definitions.py`,
   enforced by `make metrics-check`). No label holds user input, a template key or a date.
4. **Structure, never content.** No metric is derived from what a value, goal or action *is about*: no titles,
   no descriptions, no categories, no template keys. The only allowed facts are counts, rates, and how complete
   or consistent the plan is (§4).
5. **k-anonymity ≥ 5.** The exporter enforces it before a value is exposed (§5).
6. **Flows are counters, stocks are gauges.** Flows (something happened) are live counters in the app (OB-11).
   Stocks (how many there are now) and daily KPIs are exporter gauges (OB-12).

## 2. Product KPIs (exporter, from `metrics_daily`, OB-12)

Exported as `coresync_kpi{kpi="…"}`. Each value describes the **last complete UTC day**;
`coresync_kpi_as_of_timestamp_seconds` gives the start of that day. The exporter refreshes every 60 s, but the
values change only when `jobs/analytics.py` recomputes the day (nightly, and hourly for today, which isn't exported
because it's incomplete). Users here are users who gave analytics consent (I-14.05). Event-based numbers (sign-ups,
surveys, AI drafts) count everyone, without identity.

| `kpi` | Definition (`analytics/metrics.py`) | Field | Floor (§5) |
|-------|-------------------------------------|-------|-----------:|
| `north_star_users_7d` | consenting users with ≥ 1 done check-in in the 7 days | `north_star.follow_through_users_7d` | none |
| `dau` / `wau` / `mau` | consenting users with any event on the day / in 7 / in 30 days | `active.*` | none |
| `stickiness_ratio` | DAU / MAU (new helper `stickiness(doc)`, not stored) | derived | MAU ≥ 5 |
| `check_ins_per_wau` | check-ins (done + skipped) in 7 days / WAU | `engagement.check_ins_per_wau` | WAU ≥ 5 |
| `follow_through_rate_7d` | done / (done + skipped) check-ins in 7 days | `outcome.follow_through_rate_7d` | WAU ≥ 5 |
| `goals_achieved` | `goal_achieved` events on the day | `outcome.goals_achieved` | none |
| `signups` | `user_signed_up` events on the day (everyone) | `signups` | none |
| `activation_rate` | activated within 24 h (≥ 3 values, ≥ 1 goal, ≥ 1 action) / cohort size, **pooled over the last 7 complete cohort days** (new helper `pooled_cohort(docs)`) | `cohort.activated_24h`, `cohort.size` | pooled size ≥ 5 |
| `retention_d1` / `_d7` / `_d30` | retained on day N / cohort size, pooled over the 7 latest cohorts whose day N is over | `cohort.retained.*` | pooled size ≥ 5 |
| `funnel_<step>_rate` (email_verified, value_created, goal_created, action_created, check_in_done) | cohort members reaching the step within 7 days / cohort size, pooled over the 7 latest final cohorts | `cohort.funnel_7d` | pooled size ≥ 5 |
| `nps_score` | % promoters − % detractors over the last 7 days of answers | `surveys.nps` | responses ≥ 5 |
| `csat_mean` | mean CSAT (1–5) over the last 7 days of answers | `surveys.csat` | responses ≥ 5 |
| `ai_acceptance_rate_7d` | accepted / shown drafts over the use cases that can be accepted | `ai.acceptance_rate_7d` | shown ≥ 5 |
| `ai_helpful_rate_7d` | thumbs up / (up + down) | `ai.helpful_rate_7d` | ratings ≥ 5 |

**Why pooled cohorts:** a cohort is the users who signed up on one day. In the beta most days have fewer than 5
sign-ups, so a daily cohort rate would usually be hidden, or would show what a single person did. The pooled rate
is a sum of existing `metrics_daily` fields, so it is not a new definition. Per-day cohort tables stay in
`/admin/kpis` (admin role, MFA, audited). That's 21 series, a little under the catalog's ≈ 30.

## 3. Live counters and stock gauges: source and cadence

| Metric | Kind | Source | Cadence | Privacy basis | Consumer |
|--------|------|--------|---------|---------------|----------|
| `coresync_domain_events_total{event}` | counter | app, at the domain choke point; `event` from the closed list in `analytics/events.json` | live (10 s scrape) | operational statistics, legitimate interest (§7) | Product overview (OB-18) |
| `coresync_check_ins_total{status}` | counter | `action_log` service | live | §7 | north-star panel (live view) |
| `coresync_social_actions_total{action}` | counter | social service | live | §7 | Social and moderation dashboard |
| `coresync_privacy_requests_total{kind,outcome}` | counter | export / erasure service | live | legal obligation, Art. 6(1)(c) (shows that Art. 15/17 requests are handled) | Privacy SLA panel, alert |
| `coresync_kpi{kpi}`, `…_as_of_…` | gauge | exporter ← `metrics_daily` | 60 s read; changes daily | consent (I-14.05) for user-based KPIs, §7 for event totals | Product KPIs, Beta exit |
| `coresync_entities{kind,state}`, `coresync_users_by_state{state}` | gauge | exporter, counting queries | 60 s | §7 | Product overview, capacity |
| `coresync_users_by_language{language}` (en, ru, es) | gauge | exporter | 60 s | §7 | localisation priorities |
| `coresync_social_stock{state}`, moderation and support backlog gauges, privacy and outbox age gauges | gauge | exporter | 60 s | §7; privacy ages: Art. 6(1)(c) | Operations, alerts |
| `coresync_sessions_active`, `coresync_flags_enabled` | gauge | exporter | 60 s | §7 | Operations |
| Plan structure (§4) | gauge | hourly `plan_stats` job → one `plan_stats` document → exporter | hourly | §7 | Plan quality dashboard |
| Revenue (OB-13) | gauge, counter | billing (plan 10, not built) | — | contract, Art. 6(1)(b) | Revenue dashboard |

Domain counters are counted in the API process, at the same place as the existing `track()` call. They don't read
the `events` collection and don't depend on Redis.

## 4. Plan structure metrics (Catalog §2.2-B2): content check

Each metric below only says whether something is filled in, how many items there are, or what the report engine
computed from weights and dates. None reads a title, a description, a category or a template.

| Metric | Reads | Content-free | Note |
|--------|-------|:-:|------|
| `goal_target_fill_ratio{level}` | whether `min` / `mid` / `max` are set | ✅ | the target **values** aren't read |
| `goals_by_targets_filled{filled}` | count of set targets (0–3) | ✅ | |
| `goal_issues{issue}` | dates, action links, check-in dates | ✅ | codes from `report/insights.py` |
| `users_with_insight{code}` | report insight codes | ✅ | **8 codes**, including `WINS` (the catalog listed 7) |
| `users_by_structure{stage}` | whether values / goals / actions exist | ✅ | |
| `per_user_entities{kind,stat}` | counts per user | ✅ | avg, p50, p90; floor applies |
| `goals_by_weight{band}` | weight 1–5 in 3 bands (`report.rules`) | ✅ | a priority, not a topic |
| `actions_by_repeat{type}` | repeat rule | ✅ | the values are `none` and `db.model.types.REPEAT_RULES` (daily, weekly, bi-weekly, monthly, yearly), **not** "once/custom" as in the catalog |
| `alignment_score{stat}` | report engine score (weights × effort) | ✅ | avg, p10, p50, p90; floor applies |
| `value_status{status}` | engine status (none, aligned, needs_attention, over_invested) | ✅ | share of (user, value) pairs |
| `plan_follow_through_ratio{stat}` | engine's 28-day done / expected | ✅ | floor applies |

**Excluded:** any breakdown by value or goal category (`value_templates.category`, the social matching categories
`health`, `family`, `spirit`, …), by template key, or by suggestion template. Users' values can reveal health,
religion, sexuality or family life (Art. 9 GDPR), and a count per category on a small user base points at people.
Template-level suggestion statistics stay in Mongo (`suggestion_events`, admin only).

## 5. k-anonymity rule (enforced in the exporter)

The exporter applies one function (`metrics_exporter.privacy.suppress`) to every value before setting a gauge. A
unit test runs it on every exported family.

1. **Ratios, means, percentiles:** if the number of contributing users (for event-based rates: answers, drafts or
   ratings) is below **5**, the series is removed, not set to 0. Panels show "not enough data".
2. **Breakdowns** (a label that splits users: `language`, `state`, `stage`, `band`, `status`, `code`): a bucket
   with 1–4 users is removed. If exactly one bucket is removed and the total is also exposed, the smallest other
   bucket is removed as well, so the hidden one can't be recovered by subtraction.
3. **Zero is allowed.** A bucket with 0 users says nothing about anyone and is shown.
4. **Whole-population totals** (DAU, sign-ups, entity counts by state) aren't suppressed. They describe everyone
   together, and the only viewers are the Product team, who already have admin access (§8).
5. The floor is a constant, `K_MIN = 5`, in one place. Raising it needs no other change.

Counters (§3) aren't suppressed. They count events, they aren't split by any user attribute, and their labels are
operational (`status`, `action`, `event`).

## 6. Not exported, ever

Per-user rows or any series keyed by a person; user ids, actor hashes, handles; e-mail addresses; IP addresses;
device ids, push tokens, user agents; free text (titles, descriptions, notes, check-in comments, survey comments,
support messages, chat messages, AI prompts and outputs); coordinates and places; social graph edges (who is
connected to, invited, blocked or reported whom); value, goal and action categories and template keys; per-cohort
or per-date labels; acquisition channel; timestamps of an individual's action.

Other places that hold these keep their own controls: `/admin/kpis` and Metabase for per-day tables, Mongo for
everything else.

## 7. Legal basis for operational counters (decides OI-006)

**Situation.** `metrics_daily` user KPIs count only users who gave analytics consent. The OB-11 counters and the
exporter's stock gauges count all users' events and records, as totals. The code already does this:
`analytics/tracking.py` records events of non-consenting users **without an actor**, and they count in the event
totals (`signups`, `events`).

**Decision (approved).** Legitimate interest, Art. 6(1)(f) GDPR, for "operational and usage statistics as totals".

- **Purpose:** running the service (capacity, reliability, abuse, the GDPR request SLA) and deciding what to
  improve.
- **Necessity:** a total can't be produced without counting the act. Consent-only totals would make sign-ups,
  load and abuse numbers wrong by the opt-out rate, which defeats the operational purpose.
- **Balancing:** personal data is touched only for the moment the counter is incremented, in memory. What is
  stored is anonymous (Recital 26). No identifier, no content, no per-user series, no profiling. The data never
  feeds a decision about a person and is never shared with third parties.
- **Expectation:** the privacy notice must say so (OI-010).
- **ePrivacy (Art. 5(3)):** doesn't apply. The counters read nothing from the user's device: they count
  server-side handling of requests the user made.

These statistics never feed per-user profiles, recommendations or analytics `events`. User-based
KPIs (DAU, retention, funnels) stay consent-only as they are today.

**Web vitals (OB-22) are different: they need consent.** The SPA would read timing data from the browser's
Performance API and send it. That is access to information stored in the terminal equipment (ePrivacy Art. 5(3)),
and it isn't strictly necessary to provide the service. So the reporter loads, and beacons are sent, only with
analytics consent. With consent off, nothing is sent.

*Implemented (OB-22):* `frontend/coresync/src/util/webVitals.js` loads the `web-vitals` library only after
the `analytics` cookie choice (a later choice starts it, withdrawing stops sending), samples 25 % of page views and
sends the SPA section (one of 12, never the path) and four numbers with `credentials: 'omit'`. The endpoint
(`POST /api/v1/telemetry/vitals`) reads no cookie or user, stores and logs nothing, and only feeds two histograms
(`monitoring/metrics.md`). Playwright: `e2e/tests/web-vitals.spec.js` (no consent → no request).

Rejected alternative: consent for everything. OB-11 would count only consenting users, and sign-up and check-in totals would then differ from operational reality by the opt-out rate.

### RoPA entry (for `docs/compliance/ropa.md`, created by E-13.05 / SF-035)

| Field | Entry |
|-------|-------|
| Activity | Operational and usage statistics (monitoring) |
| Purpose | Service reliability, capacity, abuse detection, GDPR request SLA, product improvement from totals |
| Legal basis | Art. 6(1)(f) legitimate interest (balancing test: this note §7); privacy-request counters Art. 6(1)(c); user-based KPIs Art. 6(1)(a) consent (I-14.05) |
| Data subjects | Users (all for totals; consenting users for user-based KPIs) |
| Data | Counts and rates only; no identifiers, content or special-category data (Art. 9 data excluded by design, §4) |
| Recipients | Product team (Grafana, role-restricted); no processors beyond the hosting provider |
| Transfers | None outside the hosting region |
| Retention | Prometheus series ≤ 30 days; KPI history in `metrics_daily` (aggregates, kept) |
| Safeguards | Closed labels (`make metrics-check`), k ≥ 5 suppression in the exporter, read-only exporter DB user, Grafana access by role |

## 8. Access and retention

- **Who sees business dashboards:** the Product team only, through a Grafana folder `Business` whose permissions
  allow the Product team (OB-19: teams and folder permissions; OB-18: the dashboards). There is no anonymous access, and on-call engineers get only the technical
  folders. The Grafana exposure model is decided in OI-003.
- **Access log:** production Grafana runs with `router_logging = true` and the user in the log line. Who opened
  which dashboard ends up in the container log, kept 30 days like other request logs (`docs/privacy/retention.md`,
  SF-001). Set with the Grafana deployment (OB-19).
- **Retention:** Prometheus has one retention for all series: 7 days locally, at most **30 days** in production
  (OB-20). KPI history doesn't depend on it: `metrics_daily` keeps the daily aggregates and rebuilds from `events`.
- **Resolution:** business panels use ranges of at least 1 h (`increase(…[1h])`) or daily values. At 10-second
  resolution, a viewer who knows a person just acted could tie a counter step to that person.

## 9. Beta exit criteria (BR-20) → metrics

Thresholds **approved** and copied into BR-20. The "Beta exit" dashboard (OB-18) reads them from one
panel variable each.

| BR-20 question | Metric (Prometheus) | Threshold |
|----------------|---------------------|--------------------|
| Do new users get to a working plan? | `coresync_kpi{kpi="activation_rate"}` | ≥ 0.40, pooled, 4 weeks in a row |
| Do they come back after week 1? | `coresync_kpi{kpi="retention_d7"}` | ≥ 0.25 |
| Do they still use it in week 4? | `coresync_kpi{kpi="retention_d30"}` | ≥ 0.15 |
| Do they follow through? (north star) | `north_star_users_7d / wau` and `follow_through_rate_7d` | north star ≥ 50 % of WAU; follow-through ≥ 0.60 |
| Is the AI coach useful? | `ai_acceptance_rate_7d`, `ai_helpful_rate_7d` | ≥ 0.30 accepted; ≥ 0.70 helpful |
| Which features are used? | `increase(coresync_domain_events_total[7d])` by `event`, `users_by_structure` | ≥ 50 % of active users at `active_plan` |
| Would they recommend it? | `nps_score`, `csat_mean` | NPS ≥ 30 with ≥ 20 answers; CSAT ≥ 4.0 |
| Is it reliable? | API availability SLO (OB-14), `coresync_http_request_total` 5xx ratio | ≥ 99.5 % over 28 days |
| Are privacy requests on time? | `coresync_privacy_erasure_oldest_pending_age_seconds`, `…export…` | never above 30 days |
| Nothing blocking? | not a metric: no open Blocker/Must items, SR Critical/High closed | — |

### 9.1 Metric → events, and the day-1 check

Which events feed each exit metric (catalogue: `backend/src/analytics/events.json`). Consent rules from §1 apply:
user-level numbers count only people who accepted analytics; event-only numbers count everyone, without identity.

| Metric | Events (or source) |
|--------|--------------------|
| `activation_rate`, `funnel_*_rate` | `user_signed_up` (cohort), `email_verified`, `value_created`, `goal_created`, `action_created`, `check_in_recorded` (`status=done`) |
| `retention_d7` / `_d30`, `dau`/`wau`/`mau` | any event by a consenting user (`user_logged_in`, `report_viewed`, `check_in_recorded`, …) |
| `north_star_users_7d`, `follow_through_rate_7d` | `check_in_recorded` (`status` done / skipped) |
| `ai_acceptance_rate_7d`, `ai_helpful_rate_7d` | `ai_draft_shown`, `ai_draft_accepted`, `ai_draft_dismissed`, `ai_draft_rated` |
| feature usage | `coresync_domain_events_total{event}` (all catalogue events), `users_by_structure` (plan structure, §4) |
| `nps_score`, `csat_mean` | `survey_answered` (`survey=nps`/`csat`), `survey_dismissed` for the response rate |
| availability, privacy requests | HTTP metrics and the privacy job gauges: no product events |

**Day-1 check on the beta environment** (after the first deploy, before the first invite): sign up a test account
with analytics accepted, then verify, add 3 values, a goal and an action, check one in, open the report, ask for an AI
draft and accept it, and complete a weekly review (it can offer the NPS survey; if not, check `survey_*` events in
week 1). Next day (after `jobs/analytics.py` runs) the
account shows up in `/admin/kpis` cohort tables and every row above has a non-zero count for that day (event-only
counts like `ai_draft_shown` immediately in `coresync_domain_events_total`). Delete the account afterwards; the
cohort keeps only counts.

## 10. Owner decisions (all approved)

1. Approve the metric list (§2–§4) and the exclusions (§4, §6).
2. Legal basis for operational counters: legitimate interest (recommended) or consent only; web vitals only with consent (§7, OI-006).
3. Privacy notice sentence and RoPA entry (§7). Both must be in place before the OB-11 counters reach production (OI-010). Editing the policy bumps `LEGAL_VERSIONS` and asks every user to accept it again, so the sentence ships with the next planned policy version.
4. The Product team as the only audience for the Business folder (§8).
5. Beta exit thresholds (§9, BR-20).

## 11. Implementation record (OB-12)

How the exporter carries out §2–§6, and where it differs from the inventory in the plan's catalog:

- **Narrower database access than planned.** The exporter user `coresync_metrics` (`mongo/initdb/30-metrics-user.js`)
  has `find` on `metrics_daily`, `plan_stats` and five views (`metrics_view_*`) that keep only status / type / channel
  / date fields, with no `_id`. It can't read `users`, support ticket bodies, report snapshots, sessions' tokens or
  any plan collection. Everything that needs a user collection (entity counts, users by state and language, social
  stock, plan structure) is computed by the hourly `aggregate_plan_stats` job, which runs in the worker with the app
  user. So these gauges refresh hourly, not every 60 s.
- **No content leaves MongoDB in the job either.** Projections leave out every text field. Goal targets are turned
  into booleans in a `$project`, so their text never reaches the worker (test `test_the_job_never_reads_text_fields`).
- **k-anonymity** (§5) is `metrics_exporter.privacy`. For complementary suppression, the second bucket removed is
  the smallest one *with users*, because removing an empty bucket would hide a zero (rule 3) and protect nothing.
  Goal-count breakdowns are suppressed by the number of distinct users behind each bucket.
- **KPIs:** 22 values, not 21: the five funnel rates are counted separately. NPS and CSAT are pooled over the 7
  newest days of answers (`analytics.metrics.surveys_7d`); activation counts only cohort days whose 24 h are over.
- **Not built:** `users_by_state{deletion_pending}` and the export / erasure oldest-pending-age gauges. Erasure and
  export run synchronously in the request, so nothing is ever pending (OI-011). The support backlog is split by
  ticket `type` because tickets have no priority.
