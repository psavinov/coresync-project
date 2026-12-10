#!/usr/bin/env python3
"""Lint for the dashboards (OB-15), run by `make dashboards-check`.

Checks: generated JSON is up to date and every JSON has a spec · valid JSON, unique uid with the `cs-<folder>-` prefix,
folder known, ≤ 12 panels, every non-text panel has a title and a unit, long queries have a description · every query
parses (wrapped into a temporary rule file and run through `promtool check rules`) · every metric name is in the
Metrics catalog (docs/observability/metrics.md), a recording rule, or a known exporter family · no forbidden label in
any query · dashboard links point to existing uids. Catalog metrics nobody uses are listed as warnings.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
import build_dashboards as bd  # noqa: E402

PROMTOOL = "prom/prometheus:v3.5.0@sha256:63805ebb8d2b3920190daf1cb14a60871b16fd38bed42b857a3182bc621f4996"
FORBIDDEN = ("user", "user_id", "email", "ip", "path", "token", "id", "message", "url", "session", "request_id")
EXTERNAL_PREFIX = ("node_", "container_", "probe_", "mongodb_", "redis_", "dramatiq_", "alertmanager_", "prometheus_", "process_",
                   "python_", "scrape_", "coresync_backup_", "coresync_restore_drill_")
EXTERNAL_NAMES = {"up", "ALERTS", "ALERTS_FOR_STATE", "collector_scrape_time_ms"}
KEYWORDS = {"and", "or", "unless", "offset", "bool", "by", "without", "on", "ignoring", "group_left", "group_right", "inf", "nan", "start", "end"}
MAX_PANELS = 12


def catalog_names():
    text = (REPO / "docs" / "observability" / "metrics.md").read_text(encoding="utf-8")
    return set(re.findall(r"^\| `(coresync_[a-z0-9_]+)` \|", text, re.M))


def recorded_names():
    return set(re.findall(r'record:\s*"?([a-zA-Z0-9_:]+)"?', (REPO / "monitoring" / "rules.yml").read_text(encoding="utf-8")))


def exprs(dash):
    for panel in dash["panels"]:
        for t in panel.get("targets", []):
            yield panel["title"], t["expr"]
    for a in dash["annotations"]["list"]:
        if a.get("expr"):
            yield "annotation " + a["name"], a["expr"]
    for v in dash["templating"]["list"]:
        yield "variable " + v["name"], v["query"]["query"]


def metric_names(expr):
    """Identifiers in an expression that are metric names (not functions, labels, keywords or strings)."""
    e = re.sub(r"^label_values\((.*),\s*\w+\)$", r"\1", expr.strip())       # variable queries: the label name is not a metric
    e = re.sub(r'"(?:[^"\\]|\\.)*"', '""', e)
    e = re.sub(r"\{[^}]*\}", "", e)
    e = re.sub(r"\b(by|without|on|ignoring|group_left|group_right)\s*\([^)]*\)", "", e)
    e = re.sub(r"\[[^\]]*\]", "", e)
    e = re.sub(r"\boffset\s+\d+[smhdwy]", "", e)
    e = e.replace("$__rate_interval", "").replace("$__interval", "").replace("$__range", "")
    names = set()
    for m in re.finditer(r"[A-Za-z_:][A-Za-z0-9_:]*", e):
        word, rest = m.group(0), e[m.end():].lstrip()
        if word in KEYWORDS or rest.startswith("(") or re.fullmatch(r"\d+[smhdwy]?", word):
            continue
        names.add(word)
    return names


def labels_used(expr):
    for body in re.findall(r"\{([^}]*)\}", expr):
        for name in re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*(?:=~|!~|!=|=)", body):
            yield name
    for body in re.findall(r"\b(?:by|without|on|ignoring)\s*\(([^)]*)\)", expr):
        for name in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", body):
            yield name


def promql(expr):
    e = expr.replace("$__rate_interval", "5m").replace("$__interval", "1m").replace("$__range", "1h")
    return re.sub(r"\$\{?[A-Za-z_]+\}?", ".+", e)


def main():
    errors, warnings = [], []
    if bd.main(["--check"]):
        errors.append("generated JSON out of date (see above)")
    catalog, recorded = catalog_names(), recorded_names()
    known = catalog | recorded
    uids, used_metrics, all_exprs = {}, set(), []
    files = sorted(p for d in ("dashboards", "hidden") for p in (ROOT / d).rglob("*.json"))
    for path in files:
        rel = path.relative_to(ROOT)
        try:
            dash = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(f"{rel}: invalid JSON ({exc})"); continue
        folder = path.parent.name
        if folder not in bd.FOLDERS and folder != "hidden":
            errors.append(f"{rel}: unknown folder {folder}")
        if dash["uid"] in uids:
            errors.append(f"{rel}: uid {dash['uid']} also used by {uids[dash['uid']]}")
        uids[dash["uid"]] = rel
        if folder in bd.FOLDER_TAG and not dash["uid"].startswith(f"cs-{bd.FOLDER_TAG[folder]}-"):
            errors.append(f"{rel}: uid must start with cs-{bd.FOLDER_TAG[folder]}-")
        if len(dash["panels"]) > MAX_PANELS:
            errors.append(f"{rel}: {len(dash['panels'])} panels (max {MAX_PANELS})")
        for panel in dash["panels"]:
            if not panel.get("title"):
                errors.append(f"{rel}: a panel has no title")
            if panel["type"] != "text":
                if not panel["fieldConfig"]["defaults"].get("unit"):
                    errors.append(f"{rel}: panel '{panel['title']}' has no unit")
                if any(len(t["expr"]) > 90 for t in panel["targets"]) and not panel.get("description"):
                    errors.append(f"{rel}: panel '{panel['title']}' has a long query and no description")
        for title, expr in exprs(dash):
            all_exprs.append((rel, title, expr))
            for name in metric_names(expr):
                base = re.sub(r"_(bucket|sum|count)$", "", name)
                if name in known or base in known or name in EXTERNAL_NAMES or name.startswith(EXTERNAL_PREFIX):
                    used_metrics.add(base if base in known else name)
                else:
                    errors.append(f"{rel}: '{title}' uses '{name}', which is not in the metrics catalog")
            for label in labels_used(expr):
                if label in FORBIDDEN:
                    errors.append(f"{rel}: '{title}' uses the forbidden label '{label}'")
    for path in files:
        dash = json.loads(path.read_text(encoding="utf-8"))
        for panel in dash["panels"]:
            for link in panel.get("links", []):
                target = link["url"].split("/d/")[-1].split("?")[0]
                if target not in uids:
                    errors.append(f"{path.relative_to(ROOT)}: panel '{panel['title']}' links to unknown dashboard {target}")
        for link in dash["links"]:
            target = link["url"].split("/d/")[-1] if link.get("url") else None
            if target and target not in uids:
                errors.append(f"{path.relative_to(ROOT)}: link to unknown dashboard {target}")
    # every query must parse: wrap each into a recording rule and let promtool check them
    rules = {"groups": [{"name": "dashboards", "rules": [{"record": f"q{i}", "expr": promql(e)} for i, (_, _, e) in enumerate(all_exprs)
                                                           if not e.startswith("label_values(")]}]}
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "q.yml").write_text(json.dumps(rules), encoding="utf-8")
        run = subprocess.run(["docker", "run", "--rm", "-v", f"{tmp}:/q:ro", "--entrypoint", "/bin/promtool", PROMTOOL, "check", "rules", "/q/q.yml"],
                             capture_output=True, text=True)
        if run.returncode:
            errors.append("promtool rejected a query:\n" + (run.stdout + run.stderr).strip())
    unused = sorted(n for n in catalog if n not in used_metrics and not n.endswith("_info"))
    if unused:
        warnings.append(f"{len(unused)} catalog metrics are not used by any dashboard (alerts may use them): " + ", ".join(unused[:12]) + (" …" if len(unused) > 12 else ""))
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("✘", e)
    print(f"{len(files)} dashboards, {len(all_exprs)} queries checked" + (" — FAILED" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
