"""Render the metrics table of docs/observability/metrics.md from metrics/definitions.py (OB-02).

    cd backend/src && ../.venv/bin/python -m scripts.metrics_catalog          # rewrite the table in place
    cd backend/src && ../.venv/bin/python -m scripts.metrics_catalog --check  # exit 1 when the doc is stale

`make metrics-check` runs the check (and the cardinality tests), so the doc can't drift from the code.
"""
import sys
from pathlib import Path

from metrics.definitions import BY_NAME, DEFINITIONS, EXTERNAL, MAX_BUCKETS  # noqa: F401

DOC = Path(__file__).resolve().parents[3] / "docs" / "observability" / "metrics.md"
BEGIN, END = "<!-- metrics:begin -->", "<!-- metrics:end -->"
EXTERNAL_ROWS = {
    "coresync_http_request_duration_seconds": ("histogram", "service, method, status_class, url_rule", "util/metrics.py"),
    "coresync_http_request_total": ("counter", "service, method, status", "util/metrics.py"),
    "coresync_app_info": ("gauge", "version, service", "util/metrics.py"),
    "coresync_exporter_info": ("gauge", "version", "util/metrics.py"),
    "coresync_sse_open_streams": ("gauge", "—", "util/metrics.py (events service)"),
}


def _values(allowed):
    shown = ", ".join(allowed[:6]) + (f", … ({len(allowed)})" if len(allowed) > 6 else "")
    return shown


def render():
    lines = ["| Metric | Type | Labels → values | Task |", "|---|---|---|---|"]
    for name, (kind, labels, source) in sorted(EXTERNAL_ROWS.items()):
        lines.append(f"| `{name}` | {kind} | {labels} | {source} |")
    for metric in sorted(DEFINITIONS, key=lambda m: m.name):
        labels = "; ".join(f"`{k}` ({_values(v)})" for k, v in metric.labels.items()) or "—"
        extra = f" · mode `{metric.mode}`" if metric.mode else ""
        lines.append(f"| `{metric.name}` | {metric.kind}{extra} | {labels} | {metric.task} |")
    return "\n".join(lines)


def current(text):
    return text[text.index(BEGIN) + len(BEGIN):text.index(END)].strip("\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    text = DOC.read_text(encoding="utf-8")
    if "--check" in argv:
        if current(text) != render():
            print(f"✘ {DOC.relative_to(DOC.parents[2])} is out of date: run `make metrics-docs`")
            return 1
        return 0
    DOC.write_text(text[:text.index(BEGIN) + len(BEGIN)] + "\n" + render() + "\n" + text[text.index(END):],
                   encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
