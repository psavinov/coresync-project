# Breach register (GDPR Art. 33(5))

Every personal-data breach and every security incident that might have been one, **whether or not it was notified**:
the facts, the effects, the remedial action and the reasons for each decision. The AEPD may ask for it. Procedure:
[security-incident.md](security-incident.md).

**Where the live register is kept:** this file is the template. Real entries hold incident details that must not be
in git: keep them in **‹fill: e.g. an encrypted document in the company drive, access: owners only›** and keep it
at least 5 years after the incident is closed. Never paste secrets or personal data of the people affected (counts and
categories only; ids only where needed, hashed if possible).

## Index

| Ref | Opened (UTC) | Title | Outcome (no risk / risk / high risk / not a breach) | AEPD notified | People told | Closed |
|-----|--------------|-------|-----------------------------------------------------|---------------|-------------|--------|
| BR-YYYY-NN | | | | yes (date, receipt no.) / no (why) | yes (date, count) / no (why) | |

## Entry template (copy per incident)

```markdown
### BR-YYYY-NN · short title

| Field | Value |
|-------|-------|
| Opened | YYYY-MM-DD HH:MM UTC, by … |
| T0 (became aware) | YYYY-MM-DD HH:MM UTC: how we knew (alert, report, processor notice …) |
| Incident lead | … |
| Type | confidentiality / integrity / availability |
| Status | open / contained / closed (date) |

**What happened.** Facts only, with times (UTC). Ongoing? How it started (root cause once known).

**Data and people.** Categories (account, plan content, chat, profile, support, security material, analytics,
backups); special-category data yes/no; approximate number of people and of records; minors yes/no; which countries.

**Protection.** Encrypted / hashed / pseudonymous? Were the keys safe?

**Likely consequences for the people.** …

**Containment and remedial action.** Each action with time and who (sessions ended, secrets rotated, IPs blocked,
restore …). Evidence saved where.

**Risk decision.** No risk / risk / high risk, **and why** (the reasoning is what Art. 33(5) asks for). Tools used
(Asesora Brecha, Comunica-Brecha RGPD), advice taken.

**AEPD notification.** Date/time, receipt number, phased (follow-ups and dates), or: not notified because …; if after
72 h, the reasons for the delay.

**Notice to the people affected.** Date, channel, language versions, number of recipients, copy of the text (link), or:
not told because … (Art. 34(3) a / b / c).

**Follow-up.** Findings / bugs filed (SF-…, B-…), regression test, post-mortem date and link, documents updated
(threat model, RoPA/DPIA, privacy policy), temporary measures undone.
```
