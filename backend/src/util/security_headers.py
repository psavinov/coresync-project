"""Browser security headers for every API response (plans/11 I-13.01, FE-17).

The API only serves JSON, so it can use a very strict policy: no content may be
loaded, framed or embedded. The SPA's own CSP lives in the frontend nginx config
(I-13.02). HSTS is only sent over HTTPS (behind a proxy this needs TRUST_PROXY so
the forwarded scheme is honoured) and never in dev mode.
"""
from flask import request

STATIC_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=(), payment=(), usb=()",  # B-031: no retired features (browsers warn)
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-site",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
    "X-Frame-Options": "DENY",
}
HSTS_VALUE = "max-age=31536000; includeSubDomains"


def init_security_headers(app):
    @app.after_request
    def add_security_headers(response):
        for name, value in STATIC_HEADERS.items():
            response.headers.setdefault(name, value)
        # B-021/ASVS V14.3.2: API data is personal; browsers and proxies must not store it unless a route says
        # otherwise (suggestions: public catalogue; SSE: no-cache; static files: Flask's own caching headers).
        response.headers.setdefault("Cache-Control", "no-store")
        if request.is_secure and not app.config.get("dev_mode"):
            response.headers.setdefault("Strict-Transport-Security", HSTS_VALUE)
        return response
