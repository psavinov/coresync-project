"""HTTP endpoint of the exporter: `GET /metrics` (bearer token outside dev mode) and `GET /health/live`.

prometheus_client's own server has no authentication, so this is a small WSGI app on a threading wsgiref server
(no Flask, no access log: scrapes every 60 s would only add noise).
"""
import hmac
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server


def make_app(registry, token=""):
    from prometheus_client import make_wsgi_app
    metrics_app = make_wsgi_app(registry)
    expected = f"Bearer {token}".encode() if token else None

    def app(environ, start_response):
        path = environ.get("PATH_INFO", "")
        if path == "/health/live":
            start_response("200 OK", [("Content-Type", "text/plain")])
            return [b"ok\n"]
        if path != "/metrics":
            start_response("404 Not Found", [("Content-Type", "text/plain")])
            return [b"not found\n"]
        if expected is not None:
            given = environ.get("HTTP_AUTHORIZATION", "").encode()
            if not hmac.compare_digest(given, expected):
                start_response("401 Unauthorized", [("Content-Type", "text/plain"), ("WWW-Authenticate", "Bearer")])
                return [b"Unauthorized\n"]
        return metrics_app(environ, start_response)

    return app


class _Server(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class _QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):     # noqa: A002 (wsgiref's signature)
        pass


def serve(app, host, port):
    return make_server(host, port, app, server_class=_Server, handler_class=_QuietHandler)
