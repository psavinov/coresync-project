"""Count the metric series the app exports after one request to every route (OB-01, OB-03).

    cd backend/src && ../.venv/bin/python -m scripts.measure_series

Builds the API with metrics on (an in-memory MongoDB, no network), sends one request per route and method with no
credentials (so most answer 401) and prints the series per metric family and the HTTP histogram per route/method/status
class. Real traffic adds the 2xx (and some 5xx) classes: multiply the HTTP figure by the number of classes you expect.
For a running stack use the PromQL in docs/observability/baseline.md instead.
"""
import collections
import logging
import os
import re
import sys
from unittest import mock


def measure():
    os.environ.setdefault("SECRET_KEY", "measure-series-secret-key-0123456789abcdef")
    os.environ.setdefault("RATELIMIT_ENABLED", "false")
    os.environ.setdefault("CORESYNC_ENV_FILE", "/nonexistent")
    logging.disable(logging.CRITICAL)
    import mongomock
    with mock.patch("db.connection.MongoClient", mongomock.MongoClient):
        from app_factory import create_app
        app = create_app({"TESTING": True, "metrics_enabled": True, "dev_mode": False}, service="api")
        client = app.test_client()
        rules = [r for r in app.url_map.iter_rules() if r.endpoint != "static" and not r.rule.startswith("/metrics")]
        pairs = 0
        for rule in rules:
            path = re.sub(r"<[^>]+>", "x1", rule.rule)
            if "events/stream" in path or path.startswith("/health"):
                continue
            for method in rule.methods - {"HEAD", "OPTIONS"}:
                client.open(path, method=method)
                pairs += 1
        body = client.get("/metrics").get_data(as_text=True)
    lines = [line for line in body.splitlines() if line and not line.startswith("#")]
    families = collections.Counter(re.match(r"[a-zA-Z_:0-9]+", line).group(0) for line in lines)
    http = [line for line in lines if line.startswith("coresync_http_request_duration_seconds")]
    seen = {(re.search(r'url_rule="([^"]+)"', l).group(1), re.search(r'method="([^"]+)"', l).group(1)) for l in http}
    return {"rules": len(rules), "requests": pairs, "series": len(lines), "http_series": len(http),
            "route_methods": len(seen), "families": families}


def main():
    result = measure()
    print(f"routes (url rules incl. /api/v1 aliases): {result['rules']}")
    print(f"requests sent: {result['requests']}  ·  distinct (url_rule, method) in the histogram: {result['route_methods']}")
    print(f"series after the sweep: {result['series']}  ·  HTTP duration histogram: {result['http_series']}")
    per = result["http_series"] / max(1, result["route_methods"])
    print(f"series per (route, method, status class): {per:.0f}  ->  x2 classes: {2 * per * result['route_methods']:.0f}, "
          f"x3 classes: {3 * per * result['route_methods']:.0f}")
    print("largest families:")
    for name, n in result["families"].most_common(8):
        print(f"  {n:6d}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
