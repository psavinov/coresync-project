"""API contract net (Simplification CS-02), opt-in: `API_CONTRACT=record|check pytest`.

Every response the test client gets during the suite is reduced to a contract per route and status: the JSON shape
(keys and value types, recursively), the response headers set (names; values for the few that are part of the
contract), cookie names with their attributes, and error codes. The union over the whole suite is compared with
`test/contract/api-contract.json`; `make verify-no-change` runs the check. Values themselves are covered by the tests'
own assertions; this catches what they don't assert: a key added or dropped, a type or status changed, a header or
cookie flag lost.

`record` rewrites the snapshot (only after a change has been reviewed as non-functional, or for a new baseline).
"""
import json
import os
import re
from http.cookies import SimpleCookie

MODE = os.environ.get("API_CONTRACT", "")
SNAPSHOT = os.path.join(os.path.dirname(__file__), "contract", "api-contract.json")

# Header values that are part of the contract; for every other header only its presence is recorded.
VALUE_HEADERS = {"content-type", "cache-control", "x-content-type-options", "x-frame-options", "referrer-policy",
                 "cross-origin-opener-policy", "cross-origin-resource-policy", "permissions-policy",
                 "content-security-policy", "strict-transport-security", "vary", "access-control-allow-credentials",
                 "deprecation", "sunset", "link", "retry-after", "www-authenticate", "content-disposition"}
VOLATILE_HEADERS = {"date", "content-length", "set-cookie", "etag", "last-modified", "x-request-id", "location",
                    "x-ratelimit-remaining", "x-ratelimit-reset", "server-timing", "expires", "age"}
# Values that vary between runs inside otherwise stable headers.
_VOLATILE_IN_VALUE = [(re.compile(r"filename=\"?[^\";]+\"?"), "filename=<name>"),
                      (re.compile(r"nonce-[A-Za-z0-9+/=_-]+"), "nonce-<n>"),
                      (re.compile(r"\b\d{10,}\b"), "<num>"),
                      (re.compile(r"[A-Z][a-z]{2}, \d{2} [A-Z][a-z]{2} \d{4} [\d:]+ GMT"), "<http-date>")]
# Dict keys that are data, not schema (dates, ids, numbers): collapsed so the shape doesn't depend on the run.
_DATA_KEY = re.compile(r"^(\d{4}-\d{2}(-\d{2})?([T ][\d:.]+Z?)?|[0-9a-f]{24}|[0-9a-f-]{32,36}|-?\d+(\.\d+)?|u\d+|"
                       r"[a-z]{1,3}\d+|[A-Za-z0-9_-]{20,})$")

_seen = {}


def shape(value, depth=0):
    if depth > 12:
        return "…"
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        items = sorted({json.dumps(shape(v, depth + 1), sort_keys=True) for v in value})
        return {"[]": [json.loads(i) for i in items]}
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            key = "<key>" if _DATA_KEY.match(str(k)) else str(k)
            s = shape(v, depth + 1)
            if key in out and out[key] != s:
                prev = out[key] if isinstance(out[key], dict) and "|" in out[key] else {"|": [out[key]]}
                if s not in prev["|"]:
                    prev["|"] = sorted(prev["|"] + [s], key=lambda x: json.dumps(x, sort_keys=True))
                out[key] = prev
            else:
                out[key] = s
        return out
    return type(value).__name__


def _header_value(name, value):
    for pattern, repl in _VOLATILE_IN_VALUE:
        value = pattern.sub(repl, value)
    return value


def _cookies(response):
    out = []
    for raw in response.headers.getlist("Set-Cookie"):
        c = SimpleCookie()
        c.load(raw)
        for name, morsel in c.items():
            flags = [f"{k}={morsel[k]}" for k in ("path", "samesite", "domain") if morsel[k]]
            flags += [k for k in ("secure", "httponly") if morsel[k]]
            flags.append("max-age" if morsel["max-age"] else "session")
            out.append(f"{name}; " + "; ".join(flags) + ("; cleared" if morsel.value == "" else ""))
    return out


def record(app, method, path, response):
    if not MODE:
        return
    from werkzeug.exceptions import HTTPException
    adapter = app.url_map.bind("localhost")
    try:
        rule, _ = adapter.match(path.split("?")[0], method=method, return_rule=True)
        route = rule.rule
    except HTTPException as e:
        route = f"<unrouted {type(e).__name__}>"
    except Exception:                                                     # noqa: BLE001
        route = "<unrouted>"
    route = re.sub(r"^/api/v1(?=/)", "", route)        # the same contract answers at both paths (I-15.01)
    entry = _seen.setdefault(f"{method.upper()} {route}", {}).setdefault(str(response.status_code), {
        "shapes": set(), "headers": set(), "cookies": set(), "codes": set()})
    ctype = response.headers.get("Content-Type", "")
    if route == "/openapi.json" and response.status_code == 200:
        entry["shapes"].add('"<the OpenAPI document: compared in full by verify-no-change>"')
    elif "json" in ctype:
        try:
            body = json.loads(response.get_data(as_text=True) or "null")
        except ValueError:
            body = "<invalid json>"
        entry["shapes"].add(json.dumps(shape(body), sort_keys=True))
        if isinstance(body, dict) and response.status_code >= 400:
            entry["codes"].add(str(body.get("code") or body.get("error") or "")[:80])
    elif "text/event-stream" not in ctype:
        entry["shapes"].add(json.dumps(f"<{ctype.split(';')[0] or 'no content-type'}>"))
    for name, value in response.headers.items():
        low = name.lower()
        if low in VOLATILE_HEADERS:
            continue
        entry["headers"].add(f"{low}: {_header_value(low, value)}" if low in VALUE_HEADERS else low)
    entry["cookies"].update(_cookies(response))


def _as_json():
    """Routes → statuses → contract. Header lists repeat across routes, so they are stored once under `_headers` and
    referenced by name (h1, h2, … numbered in order of first use, so the file is stable)."""
    header_sets, routes = {}, {}
    for route, statuses in sorted(_seen.items()):
        routes[route] = {}
        for status, data in sorted(statuses.items()):
            entry = {k: sorted(v) for k, v in data.items() if v and k != "headers"}
            key = json.dumps(sorted(data["headers"]))
            entry["headers"] = header_sets.setdefault(key, f"h{len(header_sets) + 1}")
            routes[route][status] = entry
    return {"_headers": {name: json.loads(key) for key, name in header_sets.items()}, **routes}


def _expand(snapshot):
    sets = snapshot.get("_headers", {})
    return {route: {status: {**e, "headers": sets.get(e.get("headers"), e.get("headers"))} for status, e in st.items()}
            for route, st in snapshot.items() if route != "_headers"}


def finish(session):
    if not MODE or not _seen:
        return
    current = _as_json()
    if MODE == "record":
        os.makedirs(os.path.dirname(SNAPSHOT), exist_ok=True)
        with open(SNAPSHOT, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=1, sort_keys=True, ensure_ascii=False)
            f.write("\n")
        print(f"\nAPI contract recorded: {len(current) - 1} routes → {os.path.relpath(SNAPSHOT)}")
        return
    with open(SNAPSHOT, encoding="utf-8") as f:
        baseline = _expand(json.load(f))
    current = _expand(current)
    # A subset run (files or -k given) can't tell "not exercised" from "gone": only the full suite reports missing ones.
    import pytest
    full = session.config.args_source == pytest.Config.ArgsSource.TESTPATHS and \
        not session.config.getoption("keyword") and not session.config.getoption("markexpr")
    diffs = []
    for route in sorted(set(baseline) | set(current)):
        for status in sorted(set(baseline.get(route, {})) | set(current.get(route, {}))):
            b, c = baseline.get(route, {}).get(status), current.get(route, {}).get(status)
            if c is None:
                if full:
                    diffs.append(f"- {route} {status}: no longer seen (route gone, status changed or not exercised)")
            elif b is None:
                diffs.append(f"+ {route} {status}: newly seen")
            else:
                for key in sorted(set(b) | set(c)):
                    old = set(b.get(key) or []) if key != "headers" else set(b["headers"])
                    new = set(c.get(key) or []) if key != "headers" else set(c["headers"])
                    added, gone = sorted(new - old), sorted(old - new) if full else []
                    if added or gone:
                        diffs.append(f"~ {route} {status} {key}: +{added[:3]} -{gone[:3]}")
    if diffs:
        print("\n✘ API contract changed (API_CONTRACT=check):\n  " + "\n  ".join(diffs[:60]))
        session.exitstatus = 1
    else:
        print(f"\n✔ API contract unchanged ({len(current)} routes{'' if full else ', subset run: only additions checked'})")
