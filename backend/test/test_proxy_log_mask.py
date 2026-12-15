"""SF-001 / SF-047: the edge access log (`proxy/default.conf`, `map $uri $coresync_log_uri`) never records a URL
credential or a raw user id, for every route the API serves, on its `/api/v1` path and its legacy alias.

The map's regular expressions are applied here as nginx does: first match wins, `$name` captures substituted."""
import re
from pathlib import Path

from conftest import APP

CONF = Path(__file__).resolve().parents[2] / "proxy" / "default.conf"
SECRET = "SECRETtoken0123456789"
USER = "USERID0123456789"


def _rules():
    block = re.search(r"map \$uri \$coresync_log_uri \{(.*?)\n\}", CONF.read_text(), re.S).group(1)
    rules = []
    for line in block.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("default"):
            continue
        pattern, replacement = re.match(r"~(\S+)\s+\"(.*)\";$", line).groups()
        rules.append((re.compile(pattern.replace("(?<", "(?P<")), replacement))
    return rules


def mask(uri, rules=None):
    for pattern, replacement in rules or _rules():
        match = pattern.match(uri)
        if match:
            return re.sub(r"\$(\w+)", lambda m: match.group(m.group(1)) or "", replacement)
    return uri


def _sample(rule):
    def value(name):
        return SECRET if name == "token" else USER if name == "user_id" else "x1"
    return re.sub(r"<(?:\w+:)?(\w+)>", lambda m: value(m.group(1)), rule)


def test_every_route_with_a_token_or_user_id_is_masked():
    rules = _rules()
    paths = [_sample(r.rule) for r in APP.url_map.iter_rules() if "<token>" in r.rule or "<user_id>" in r.rule]
    assert any(p.startswith("/calendar/") for p in paths), "legacy calendar alias expected while LEGACY_API_PATHS=alias"
    assert any(p.startswith("/api/v1/admin/users/") for p in paths)
    leaks = [p for p in paths if SECRET in mask(p, rules) or USER in mask(p, rules)]
    assert not leaks


def test_masked_lines_keep_the_route_shape():
    assert mask(f"/calendar/{SECRET}.ics") == "/calendar/:token"
    assert mask(f"/api/v1/calendar/{SECRET}.ics") == "/api/v1/calendar/:token"
    assert mask(f"/api/v1/admin/users/{USER}/roles/premium") == "/api/v1/admin/users/:id/roles/premium"
    assert mask(f"/api/v1/users/{USER}") == "/api/v1/users/:id"
    assert mask("/api/v1/admin/roles/premium") == "/api/v1/admin/roles/premium"
