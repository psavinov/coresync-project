# Secret inventory (SR-17)

Values never recorded here. "Refused outside dev" = `config.py` stops the app when the committed/local value is used with `DEV_MODE=false`.

| Secret | Used by | Location (prod) | Committed default? | Refused outside dev | Rotation documented |
|---|---|---|---|---|---|
| `SECRET_KEY` (+ `_PREVIOUS`) | api, events, worker, scheduler | secret store | compose local value | ✅ (length, `LOCAL_DEV_SECRETS` – SF-024) | ✅ |
| `MFA_ENCRYPTION_KEY` (+ `_PREVIOUS`) | api | secret store | no | ✅ length/leaked/local | ✅ |
| `CHAT_ENCRYPTION_KEY` (+ `_PREVIOUS`) | api, worker | secret store | no | ✅ | ✅ |
| `WEBHOOK_ENCRYPTION_KEY` (+ `_PREVIOUS`) | api, worker | secret store | no | ✅ | ✅ (SF-025) |
| Mongo app / root passwords (`MONGO_URI`) | all app containers / admin | secret store | compose local values | ✅ (B-028) | ✅ (SF-025) |
| `REDIS_PASSWORD` (`REDIS_URL`) | all app containers | secret store | compose local value | ✅ (B-028) | ✅ (SF-025) |
| `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` | api, worker (s3) | secret store | compose local value | ✅ (SF-024) | ✅ |
| `SMTP_PASSWORD` | worker | secret store | no | n/a | ✅ |
| `BOUNCE_/SUPPORT_IMAP_PASSWORD` | worker | secret store | GreenMail test users (local profile) | n/a | ✅ |
| `METRICS_TOKEN` | api/events, Prometheus | secret store | no | ✅ required ≥ 16 | ✅ |
| `BACKUP_PASSPHRASE` | backup/restore scripts | secret store | no | n/a | ✅ |
| `GRAFANA_ADMIN_PASSWORD` | Grafana | secret store | `admin` (local) | n/a (not app config) | ✅ |
| Umami DB / app secret, Metabase Mongo reader | analytics profile | secret store | compose local values | n/a | ❌ (optional tools; SF-025 note) |
| `FACEBOOK_APP_SECRET` | dormant login | secret store | no | n/a | ✅ |
| DKIM private key | postfix | volume 0600 | generated on first start, never committed | n/a | new selector |
| Google client id, reCAPTCHA site key | SPA | build arg | public by design | n/a | — |

**Images and bundle:** `backend/.dockerignore` and `frontend/coresync/.dockerignore` exclude `.env*`; the runtime SPA image holds only the build output (public `REACT_APP_*`/`VITE_*` values); API image has no `.env`. gitleaks over full history: 0 (SR-03).
