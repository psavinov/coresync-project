#!/usr/bin/env python3
"""Dashboards as code (OB-15): spec/*.py -> dashboards/<NN-folder>/<slug>.json.

    python3 monitoring/grafana/build_dashboards.py          # rewrite the JSON
    python3 monitoring/grafana/build_dashboards.py --check  # exit 1 when the committed JSON differs from the specs

A spec module defines `DASHBOARDS`, a list of `Dashboard(...)`. Panels come from `stat`, `ts`, `table`, `text`; the
look (units, thresholds, legends, tooltips, palette, `$__rate_interval`, datasource uid `prometheus`) is defined here
once. Rules: monitoring/grafana/README.md and plans Dashboards.md.
"""
import importlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DS = {"type": "prometheus", "uid": "prometheus"}
FOLDERS = ("00-start-here", "10-platform", "20-delivery", "30-security", "40-product", "90-alerts")
FOLDER_TAG = {"00-start-here": "start", "10-platform": "platform", "20-delivery": "delivery", "30-security": "security",
              "40-product": "product", "90-alerts": "alerts"}
# Colour-blind safe series palette (Okabe-Ito); red/amber/green are reserved for thresholds.
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#999999"]
GREEN, AMBER, RED = "green", "orange", "red"
STEPS = {   # shared threshold definitions: the same numbers as the alert rules (monitoring/alerts.yml)
    "zero_ok": [(None, GREEN), (1, RED)],
    "any_warn": [(None, GREEN), (1, AMBER)],
    "err_ratio": [(None, GREEN), (0.01, AMBER), (0.05, RED)],
    "latency": [(None, GREEN), (0.3, AMBER), (1, RED)],
    "saturation": [(None, GREEN), (0.8, AMBER), (1, RED)],
    "up": [(None, RED), (1, GREEN)],
    "slo": [(None, RED), (0.995, GREEN)],
    "age_1h": [(None, GREEN), (1800, AMBER), (3600, RED)],
    "ratio_high_bad": [(None, GREEN), (0.8, AMBER), (0.9, RED)],
    "days_left": [(None, RED), (14, AMBER), (30, GREEN)],
}


def steps(spec):
    return [{"color": c, "value": v} for v, c in (STEPS[spec] if isinstance(spec, str) else spec)]


@dataclass
class Dashboard:
    slug: str
    title: str
    folder: str
    panels: list
    description: str = ""
    runbook: str = ""
    tags: tuple = ()
    variables: tuple = ()          # (name, label_values query, label) e.g. ("queue", "label_values(coresync_jobs_queue_depth, queue)")
    range: str = ""                # default "now-6h" (platform) / "now-30d" (product)
    refresh: str = ""
    annotations: bool = False
    links: tuple = ()              # slugs of neighbouring dashboards (uid cs-<folder>-<slug> is resolved by lookup)
    hidden: bool = False           # placeholder: written to monitoring/grafana/hidden/, which Grafana does not read

    @property
    def uid(self):
        return f"cs-{FOLDER_TAG[self.folder]}-{self.slug}"


def stat(title, expr, unit="short", thresholds=None, desc="", link=None, decimals=None, mappings=None):
    return {"type": "stat", "title": title, "targets": [(expr, "")], "unit": unit, "thresholds": thresholds, "desc": desc,
            "link": link, "decimals": decimals, "mappings": mappings}


def ts(title, series, unit="short", desc="", line=None, stack=False, bars=False, minimum=0, maximum=None, w=12):
    return {"type": "timeseries", "title": title, "targets": series, "unit": unit, "desc": desc, "line": line,
            "stack": stack, "bars": bars, "min": minimum, "max": maximum, "w": w}


def table(title, expr, unit="short", desc="", columns=None, w=12, sort=None):
    return {"type": "table", "title": title, "targets": [(expr, "")], "unit": unit, "desc": desc, "columns": columns or {},
            "w": w, "sort": sort}


def text(title, markdown, w=12, h=6):
    return {"type": "text", "title": title, "markdown": markdown, "w": w, "h": h, "targets": [], "unit": ""}


def _targets(items):
    out = []
    for i, (expr, legend) in enumerate(items):
        out.append({"refId": chr(65 + i), "datasource": DS, "expr": expr, "legendFormat": legend})
    return out


def _overrides(items):
    if len(items) < 2:
        return []
    return [{"matcher": {"id": "byFrameRefID", "options": chr(65 + i)},
             "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": PALETTE[i % len(PALETTE)]}}]}
            for i in range(len(items))]


def _panel(spec, pid, x, y, w, h, uid_of):
    kind = spec["type"]
    p = {"id": pid, "type": kind, "title": spec["title"], "gridPos": {"x": x, "y": y, "w": w, "h": h}}
    if kind == "text":
        p["options"] = {"mode": "markdown", "content": spec["markdown"]}
        return p
    p["datasource"] = DS
    p["targets"] = _targets(spec["targets"])
    if spec.get("desc"):
        p["description"] = spec["desc"]
    defaults = {"unit": spec["unit"], "color": {"mode": "palette-classic"}}
    if spec.get("decimals") is not None:
        defaults["decimals"] = spec["decimals"]
    if spec.get("thresholds"):
        defaults["thresholds"] = {"mode": "absolute", "steps": steps(spec["thresholds"])}
        defaults["color"] = {"mode": "thresholds"}
    if kind == "stat":
        if spec.get("mappings"):
            defaults["mappings"] = [{"type": "value", "options": {k: {"text": v, "index": i} for i, (k, v) in enumerate(spec["mappings"].items())}}]
        p["options"] = {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "colorMode": "background" if spec.get("thresholds") else "value",
                        "graphMode": "none", "textMode": "value", "justifyMode": "center"}
        if spec.get("link"):
            p["links"] = [{"title": "Open dashboard", "url": f"/d/{uid_of(spec['link'])}"}]
        p["fieldConfig"] = {"defaults": defaults, "overrides": []}
    elif kind == "timeseries":
        custom = {"drawStyle": "bars" if spec["bars"] else "line", "lineWidth": 1, "fillOpacity": 25 if spec["stack"] or spec["bars"] else 8,
                  "showPoints": "never", "spanNulls": False, "stacking": {"mode": "normal" if spec["stack"] else "none", "group": "A"}}
        if spec.get("line"):
            custom["thresholdsStyle"] = {"mode": "line"}
            defaults["thresholds"] = {"mode": "absolute", "steps": steps(spec["line"])}
        defaults["custom"] = custom
        if spec.get("min") is not None:
            defaults["min"] = spec["min"]
        if spec.get("max") is not None:
            defaults["max"] = spec["max"]
        p["options"] = {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}, "tooltip": {"mode": "multi", "sort": "desc"}}
        p["fieldConfig"] = {"defaults": defaults, "overrides": _overrides(spec["targets"])}
    else:  # table: instant query, newest value per series
        for t in p["targets"]:
            t.update({"instant": True, "range": False, "format": "table"})
        hidden = {"Time": True, "__name__": True, "Value": False}
        renames = {"Value": spec["columns"].get("Value", "Value"), **{k: v for k, v in spec["columns"].items() if k != "Value"}}
        p["transformations"] = [{"id": "organize", "options": {"excludeByName": hidden, "renameByName": renames}}]
        p["options"] = {"showHeader": True, "cellHeight": "sm", **({"sortBy": [{"displayName": renames.get(spec["sort"], spec["sort"]), "desc": True}]} if spec.get("sort") else {})}
        p["fieldConfig"] = {"defaults": defaults, "overrides": []}
    return p


def render(d, uid_of):
    panels, y, pid = [], 0, 1
    stats = [s for s in d.panels if s["type"] == "stat"]
    rest = [s for s in d.panels if s["type"] != "stat"]
    if stats:
        w = max(24 // len(stats), 4)
        for i, s in enumerate(stats):
            panels.append(_panel(s, pid, (i * w) % 24, y, w, 4, uid_of)); pid += 1
        y += 4
    x = row_h = 0
    for s in rest:
        w, h = s.get("w", 12), s.get("h", 8)
        if x + w > 24:
            x, y, row_h = 0, y + row_h, 0
        panels.append(_panel(s, pid, x, y, w, h, uid_of)); pid += 1
        x, row_h = x + w, max(row_h, h)
    is_product = d.folder == "40-product"
    templating = [{"name": n, "label": n, "type": "query", "datasource": DS, "query": {"query": q, "refId": "v"}, "refresh": 2, "includeAll": True,
                   "allValue": ".+", "multi": True, "current": {"selected": True, "text": "All", "value": "$__all"}, "sort": 1}
                  for n, q in d.variables]
    annotations = [{"builtIn": 1, "datasource": {"type": "grafana", "uid": "-- Grafana --"}, "enable": False, "hide": True, "name": "Annotations & Alerts"}]
    if d.annotations:
        annotations += [
            {"name": "Releases", "datasource": DS, "enable": True, "iconColor": PALETTE[0], "expr": 'changes(coresync_app_info{service="api"}[$__interval]) > 0',
             "titleFormat": "Release", "textFormat": "{{version}}", "step": "1m"},
            {"name": "Firing alerts", "datasource": DS, "enable": True, "iconColor": "red", "expr": 'ALERTS{alertstate="firing",severity=~"warning|critical"}',
             "titleFormat": "{{alertname}}", "textFormat": "{{severity}}", "step": "1m"}]
    links = [{"title": "Admin home", "type": "link", "url": "/d/cs-start-admin-home", "icon": "apps", "targetBlank": False}] if d.slug != "admin-home" else []
    links += [{"title": f"Folder: {FOLDER_TAG[d.folder]}", "type": "dashboards", "tags": [FOLDER_TAG[d.folder]], "asDropdown": True,
               "includeVars": True, "keepTime": True}]
    description = d.description + (f"\n\nRunbook: {d.runbook}" if d.runbook else "")
    return {
        "uid": d.uid, "title": d.title, "description": description.strip(), "tags": sorted({FOLDER_TAG[d.folder], *d.tags}),
        "schemaVersion": 39, "version": 1, "editable": False, "graphTooltip": 1, "timezone": "utc", "weekStart": "monday",
        "refresh": d.refresh or ("5m" if is_product else "30s"), "time": {"from": d.range or ("now-30d" if is_product else "now-6h"), "to": "now"},
        "templating": {"list": templating}, "annotations": {"list": annotations}, "links": links, "panels": panels,
    }


def load_specs():
    sys.path.insert(0, str(ROOT))
    dashboards = []
    for path in sorted((ROOT / "spec").glob("[a-z]*.py")):
        dashboards += importlib.import_module(f"spec.{path.stem}").DASHBOARDS
    return dashboards


def build():
    dashboards = load_specs()
    uids = {d.slug: d.uid for d in dashboards}
    out = {}
    for d in dashboards:
        base = ROOT / "hidden" if d.hidden else ROOT / "dashboards" / d.folder     # hidden: kept in git, not mounted into Grafana
        out[base / f"{d.slug}.json"] = json.dumps(render(d, lambda s: uids[s]), indent=2, ensure_ascii=False) + "\n"
    return out


def main(argv):
    built = build()
    existing = {p for d in ("dashboards", "hidden") for p in (ROOT / d).rglob("*.json")}
    if "--check" in argv:
        stale = [str(p.relative_to(ROOT)) for p, text in built.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        orphans = [str(p.relative_to(ROOT)) for p in existing - set(built) if p.name != "coresync-overview.json"]
        for name in stale:
            print(f"✘ {name} is out of date: run `make dashboards`")
        for name in orphans:
            print(f"✘ {name} has no spec")
        return 1 if stale or orphans else 0
    for path, text in built.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for path in existing - set(built):
        if path.name != "coresync-overview.json":
            path.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
