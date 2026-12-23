# Sign-in and account security

| Topic | Files |
|-------|-------|
| Login, Google sign-in, logout | [`auth_controller.py`](auth_controller.py) |
| Access tokens (short-lived JWTs) | [`tokens.py`](tokens.py) |
| Browser sessions (httpOnly refresh cookie) | [`sessions.py`](sessions.py) |
| Tokens for native apps | [`token_endpoint.py`](token_endpoint.py) |
| Two-step verification, recovery codes | [`mfa.py`](mfa.py), [`totp.py`](totp.py) |
| Passkeys | [`passkeys.py`](passkeys.py) |
| Confirming it's you before a sensitive change | [`reauth.py`](reauth.py) |
| Password change, list of sessions | [`account.py`](account.py) |
| Email verification, password reset, email change | [`verification.py`](verification.py), [`password_reset.py`](password_reset.py), [`email_change.py`](email_change.py), [`email_tokens.py`](email_tokens.py) |
| Alerts about new devices and changed factors | [`security_alerts.py`](security_alerts.py) |
| Consents | [`consents.py`](consents.py) (append-only history) |
| Invite codes for the private beta | [`beta_invites.py`](beta_invites.py) |

Rules to keep: only hashes of tokens are stored, every sensitive endpoint uses the recent-login check from
[`backend/src/decorator/`](../decorator/README.md), and security events are logged without personal data. Background:
[threat model](../../../docs/security/threat-model.md), [native-app sign-in](../../../docs/api/mobile-auth.md).
