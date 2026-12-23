# Mass email bounce

A hard bounce (DSN `Action: failed`, status `5.x.x`) or 5 soft bounces in a row mark a user's address
`undeliverable` (`users.email_status`, I-11.10): we stop emailing them and the app asks them to fix the address
(I-11.12). That's right for one dead mailbox and wrong when **we** caused the bounces — broken DKIM/SPF/DMARC, a
blocklisted IP, a bad `EMAIL_FROM`, an SMTP relay outage — because then good addresses get flagged by the hundred.
Tested on the E2E stack. Shorthand (`C`, `mongo`): [README](README.md).

## Symptoms

- Many users show the "we can't reach your email" banner; support mail about missing emails.
- `mongo 'db.users.countDocuments({email_status: "undeliverable", email_status_at: {$gte: new Date(Date.now() - 3600e3)}})'`
  is far above the usual handful per hour.

## Email volume high (`EmailVolumeHigh`)

More than 300 emails in an hour is far above beta traffic (≤ 150 testers). Look at which category grows:
`sum by (category) (increase(coresync_email_total{outcome="sent"}[1h]))`. A job sending in a loop or a sign-up/reset
abuse shows up there. Pause the `email` queue as in §1 below, fix the cause, then resume. Beyond any per-email price
of the relay, the cost is sender reputation (blocklists).

## 1. Stop the damage

Pause outgoing email so no more addresses get flagged while you look: run the worker without the `email` queue
([job-backlog.md §2](job-backlog.md#2-pause-one-queue-eg-stop-email-while-fixing-smtp)). Emails wait in Redis.

## 2. Find the cause

Group the recent bounces by status code:

```sh
mongo 'printjson(db.users.aggregate([
  {$match: {email_status: "undeliverable", email_status_at: {$gte: new Date(Date.now() - 6*3600e3)}}},
  {$group: {_id: "$last_bounce.status", n: {$sum: 1}, example: {$first: "$last_bounce.diagnostic"}}},
  {$sort: {n: -1}}]).toArray())'
```

| Codes | Usually means | Fix |
|-------|---------------|-----|
| `5.7.x` (e.g. 5.7.1, 5.7.26) | authentication/policy: DKIM, SPF or DMARC failed, or our IP/domain is blocklisted | check DNS records and DKIM signing (I-11.14 OpenDKIM), blocklist lookups, the provider's postmaster page |
| `5.1.1` across one domain | that provider rejects everyone (often its own outage or a typo'd MX) | wait / contact the provider |
| `4.x.x` piling up into "5 soft bounces" | our relay or the receiving side is throttling | slow down (fewer worker threads), check relay quotas |
| `5.1.1` / `5.1.10` spread across many domains | genuinely dead addresses (e.g. an old import) | nothing to undo |

## 3. Undo the false flags

After the cause is fixed, clear only the addresses flagged by it — same time window, same codes:

```sh
mongo 'const since = new Date("YYYY-MM-DDTHH:MM:SSZ");      // start of the incident
const r = db.users.updateMany(
  {email_status: "undeliverable", email_status_at: {$gte: since}, "last_bounce.status": /^5\.7\./},
  {$unset: {email_status: "", email_status_at: "", soft_bounces: ""}});
print("cleared", r.modifiedCount)'
```

`last_bounce` stays for the record. Users whose address really is dead will bounce again and be re-flagged.

## 4. Resume

Start the normal worker again (the `email` queue drains). Watch Mailpit locally / the relay's logs in production for
new bounces for 30 minutes. Spam complaints (ARF, I-11.11) are separate: they unsubscribe the user from
non-transactional email (`users.email_complained_at`) and must **not** be cleared in bulk.
