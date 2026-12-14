"""A thin Stripe REST client (plan 10): form-encoded requests with `requests`, no SDK.

* `call(method, path, params, idempotency_key=…)` → the decoded JSON object; `StripeError` on a non-2xx answer or a
  network failure (`code`, `status`, `message` from Stripe's `error` object).
* `list_all(path, params)` follows `has_more` / `starting_after` pagination.
* `verify_signature(payload, header, secret)` checks a `Stripe-Signature` header (HMAC-SHA256 over `t.payload`,
  timestamp within the tolerance), as Stripe's libraries do.

The key, webhook secret and pinned API version come from the Flask config (STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET,
STRIPE_API_VERSION); `configured()` says whether billing can talk to Stripe at all.
"""
import hashlib
import hmac
import time

import requests

API_BASE = "https://api.stripe.com"
# The sandbox's version when billing was built; every request pins it so payload shapes don't change underneath us.
DEFAULT_API_VERSION = "2026-11-18.endive"
TIMEOUT_SECONDS = 20
SIGNATURE_TOLERANCE_SECONDS = 300


class StripeError(RuntimeError):
    def __init__(self, message, status=None, code=None):
        super().__init__(message)
        self.status, self.code = status, code


class SignatureError(ValueError):
    pass


def _config():
    from flask import current_app
    return current_app.config


def configured(config=None):
    config = config or _config()
    return bool(config.get("stripe_secret_key") or config.get("stripe_via_cli"))


def encode(params, prefix=None, out=None):
    """Stripe's form encoding: nested dicts as a[b]=…, lists as a[0]=…, booleans as true/false, None skipped."""
    out = [] if out is None else out
    items = params.items() if isinstance(params, dict) else enumerate(params)
    for key, value in items:
        name = f"{prefix}[{key}]" if prefix is not None else str(key)
        if value is None:
            continue
        if isinstance(value, (dict, list, tuple)):
            encode(value, name, out)
        elif isinstance(value, bool):
            out.append((name, "true" if value else "false"))
        else:
            out.append((name, str(value)))
    return out


def cli_call(method, path, params=None, *, idempotency_key=None, config=None, session=None):
    """The same request through the logged-in Stripe CLI (`stripe login`): local tools without a secret key."""
    import json
    import subprocess
    args = ["stripe", method.lower(), path, "--stripe-version",
            (config or {}).get("stripe_api_version") or DEFAULT_API_VERSION]
    for name, value in encode(params or {}):
        args += ["-d", f"{name}={value}"]
    if idempotency_key:
        args += ["-i", idempotency_key]
    if method.upper() == "DELETE":
        args.append("--confirm")
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    try:
        body = json.loads(result.stdout or "{}")
    except ValueError as exc:
        raise StripeError(f"Stripe CLI: {(result.stderr or result.stdout).strip()[:300]}", code="cli") from exc
    if "error" in body:
        err = body["error"] or {}
        raise StripeError(err.get("message") or "Stripe CLI error", code=err.get("code") or err.get("type"),
                          status=404 if err.get("code") == "resource_missing" else 400)
    return body


def call(method, path, params=None, *, idempotency_key=None, config=None, session=None):
    config = config or _config()
    if config.get("stripe_via_cli"):
        return cli_call(method, path, params, idempotency_key=idempotency_key, config=config)
    key = config.get("stripe_secret_key")
    if not key:
        raise StripeError("Stripe isn't configured (STRIPE_SECRET_KEY).", code="not_configured")
    headers = {"Authorization": f"Bearer {key}",
               "Stripe-Version": config.get("stripe_api_version") or DEFAULT_API_VERSION}
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    data = encode(params or {})
    http = session or requests
    try:
        if method.upper() in ("GET", "DELETE"):
            response = http.request(method.upper(), API_BASE + path, params=data, headers=headers,
                                    timeout=TIMEOUT_SECONDS)
        else:
            response = http.request(method.upper(), API_BASE + path, data=data, headers=headers,
                                    timeout=TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise StripeError(f"Stripe request failed: {exc.__class__.__name__}", code="network") from exc
    try:
        body = response.json()
    except ValueError:
        body = {}
    if response.status_code >= 300:
        err = body.get("error") or {}
        raise StripeError(err.get("message") or f"Stripe answered {response.status_code}",
                          status=response.status_code, code=err.get("code") or err.get("type"))
    return body


def list_all(path, params=None, *, config=None, limit=100):
    """Every object of a list endpoint (auto-pagination)."""
    params = dict(params or {}, limit=limit)
    while True:
        page = call("GET", path, params, config=config)
        data = page.get("data") or []
        yield from data
        if not page.get("has_more") or not data:
            return
        params["starting_after"] = data[-1]["id"]


def webhook_secret(config):
    """STRIPE_WEBHOOK_SECRET, else the one `stripe listen` wrote to STRIPE_WEBHOOK_SECRET_FILE (local compose)."""
    if config.get("stripe_webhook_secret"):
        return config["stripe_webhook_secret"]
    path = config.get("stripe_webhook_secret_file")
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def verify_signature(payload, header, secret, *, tolerance=SIGNATURE_TOLERANCE_SECONDS, now=None):
    """Raise SignatureError unless `header` (Stripe-Signature) signs the raw `payload` bytes with `secret`."""
    if not secret:
        raise SignatureError("no webhook secret configured")
    if not header:
        raise SignatureError("missing Stripe-Signature header")
    timestamp, signatures = None, []
    for part in header.split(","):
        name, _, value = part.strip().partition("=")
        if name == "t":
            timestamp = value
        elif name == "v1":
            signatures.append(value)
    if not timestamp or not timestamp.isdigit() or not signatures:
        raise SignatureError("malformed Stripe-Signature header")
    signed = f"{timestamp}.".encode() + (payload if isinstance(payload, bytes) else payload.encode())
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, candidate) for candidate in signatures):
        raise SignatureError("signature mismatch")
    if abs((now if now is not None else time.time()) - int(timestamp)) > tolerance:
        raise SignatureError("timestamp outside the tolerance")


def sign(payload, secret, timestamp=None):
    """A valid Stripe-Signature header for `payload` (tests and local tools)."""
    timestamp = int(timestamp if timestamp is not None else time.time())
    body = payload if isinstance(payload, bytes) else payload.encode()
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"
