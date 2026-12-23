"""Application configuration (BE-22).

Non-secret defaults live in `config.json` (committed). Secrets come from the
environment, optionally pre-loaded from a git-ignored `backend/.env` file.
Environment variables always win over both files.
"""
import json
import logging
import os
import secrets
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

log = logging.getLogger(__name__)

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SRC_DIR)
DEFAULTS_FILE = os.path.join(SRC_DIR, "config.json")
DEFAULT_ENV_FILE = os.path.join(BACKEND_DIR, ".env")

# app.config key -> environment variable
ENV_VARS = {
    "mongo_uri": "MONGO_URI",
    "database_name": "DATABASE_NAME",
    "dev_mode": "DEV_MODE",
    "debug": "FLASK_DEBUG",
    "secret_key": "SECRET_KEY",
    "secret_key_previous": "SECRET_KEY_PREVIOUS",   # I-13.18: still accepted while rotating
    "mfa_encryption_key": "MFA_ENCRYPTION_KEY",                  # I-13.04: encrypts TOTP secrets
    "mfa_encryption_key_previous": "MFA_ENCRYPTION_KEY_PREVIOUS",  # still decrypts while rotating
    "legacy_api_paths": "LEGACY_API_PATHS",                      # I-15.01: alias | redirect | off
    "legacy_api_sunset": "LEGACY_API_SUNSET",                    # I-15.01: Sunset header date of the old paths
    "chat_encryption_key": "CHAT_ENCRYPTION_KEY",                # I-13.19: wraps chat message data keys
    "chat_encryption_key_previous": "CHAT_ENCRYPTION_KEY_PREVIOUS",  # still decrypts while rotating
    "altcha_max_number": "ALTCHA_MAX_NUMBER",
    "google_client_id": "GOOGLE_CLIENT_ID",
    "cors_origins": "CORS_ORIGINS",
    "token_endpoint_origins": "TOKEN_ENDPOINT_ORIGINS",   # I-15.09: web views allowed on /auth/token
    # I-15.11: GET /api/v1/app-config for the native apps (versions like 1.4.0; hints = comma-separated keys)
    "app_min_version_ios": "APP_MIN_VERSION_IOS",
    "app_min_version_android": "APP_MIN_VERSION_ANDROID",
    "app_latest_version_ios": "APP_LATEST_VERSION_IOS",
    "app_latest_version_android": "APP_LATEST_VERSION_ANDROID",
    "app_store_url_ios": "APP_STORE_URL_IOS",
    "app_store_url_android": "APP_STORE_URL_ANDROID",
    "app_feature_hints": "APP_FEATURE_HINTS",
    "app_maintenance_message": "APP_MAINTENANCE_MESSAGE",
    "webhooks_allow_http": "WEBHOOKS_ALLOW_HTTP",         # I-15.13: local development only
    "vapid_private_key": "VAPID_PRIVATE_KEY",         # I-11.15: Web Push; unset = off (`python -m scripts.vapid_keys`)
    "vapid_subject": "VAPID_SUBJECT",                 # mailto: or https: contact for the push services; default SUPPORT_EMAIL
    "webhook_encryption_key": "WEBHOOK_ENCRYPTION_KEY",   # I-15.13: seals signing secrets (default: SECRET_KEY)
    "webhook_encryption_key_previous": "WEBHOOK_ENCRYPTION_KEY_PREVIOUS",   # SF-025: still decrypts while rotating
    "ai_provider": "AI_PROVIDER",                         # I-16.01: rules (default, in-house engine)
    "ai_disabled": "AI_DISABLED",                         # I-16.04: 1 = AI kill switch without a DB write
    "signup_invite_codes": "SIGNUP_INVITE_CODES",         # BR-19: "CODE:LIMIT,…" = invite-only sign-up (beta)
    "trust_proxy": "TRUST_PROXY",
    "RATELIMIT_ENABLED": "RATELIMIT_ENABLED",
    "default_timezone": "DEFAULT_TIMEZONE",
    "session_max_age_hours": "SESSION_MAX_AGE_HOURS",
    "session_short_max_age_hours": "SESSION_SHORT_MAX_AGE_HOURS",   # I-05.22: "remember me" unticked
    "mongo_timeout_ms": "MONGO_TIMEOUT_MS",
    "mongo_socket_timeout_ms": "MONGO_SOCKET_TIMEOUT_MS",   # BR-02: per operation; default 60000
    "cookie_secure": "COOKIE_SECURE",
    "cookie_samesite": "COOKIE_SAMESITE",
    "cookie_domain": "COOKIE_DOMAIN",
    "access_token_minutes": "ACCESS_TOKEN_MINUTES",
    "redis_url": "REDIS_URL",
    "events_in_api": "EVENTS_IN_API",   # I-08.08: serve /events/* from the API process (no events service)
    "sse_heartbeat_seconds": "SSE_HEARTBEAT_SECONDS",
    "sse_max_streams_per_ip": "SSE_MAX_STREAMS_PER_IP",   # default 50 per process; raised for load tests (I-08.20)
    "log_format": "LOG_FORMAT",
    "password_min_score": "PASSWORD_MIN_SCORE",
    "email_backend": "EMAIL_BACKEND",
    "app_base_url": "APP_BASE_URL",
    "api_base_url": "API_BASE_URL",
    "bounce_domain": "BOUNCE_DOMAIN",
    "bounce_imap_host": "BOUNCE_IMAP_HOST",
    "bounce_imap_port": "BOUNCE_IMAP_PORT",
    "bounce_imap_user": "BOUNCE_IMAP_USER",
    "bounce_imap_password": "BOUNCE_IMAP_PASSWORD",
    "bounce_imap_ssl": "BOUNCE_IMAP_SSL",
    "support_imap_host": "SUPPORT_IMAP_HOST",     # I-11.13: support@ mailbox → tickets
    "support_imap_port": "SUPPORT_IMAP_PORT",
    "social_auto_suspend_reports": "SOCIAL_AUTO_SUSPEND_REPORTS",
    "support_imap_user": "SUPPORT_IMAP_USER",
    "support_imap_password": "SUPPORT_IMAP_PASSWORD",
    "support_imap_ssl": "SUPPORT_IMAP_SSL",
    "support_authserv_id": "SUPPORT_AUTHSERV_ID",   # SF-019: our MTA's Authentication-Results id (unset = no mail verified)
    "email_from": "EMAIL_FROM",
    "smtp_host": "SMTP_HOST",
    "smtp_port": "SMTP_PORT",
    "smtp_username": "SMTP_USERNAME",
    "smtp_password": "SMTP_PASSWORD",
    "smtp_security": "SMTP_SECURITY",
    "error_alert_email": "ERROR_ALERT_EMAIL",
    "storage_backend": "STORAGE_BACKEND",     # I-05.11: gridfs (default) | s3
    "storage_bucket": "STORAGE_BUCKET",
    "storage_endpoint": "STORAGE_ENDPOINT",   # S3 API address the server uses (empty = AWS)
    "storage_public_endpoint": "STORAGE_PUBLIC_ENDPOINT",   # address in presigned URLs (what browsers reach)
    "storage_region": "STORAGE_REGION",
    "storage_access_key": "STORAGE_ACCESS_KEY",
    "storage_secret_key": "STORAGE_SECRET_KEY",
    "storage_create_bucket": "STORAGE_CREATE_BUCKET",
    "webauthn_rp_id": "WEBAUTHN_RP_ID",       # I-13.20: passkeys; default the host of APP_BASE_URL
    "webauthn_origins": "WEBAUTHN_ORIGINS",   # comma-separated SPA origins; default APP_BASE_URL
    "support_email": "SUPPORT_EMAIL",         # I-14.11: Reply-To of support replies (default support@<EMAIL_FROM domain>)
    "sourcemap_dir": "SOURCEMAP_DIR",
    "admin_ip_allowlist": "ADMIN_IP_ALLOWLIST",   # I-07.09: optional IPs/CIDRs allowed to call /api/v1/admin/*
    "app_version": "APP_VERSION",
    "analytics_salt_rotation_days": "ANALYTICS_SALT_ROTATION_DAYS",
    "consent_versions": "CONSENT_VERSIONS",
    "metrics_enabled": "METRICS_ENABLED",     # I-12.13: GET /metrics (Prometheus)
    "metrics_token": "METRICS_TOKEN",         # bearer token for /metrics; required outside dev mode
    "api_docs": "API_DOCS",                   # I-15.02: Redoc page + staff spec (dev/staging only); default = dev mode
    # Plan 10 (billing): Stripe secret key (sk_test_… / rk_… locally), webhook signing secret (whsec_…), pinned API
    # version. Billing endpoints answer 503 BILLING_UNAVAILABLE while the key is unset.
    "stripe_secret_key": "STRIPE_SECRET_KEY",
    # Selling paid plans at all (beta: off, the default). Off: prices still listed, checkout and the customer portal
    # answer 503 BILLING_DISABLED, the SPA hides every upgrade button and shows "Coming soon!".
    "billing_enabled": "BILLING_ENABLED",
    "stripe_webhook_secret": "STRIPE_WEBHOOK_SECRET",
    # Local docker compose: the stripe-listen service writes its signing secret here (used when the variable above
    # is unset), so a sandbox key is all .env needs.
    "stripe_webhook_secret_file": "STRIPE_WEBHOOK_SECRET_FILE",
    "stripe_api_version": "STRIPE_API_VERSION",
}
BOOL_KEYS = {"webhooks_allow_http", "dev_mode", "debug", "trust_proxy", "RATELIMIT_ENABLED", "cookie_secure", "bounce_imap_ssl", "support_imap_ssl", "storage_create_bucket",
             "events_in_api", "metrics_enabled", "api_docs", "billing_enabled"}
SAMESITE_VALUES = {"Lax", "Strict", "None"}
MIN_SECRET_KEY_LENGTH = 32
# Values that were committed to the repository and must never be accepted again.
LEAKED_SECRETS = {"1234567890", "REMOVED"}
# B-028: the local-only data-store passwords committed in docker-compose.yml.
LOCAL_STORE_PASSWORDS = ("local-mongo-app-change-me", "local-mongo-root-change-me", "local-redis-change-me")
# SF-024: the other local-only defaults committed in docker-compose.yml (SECRET_KEY, S3 secret); refused outside dev.
LOCAL_DEV_SECRETS = ("local-dev-secret-key-change-me-0123456789abcdef", "local-s3-secret-change-me")
LOCAL_DEV_SECRET_KEYS = ("secret_key", "secret_key_previous", "mfa_encryption_key", "mfa_encryption_key_previous",
                         "chat_encryption_key", "chat_encryption_key_previous", "webhook_encryption_key",
                         "webhook_encryption_key_previous", "storage_secret_key")


class ConfigError(RuntimeError):
    pass


def _parse_bool(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value):
    """CORS allow-list from a list or comma-separated string; "*" means any origin (BE-20)."""
    if isinstance(value, str):
        value = [part.strip() for part in value.split(",")]
    origins = [o for o in (value or []) if o]
    return "*" if "*" in origins or not origins else origins


def load_env_file(path):
    """Minimal KEY=VALUE loader; existing environment variables are never overridden."""
    if not path or not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip().removeprefix("export ").strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


def load_config(environ=None, env_file=None):
    if environ is None:
        load_env_file(os.environ.get("CORESYNC_ENV_FILE", DEFAULT_ENV_FILE) if env_file is None else env_file)
        environ = os.environ

    config = {"dev_mode": False, "debug": False, "trust_proxy": False, "RATELIMIT_ENABLED": True}
    if os.path.isfile(DEFAULTS_FILE):
        with open(DEFAULTS_FILE, encoding="utf-8") as fh:
            config.update(json.load(fh))

    for key, var in ENV_VARS.items():
        if environ.get(var) not in (None, ""):
            config[key] = environ[var]

    # Refresh cookie is Secure unless explicitly disabled; dev over plain http needs it off.
    config.setdefault("cookie_secure", not _parse_bool(config.get("dev_mode", False)))
    config.setdefault("api_docs", _parse_bool(config.get("dev_mode", False)))
    for key in BOOL_KEYS:
        config[key] = _parse_bool(config.get(key, False))
    config["cookie_samesite"] = str(config.get("cookie_samesite") or "Lax").capitalize()
    config["cors_origins"] = _parse_origins(config.get("cors_origins"))
    if config.get("token_endpoint_origins"):
        raw = config["token_endpoint_origins"]
        config["token_endpoint_origins"] = [o.strip() for o in (raw.split(",") if isinstance(raw, str) else raw) if o.strip()]

    _validate(config)
    return config


def _validate_app_versions(config):
    """I-15.11: app versions must parse, and the minimum can't be above the latest."""
    from packaging.version import InvalidVersion, Version
    for platform in ("ios", "android"):
        parsed = {}
        for kind in ("min", "latest"):
            raw = config.get(f"app_{kind}_version_{platform}")
            if raw in (None, ""):
                continue
            try:
                parsed[kind] = Version(str(raw))
            except InvalidVersion:
                raise ConfigError(f"APP_{kind.upper()}_VERSION_{platform.upper()} is not a version: {raw!r}")
        if len(parsed) == 2 and parsed["min"] > parsed["latest"]:
            raise ConfigError(f"APP_MIN_VERSION_{platform.upper()} is above APP_LATEST_VERSION_{platform.upper()}.")


def _validate_vapid(config):
    """I-11.15: a broken Web Push key stops the start, not the first reminder."""
    if config.get("vapid_private_key"):
        from web_push.crypto import load_private_key
        try:
            load_private_key(config["vapid_private_key"])
        except ValueError:
            raise ConfigError("VAPID_PRIVATE_KEY must be what `python -m scripts.vapid_keys` prints.")
    if config.get("vapid_subject") and not str(config["vapid_subject"]).startswith(("mailto:", "https://")):
        raise ConfigError("VAPID_SUBJECT must start with mailto: or https://.")


def _validate(config):
    _validate_app_versions(config)
    from auth.beta_invites import InviteCodesError, parse_codes
    try:
        parse_codes(config.get("signup_invite_codes"))
    except InviteCodesError as exc:
        raise ConfigError(str(exc))
    dev = config["dev_mode"]

    _validate_encryption_keys(config)
    _validate_vapid(config)
    if _parse_bool(config.get("webhooks_allow_http", False)) and not dev:
        raise ConfigError("WEBHOOKS_ALLOW_HTTP is for local development only (DEV_MODE).")

    _validate_secret_key(config, dev)

    if config["metrics_enabled"] and not dev and len(config.get("metrics_token") or "") < 16:
        raise ConfigError("METRICS_ENABLED outside dev mode requires METRICS_TOKEN (>= 16 characters).")

    if config["debug"] and not dev:
        raise ConfigError("FLASK_DEBUG may only be enabled together with DEV_MODE.")

    _validate_cors_and_cookies(config, dev)
    _validate_data_stores(config, dev)
    _validate_storage(config)
    _validate_timezone(config)
    _validate_stripe(config, dev)


def _validate_stripe(config, dev):
    """Plan 10: a Stripe key looks like one; outside dev mode it needs the webhook secret, and a live key needs a
    non-dev deployment (a laptop never charges real cards)."""
    key = config.get("stripe_secret_key") or ""
    if not key:
        return
    if not key.startswith(("sk_", "rk_")):
        raise ConfigError("STRIPE_SECRET_KEY must be a Stripe secret (sk_…) or restricted (rk_…) key.")
    if not dev and not (config.get("stripe_webhook_secret") or "").startswith("whsec_"):
        raise ConfigError("STRIPE_SECRET_KEY outside dev mode requires STRIPE_WEBHOOK_SECRET (whsec_…).")
    if dev and key.startswith(("sk_live_", "rk_live_")):
        raise ConfigError("A live Stripe key isn't accepted in dev mode: use the sandbox's test key.")


def _validate_encryption_keys(config):
    for name in ("mfa_encryption_key", "mfa_encryption_key_previous", "chat_encryption_key", "chat_encryption_key_previous",
                 "webhook_encryption_key", "webhook_encryption_key_previous"):
        value = config.get(name)
        if value and (len(value) < MIN_SECRET_KEY_LENGTH or value in LEAKED_SECRETS):
            raise ConfigError(f"{name.upper()} must be at least {MIN_SECRET_KEY_LENGTH} characters and not a published value.")


def _validate_secret_key(config, dev):
    previous = config.get("secret_key_previous")
    if previous and (len(previous) < MIN_SECRET_KEY_LENGTH or previous in LEAKED_SECRETS):
        raise ConfigError(f"SECRET_KEY_PREVIOUS must be at least {MIN_SECRET_KEY_LENGTH} characters and not a published value.")
    if config.get("secret_key") in LEAKED_SECRETS:
        if not dev:
            raise ConfigError("secret_key uses a value that was committed to the repository; rotate it.")
        log.warning("secret_key uses a leaked value that was committed to the repository; rotate it.")

    secret_key = config.get("secret_key")
    if not secret_key:
        if not dev:
            raise ConfigError("SECRET_KEY is required (>= 32 random characters).")
        config["secret_key"] = secrets.token_urlsafe(48)
        log.warning("SECRET_KEY not set: using an ephemeral dev key; tokens will not survive a restart.")
    elif len(secret_key) < MIN_SECRET_KEY_LENGTH:
        if not dev:
            raise ConfigError(f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} characters.")
        log.warning("SECRET_KEY is shorter than %s characters.", MIN_SECRET_KEY_LENGTH)


def _validate_cors_and_cookies(config, dev):
    if config["cors_origins"] == "*":
        # Credentialed CORS (refresh cookie) must never be open to every origin.
        if not dev:
            raise ConfigError("CORS_ORIGINS must list the frontend origin(s) outside dev mode.")
        log.warning("CORS allows every origin (dev mode only).")

    if config["cookie_samesite"] not in SAMESITE_VALUES:
        raise ConfigError("COOKIE_SAMESITE must be Lax, Strict or None.")
    if config["cookie_samesite"] == "None" and not config["cookie_secure"]:
        raise ConfigError("COOKIE_SAMESITE=None requires COOKIE_SECURE=true.")
    if not config["cookie_secure"] and not dev:
        log.warning("COOKIE_SECURE is off outside dev mode; the refresh cookie can leak over plain HTTP.")


def _validate_storage(config):
    backend = (config.get("storage_backend") or "gridfs").lower()
    if backend not in ("gridfs", "s3"):
        raise ConfigError("STORAGE_BACKEND must be gridfs or s3.")
    if backend == "s3" and not config.get("storage_bucket"):
        raise ConfigError("STORAGE_BACKEND=s3 needs STORAGE_BUCKET.")


def _validate_timezone(config):
    try:
        ZoneInfo(config.setdefault("default_timezone", "UTC"))
    except (ZoneInfoNotFoundError, ValueError):
        raise ConfigError(f"Unknown DEFAULT_TIMEZONE {config['default_timezone']!r}.")


def _validate_data_stores(config, dev):
    """B-028 (ASVS V13.2.1–3): outside dev mode MongoDB/Redis must not use the committed local passwords; a URI
    without credentials only warns (a managed service may authenticate by other means, e.g. x509)."""
    if dev:
        return
    mongo_uri, redis_url = str(config.get("mongo_uri") or ""), str(config.get("redis_url") or "")
    if any(p in mongo_uri or p in redis_url for p in LOCAL_STORE_PASSWORDS):
        raise ConfigError("MONGO_URI / REDIS_URL use the local docker-compose password; set real credentials.")
    for name in LOCAL_DEV_SECRET_KEYS:
        if config.get(name) in LOCAL_DEV_SECRETS:
            raise ConfigError(f"{name.upper()} uses the local docker-compose value; set a real secret.")
    if "@" not in mongo_uri.split("//", 1)[-1].split("/", 1)[0] and "authMechanism=MONGODB-X509" not in mongo_uri:
        log.warning("MONGO_URI has no credentials outside dev mode; MongoDB should require authentication (B-028).")
    if redis_url and "@" not in redis_url:
        log.warning("REDIS_URL has no password outside dev mode; Redis should require authentication (B-028).")
