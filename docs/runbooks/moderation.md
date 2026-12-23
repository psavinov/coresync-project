# Moderation backlog

Alert: `ModerationBacklog` (oldest open report > 2 days, or > 20 open). Work the queue in the admin area (Reports); resolve or dismiss each report, escalate threats or illegal content per [security-incident.md](security-incident.md). If volume is abnormal, look for a brigading pattern (Grafana *Social and community*: reports and blocks per day).

## Who moderates and how fast (BR-18)

During the beta the owner moderates; a second staff member with `moderation.access` covers holidays. Reports are
answered within **2 days** (the `ModerationBacklog` alert); **urgent** ones the same day.

**Urgent** means a threat of violence, self-harm, a child at risk, sharing someone's intimate images, or a person
stalking or harassing another off the app. Then:

1. Suspend the reported account (`POST /api/v1/admin/users/<id>/suspend`) so contact stops; don't delete anything:
   the messages are the evidence.
2. Reply to the reporter: we have acted, and if anyone is in immediate danger, call **112** (Europe) or **911** (US,
   Canada). Self-harm: share the crisis lines from the Help center.
3. Illegal content or a credible threat: follow [security-incident.md](security-incident.md) and report it to the
   police (Spain: Policía Nacional, 091) when the law requires it or a person is at risk.
4. Note what you did in the report's resolution.
