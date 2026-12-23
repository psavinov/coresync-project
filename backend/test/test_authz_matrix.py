"""Authorization matrix over the whole router (SR-06): route × role → expected gate result.

Every endpoint is either listed in PUBLIC (with the reason it may answer without a bearer token) or must answer 401
to an anonymous caller, so a new route fails closed until someone classifies it. Staff routes are checked per role:
a plain user and a moderator are refused admin tools, a moderator passes the moderation gate, an admin passes both.
Object-level checks for `/users/<user_id>/…` live in test_asvs_gaps.py (path id ≠ token subject → 403).
"""
import pytest

from conftest import APP, auth, insert_user, make_admin

# endpoint → why it answers without a bearer token
PUBLIC = {
    "static": "static files",
    "ping": "liveness",
    "health.live": "liveness probe",
    "health.ready": "readiness probe",
    "user.signup_options": "sign-up form: invite code needed (BR-19)",
    "health.version": "running build, for testers' reports and deploy checks (BR-04)",
    "events.events_health": "events liveness",
    "app_config.app_config": "public client config",
    "devices.push_config": "I-11.15: whether Web Push is on, and its public key",
    "api_docs.docs": "API docs, on only when api_docs is enabled",
    "api_docs.openapi": "API schema, on only when api_docs is enabled",
    "auth.bot_challenge": "ALTCHA challenge before sign-up/login",
    "auth.login": "login",
    "auth.google": "login",
    "auth.refresh": "refresh cookie + Origin/custom-header check",
    "auth.logout": "refresh cookie + Origin/custom-header check",
    "auth_token.token": "native token endpoint (refresh token in body)",
    "auth_token.revoke": "native token revocation (refresh token in body)",
    "mfa.complete_login": "second step of login (MFA challenge token in body)",
    "passkeys.authentication_options": "passkey login",
    "passkeys.login": "passkey login",
    "password_reset.forgot_password": "password recovery",
    "password_reset.reset_password": "password recovery (one-time token in body)",
    "password_reset.check_reset_link": "password recovery: read-only check of the one-time token in body (B-063)",
    "verification.verify_email": "one-time token in body",
    "email_change.confirm_email_change": "one-time token in body",
    "email_change.cancel_email_change_by_link": "one-time token in body",
    "user.create_user": "sign-up",
    "unsubscribe.confirm_page": "signed token in URL",
    "unsubscribe.one_click": "signed token in URL (RFC 8058)",
    "calendar_feed.feed": "feed token in URL",
    "avatars.get_avatar": "signed token in URL",
    "storage.get_object": "signed token in URL",
    "storage.put_object": "signed token in URL",
    "data_import.import_template": "static CSV template",
    "suggestions.list_values": "public value catalogue",
    "suggestions.get_value": "public value catalogue",
    "errors.report_client_error": "client error beacon (rate-limited, scrubbed)",
    "csp_reports.receive_csp_report": "CSP report beacon (rate-limited)",
    "telemetry.receive_vitals": "web vitals beacon (OB-22: closed-list schema, rate-limited, no cookie or user read)",
    "analytics.post_events": "consented analytics beacon (rate-limited)",
    "billing.list_plans": "public plan list for the pricing page (plan 10)",
    "billing.stripe_webhook": "Stripe webhook: Stripe-Signature HMAC with STRIPE_WEBHOOK_SECRET (plan 10)",
}

ADMIN_FEATURE = "admin.access"
MODERATION_ENDPOINTS = {"social_moderation.list_reports", "social_moderation.get_report",
                        "social_moderation.update_report", "social_moderation.sanction_user"}


def _requests(predicate=lambda rule: True):
    """(endpoint, method, path) per rule, placeholders filled, under the versioned path where both exist."""
    seen = set()
    for rule in APP.url_map.iter_rules():
        if not predicate(rule):
            continue
        path = rule.rule
        for arg in rule.arguments:
            path = path.replace(f"<path:{arg}>", "x1").replace(f"<int:{arg}>", "1").replace(f"<{arg}>", "x1")
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            key = (rule.endpoint, method)
            if key in seen:
                continue
            seen.add(key)
            yield rule.endpoint, method, path


def _staff(rule):
    return "/admin/" in rule.rule


def test_public_list_has_no_stale_entries():
    endpoints = {rule.endpoint for rule in APP.url_map.iter_rules()}
    assert not set(PUBLIC) - endpoints


def test_every_route_outside_the_public_list_needs_a_token(client):
    open_routes = []
    for endpoint, method, path in _requests(lambda rule: rule.endpoint not in PUBLIC):
        status = client.open(path, method=method, json={}).status_code
        if status != 401:
            open_routes.append(f"{endpoint} {method} {path} → {status}")
    assert not open_routes, "classify the route in PUBLIC (with a reason) or protect it"


def test_an_invalid_token_is_refused_like_none(client):
    bad = {"Authorization": "Bearer not-a-jwt"}
    accepted = []
    for endpoint, method, path in _requests(lambda rule: rule.endpoint not in PUBLIC):
        status = client.open(path, method=method, json={}, headers=bad).status_code
        if status != 401:
            accepted.append(f"{endpoint} {method} {path} → {status}")
    assert not accepted


def _gate(client, headers):
    """endpoint → status for every staff route; 401/403 = refused at the gate, anything else = past it."""
    return {endpoint: client.open(path, method=method, json={}, headers=headers).status_code
            for endpoint, method, path in _requests(_staff)}


def test_a_plain_user_is_refused_every_staff_route(client, db):
    insert_user(db, user_id="plain", email="plain@example.com", email_verified=True, mfa={"enabled": True})
    passed = {e: s for e, s in _gate(client, auth("plain", mfa=True)).items() if s != 403}
    assert not passed


@pytest.fixture
def moderator(db):
    from rbac.assignments import grant
    insert_user(db, user_id="mod", email="mod@example.com", email_verified=True, mfa={"enabled": True})
    grant(db, "mod", "moderator", granted_by="test")
    return auth("mod", mfa=True)


def test_a_moderator_reaches_moderation_tools_only(client, moderator):
    statuses = _gate(client, moderator)
    refused_moderation = {e: s for e, s in statuses.items() if e in MODERATION_ENDPOINTS and s in (401, 403)}
    reached_admin = {e: s for e, s in statuses.items() if e not in MODERATION_ENDPOINTS and s != 403}
    assert not refused_moderation
    assert not reached_admin


def test_an_admin_passes_every_staff_gate(client, db):
    statuses = _gate(client, make_admin(db))
    assert not {e: s for e, s in statuses.items() if s in (401, 403)}


def test_staff_need_a_second_factor_session_on_every_staff_route(client, db):
    make_admin(db)
    password_only = auth("admin")                 # token without the `mfa` claim
    assert set(_gate(client, password_only).values()) == {401}


def test_staff_need_a_recent_login_on_every_staff_route(client, db):
    make_admin(db)
    stale = auth("admin", mfa=True, auth_time=0)
    assert set(_gate(client, stale).values()) == {401}
