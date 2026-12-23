# CoreSync beta deployment guide (coresync.me)



The beta runs on one server with Docker: the app at **https://coresync.me**, the API at **https://api.coresync.me**. Billing stays off (everyone is on Free, paid plans show "Coming soon!"). Google sign-in and Community (Discover, invites, contacts, chat) are on. Sign-up needs an invite code.

## What you need before you start

| Item | What to get | Notes |
| --- | --- | --- |
| Server | Ubuntu 24.04, 4 vCPU, 8 GB RAM, 80 GB+ disk, a public IPv4 | e.g. Hetzner CPX31 or DigitalOcean 8 GB. The containers' memory limits add up to about 7.5 GB |
| Domain | coresync.me at Namecheap | Done |
| SSL certificate | Namecheap SSL, or the free built-in one | Read Step 3 first: a basic Namecheap cert may not cover api.coresync.me |
| Email | A mailbox service with SMTP and IMAP | Simplest: Namecheap Private Email, with mailboxes no-reply@, support@, bounce@ |
| Google account | For Google Cloud Console | Needed for "Sign in with Google" |
| Code access | The CoreSync Git repository | The server must be able to `git clone` it (a deploy key or a token) |

Time: about 2 hours, plus up to a few hours for DNS and the certificate to go through.

## Step 1: Prepare the server

Create the server at your provider, write down its **IP address**, and log in with `ssh root@<IP>`.

1. Update the system and turn on automatic security updates:

   ```sh
   apt update && apt upgrade -y
   apt install -y unattended-upgrades git ufw
   ```
2. Install Docker (it includes Compose):

   ```sh
   curl -fsSL https://get.docker.com | sh
   docker compose version     # must be 2.24 or newer
   ```
3. Open only the ports the site needs (SSH, HTTP, HTTPS):

   ```sh
   ufw allow 22/tcp && ufw allow 80/tcp && ufw allow 443/tcp
   ufw enable
   ```
4. Set the clock to sync and the time zone to UTC: `timedatectl set-ntp true && timedatectl set-timezone UTC`.

## Step 2: Point coresync.me to the server (Namecheap DNS)

In Namecheap: **Domain List › coresync.me › Manage › Advanced DNS**.

1. Delete the parking records Namecheap adds by default (a `CNAME www → parkingpage.namecheap.com` and a `URL Redirect @`).
2. Add the records for the site:

| Type | Host | Value | TTL |
| --- | --- | --- | --- |
| A Record | `@` | your server IP | Automatic |
| A Record | `api` | your server IP | Automatic |

3. Set up email. With Namecheap Private Email, choose **Mail Settings › Private Email** on the same page; Namecheap adds the MX, SPF and DKIM records for you. Then add one more record yourself:

| Type | Host | Value |
| --- | --- | --- |
| TXT Record | `_dmarc` | `v=DMARC1; p=none; rua=mailto:support@coresync.me` |

4. Create the mailboxes in Private Email: `no-reply@`, `support@` and `bounce@coresync.me`.
5. Check after 10–30 minutes, from your laptop: `dig +short coresync.me` and `dig +short api.coresync.me` must both print the server IP.

## Step 3: The SSL certificate

One certificate must cover **both** `coresync.me` and `api.coresync.me`. Check which kind you bought in **Namecheap › Products › SSL Certificates**:

| You bought | Covers api.coresync.me? | What to do |
| --- | --- | --- |
| PositiveSSL / EssentialSSL (single domain) | No: only `coresync.me` and `www` | Use option A. Ask Namecheap for a refund, or keep the cert unused |
| Wildcard (`*.coresync.me`) | Yes | Option B |
| Multi-Domain with both names | Yes | Option B |

### Option A: the free built-in certificate (recommended)

The stack already contains Let's Encrypt. It is free, covers both names and renews by itself. You do nothing now: Step 6 runs one command to get it.

### Option B: install the Namecheap certificate

1. On the server, make a private key and a request (CSR). For a wildcard use `/CN=*.coresync.me`:

   ```sh
   mkdir -p ~/ssl && cd ~/ssl
   openssl req -new -newkey rsa:2048 -nodes -keyout site.key -out site.csr -subj "/CN=*.coresync.me"
   cat site.csr
   ```
2. In Namecheap, click **Activate** next to the certificate, paste the whole CSR text, and pick **CNAME DNS** as the way to prove the domain is yours. Namecheap can add that record itself because your DNS is at Namecheap.
3. When the email "certificate issued" arrives (minutes to a few hours), download the files. You get `coresync_me.crt` and `coresync_me.ca-bundle`; upload both to `~/ssl` on the server.
4. Join them into one file: `cat coresync_me.crt coresync_me.ca-bundle > site.crt`.
5. Install them after Step 6 has started the proxy (the commands are there).
6. Put the expiry date in your calendar: a bought certificate does **not** renew by itself. Repeat steps 1–5 before it ends.

## Step 4: Get the code and write the settings

The settings live in two files on the server, never in Git: `.env` (passwords and host names) and `secrets/app.env` (everything else). Make every random value with `openssl rand -hex 24`, one fresh value per line.

1. Get the code:

   ```sh
   cd /opt && git clone <your repo URL> coresync && cd coresync
   mkdir -m 700 secrets
   ```
2. Create `/opt/coresync/.env` (`nano .env`), then `chmod 600 .env`:

   ```sh
   IMAGE_TAG=beta1
   APP_HOST=coresync.me
   API_HOST=api.coresync.me
   PROXY_PORT=443
   PROXY_HTTP_PORT=80
   CERTBOT_EMAIL=support@coresync.me
   SECRET_KEY=<openssl rand -base64 48>
   MONGO_ROOT_PASSWORD=<random>
   MONGO_APP_PASSWORD=<random>
   REDIS_PASSWORD=<random>
   METRICS_TOKEN=<random>
   GOOGLE_CLIENT_ID=<from Step 5>
   ERROR_ALERT_EMAIL=support@coresync.me
   # mail goes out through Namecheap Private Email
   APP_SMTP_HOST=mail.privateemail.com
   APP_SMTP_PORT=587
   APP_SMTP_SECURITY=starttls
   ```
3. Create `secrets/app.env`, then `chmod 600 secrets/app.env`:

   ```sh
   # keys: each one different; keep a copy with your backups, data is unreadable without them
   MFA_ENCRYPTION_KEY=<openssl rand -base64 48>
   CHAT_ENCRYPTION_KEY=<openssl rand -base64 48>
   WEBHOOK_ENCRYPTION_KEY=<openssl rand -base64 48>
   COOKIE_DOMAIN=.coresync.me
   APP_VERSION=beta1

   # beta switches
   BILLING_ENABLED=false
   SIGNUP_INVITE_CODES=FAMILY:20

   # email
   EMAIL_FROM=CoreSync <no-reply@coresync.me>
   SMTP_USERNAME=no-reply@coresync.me
   SMTP_PASSWORD=<no-reply mailbox password>
   SUPPORT_EMAIL=support@coresync.me
   BOUNCE_IMAP_HOST=mail.privateemail.com
   BOUNCE_IMAP_PORT=993
   BOUNCE_IMAP_USER=bounce@coresync.me
   BOUNCE_IMAP_PASSWORD=<bounce mailbox password>
   BOUNCE_IMAP_SSL=true
   SUPPORT_IMAP_HOST=mail.privateemail.com
   SUPPORT_IMAP_PORT=993
   SUPPORT_IMAP_USER=support@coresync.me
   SUPPORT_IMAP_PASSWORD=<support mailbox password>
   SUPPORT_IMAP_SSL=true
   SUPPORT_AUTHSERV_ID=<see below>
   ```

**Billing off** means no Stripe keys anywhere: leave all `STRIPE_*` lines out.

**SUPPORT_AUTHSERV_ID:** send an email to support@coresync.me from Gmail, open it in Private Email webmail, choose "view source", and copy the first word after `Authentication-Results:` (a host name). Left empty, the app still works, but support tickets are not linked to accounts.

**Invite codes:** `FAMILY:20` means code FAMILY admits 20 people. Add more with commas: `FAMILY:20,FRIENDS:50`.

## Step 5: Turn on Google sign-in and check the features

Do this before Step 6: the Google client ID is built into the web app.

### Sign in with Google

1. Open [Google Cloud Console](https://console.cloud.google.com/), create a project "CoreSync".
2. **APIs & Services › OAuth consent screen**: app name CoreSync, support email support@coresync.me, authorised domain `coresync.me`, user type External. Publish it (status "In production"), or only test users can sign in.
3. **APIs & Services › Credentials › Create credentials › OAuth client ID**, type **Web application**. Under **Authorised JavaScript origins** add `https://coresync.me`.
4. Copy the **Client ID** (it ends in `.apps.googleusercontent.com`) into `GOOGLE_CLIENT_ID` in `.env`.

Google sign-up also asks for the invite code, like email sign-up.

### What else is on

| Feature | State in this beta | How |
| --- | --- | --- |
| Community (Discover, invites, contacts, chat) | On for everyone | The `social` flag, switched on in Step 6 |
| Sign in with Google | On | `GOOGLE_CLIENT_ID` |
| Passkeys and two-factor login | On | Nothing to set; they use coresync.me |
| AI coach | On (built-in rules, no paid AI service) | Default |
| Live updates, map, report history | On | Default flags |
| Photo and file storage | On, stored in the database | Default (`STORAGE_BACKEND=gridfs`) |
| Billing and paid plans | Off ("Coming soon!") | `BILLING_ENABLED=false` |

Note: `docs/beta.md` planned Community to stay off in wave 1 until the privacy assessment (DPIA) is signed, because matching uses people's values. Turning it on now changes that decision: update `docs/beta.md` and the beta terms to match.

## Step 6: Start everything

Run all commands in `/opt/coresync`. First save a shortcut, so the long Docker command fits on one line (run this again in every new SSH session):

```sh
C="docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile proxy --profile web"
```

1. Build the images (10–20 minutes the first time):

   ```sh
   $C build
   ```
2. Start the database, create its tables, then start the rest:

   ```sh
   $C up -d --wait mongo redis
   $C run --rm migrate              # ends with "Applied N migration(s)"
   $C up -d --wait --no-build
   ```
3. Install the certificate.
   - **Option A (free, built-in):**

     ```sh
     $C run --rm certbot issue
     $C exec proxy nginx -s reload
     ```
   - **Option B (Namecheap file from Step 3):**

     ```sh
     docker run --rm -v coresync_proxy-certs:/certs -v ~/ssl:/in alpine sh -c \
       'cp /in/site.crt /in/site.key /certs/ && chown 101:101 /certs/site.* && chmod 600 /certs/site.key'
     $C exec proxy nginx -s reload
     ```
4. Open https://coresync.me/?invite=FAMILY and sign up with your own email. Click the link in the confirmation email.
5. Make yourself admin (use the email you just signed up with):

   ```sh
   $C run --rm api python -m scripts.grant_role --email you@example.com --role admin --note "initial admin"
   ```
6. Turn on Community for everyone:

   ```sh
   mongo() { $C exec -T -e Q="$1" mongo sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin coresync --eval "$Q"'; }
   mongo 'db.flags.updateOne({_id:"social"},{$set:{enabled:true,rollout:100,"targeting.cohorts":[]}}); db.flag_settings.updateOne({_id:"global"},{$inc:{version:1}},{upsert:true})'
   ```

   Testers see it after their next page reload, or within 15 minutes. To turn it off again, run the same with `enabled:false`.

If something fails, see what a service says: `$C logs --tail 100 api` (or `proxy`, `worker`, `migrate`).

## Step 7: Check that it works

Tick each one before you send the first invite.

- [ ] `$C ps` shows every service as `running` or `healthy`
- [ ] https://api.coresync.me/health/ready answers `"status": "ok"`
- [ ] https://coresync.me opens with a padlock and no browser warning
- [ ] Sign-up without a code is refused; with `?invite=FAMILY` it works
- [ ] The confirmation email arrives in the inbox, not in spam (try a Gmail address)
- [ ] Sign in with Google works in a private browser window
- [ ] Today, Values, Goals and the AI coach work
- [ ] Discover and chat show up in the menu (Community is on)
- [ ] Plans page: paid plans say "Coming soon!", nothing can be bought
- [ ] Send feedback from the profile menu; a reply to support@ becomes a ticket
- [ ] Live updates stay connected: `PROD=1 IDLE_SECONDS=330 scripts/proxy_idle_check.sh`

Then send the welcome email from `docs/beta.md` with the link `https://coresync.me/?invite=FAMILY`.

## Step 8: Keeping it running

**Release a new version:**

```sh
cd /opt/coresync && git pull
export IMAGE_TAG=$(git rev-parse --short HEAD)
$C build
$C run --rm migrate
$C up -d --wait --no-build
scripts/prune_images.sh          # removes old images so the disk doesn't fill up
```

To go back, start the previous tag: `IMAGE_TAG=<old tag> $C up -d --wait --no-build`. Details: `docs/runbooks/deploy-rollback.md`.

**Every day, automatically** (one-time setup):

- [ ] Turn on your provider's daily server backup (Hetzner "Backups", DigitalOcean "Backups"). This is your simplest safety net.
- [ ] Add a nightly encrypted database backup to off-site storage: `docs/runbooks/backup-restore.md`. Test one restore.
- [ ] Add a daily cron job for `scripts/prune_images.sh` and `scripts/prune_container_logs.sh` (`crontab -e`).
- [ ] Add a free outside uptime check (e.g. UptimeRobot) on `https://api.coresync.me/health/ready` and `https://coresync.me`.
- [ ] Option B certificate only: a calendar reminder 30 days before it expires.

**Every working day:** read support@ and the tickets, and answer within 2 working days (`docs/beta.md`).

**Later, optional:** dashboards and alerts (`--profile monitoring`, see `docs/runbooks/production-host.md`), and the next invite waves (add a code to `SIGNUP_INVITE_CODES`, then `$C up -d api`).
