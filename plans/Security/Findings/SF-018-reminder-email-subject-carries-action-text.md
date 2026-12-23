# SF-018 · Reminder emails put the action text in the subject line (lock screens, inbox previews)

| Field | Value |
|-------|-------|
| **ID** | SF-018 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: generic subject per REPORT §3, template copy in en/ru/es |
| **Area** | Backend · email delivery / Privacy · minimisation |
| **Found in** | SR-14 (template review) |
| **Reference** | GDPR Art. 5(1)(c), 25, 32; ASVS V14.2 (sensitive data in transit/UX) |
| **Related tasks** | SR-14, SR-23, I-11.02, I-11.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 05ddfe2: reminder subject is now generic in en/ru/es ("You have a CoreSync reminder" / "Tienes un recordatorio en CoreSync" / "У вас напоминание в CoreSync"); the summary stays in the body. Templates rebuilt, snapshots updated, test over all languages. Opt-in setting to show details not added. Push titles to be checked when the push sender is built (I-15.10).
- Decision (owner, REPORT.md §3): Fix.
- Owner decision: generic subject ("You have a reminder") with the text in the body, or a per-user "hide details in email subjects" setting. Copy change in 3 languages + template rebuild.

## Description

`reminder_due/<lang>.txt` starts with `Subject: Reminder: {{ summary }}`: the action summary the user wrote (e.g. a
medication, therapy or religious practice: special-category risk) is the email subject, the most exposed field
(phone lock screens, smartwatch notifications, shared-screen inbox lists, mail-provider indexing). Every other
template uses a generic subject; the digest only puts the period in the subject.

## Impact

Bystanders and anyone glancing at the user's devices see the action text. The user chose the text and opted into
reminder emails (email channel is off by default), so likelihood is low; impact is disclosure of possibly sensitive
habits. Low.

## Steps to reproduce / evidence

`backend/src/email_delivery/compiled/reminder_due/en.txt:1` (same in `ru`, `es`); source MJML in
`backend/email-templates/src/`.

## Expected

Subjects carry no user-written planning text; the summary stays in the body (which most lock screens truncate or hide).

## Analysis

Change the subject to a generic line in all three languages and rebuild the compiled templates; optionally keep the
current behaviour behind an opt-in setting. Check push titles the same way when the push sender is built (I-15.10).

## Acceptance criteria

- [x] Reminder subject contains no `summary` (template test over all languages)
