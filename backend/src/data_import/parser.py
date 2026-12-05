"""Import formats (I-15.14): text → normalised rows.

Every format becomes the same row shape:

    {"row": "3", "value": str, "value_weight": str, "goal": str, "goal_weight": str, "min": str, "mid": str,
     "max": str, "deadline": str, "action": str, "repeat": str, "level": str}

(all strings, "" when absent; `row` is the CSV line number or a JSON path). Validation happens in service.py, so a
bad cell is reported on its row instead of failing the whole file.

Formats (`FORMATS`, auto-detected from the content):

* `coresync_csv` — our template: `value,value_weight,goal,goal_weight,min,mid,max,deadline,action,repeat,level`
  (only `value` is required; one row can add a value, a goal under it and an action under that goal).
* `coresync_json` — `{"values": [{"title", "weight", "goals": [{"title", "weight", "min", "mid", "max",
  "deadline", "actions": [{"summary", "repeat", "level"}]}]}]}`.
* `habits_csv` — a plain habit list: `habit,frequency[,value]` (frequency: daily, weekly, …); each habit becomes a
  goal with one repeating action under the given value (default: the `group` option, "Habits").
* `loop_csv` — Loop Habit Tracker's `Habits.csv` (`Position,Name,Question,Description,NumRepetitions,Interval,
  Color`): the same as `habits_csv`, frequency from repetitions per interval.
"""
import csv
import io
import json

FORMATS = ("coresync_csv", "coresync_json", "habits_csv", "loop_csv")
FIELDS = ("value", "value_weight", "goal", "goal_weight", "min", "mid", "max", "deadline", "action", "repeat", "level")
MAX_BYTES = 1_000_000
MAX_ROWS = 500
DEFAULT_GROUP = "Habits"


class ParseError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _row(ref, **cells):
    out = {"row": str(ref)}
    for field in FIELDS:
        value = cells.get(field)
        out[field] = "" if value is None else str(value).strip()
    return out


def _sniff_dialect(text):
    sample = text[:4096]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        return csv.excel


def _csv_rows(text):
    reader = csv.reader(io.StringIO(text), _sniff_dialect(text))
    rows = [r for r in reader]
    if not rows:
        raise ParseError("EMPTY_FILE", "The file is empty.")
    header = [h.strip().lstrip("﻿").casefold() for h in rows[0]]
    body = [(i, r) for i, r in enumerate(rows[1:], start=2) if any(cell.strip() for cell in r)]
    return header, body


def detect(text):
    stripped = text.lstrip("﻿ \t\r\n")
    if stripped.startswith("{") or stripped.startswith("["):
        return "coresync_json"
    first = stripped.splitlines()[0].casefold() if stripped else ""
    if "numrepetitions" in first and "interval" in first:
        return "loop_csv"
    if "habit" in first:
        return "habits_csv"
    if "value" in first:
        return "coresync_csv"
    raise ParseError("UNKNOWN_FORMAT", "We couldn't recognise this file. Start from one of the templates.")


def _frequency(reps, interval):
    try:
        reps, interval = float(reps or 1), float(interval or 1)
        rate = reps / interval
    except (ValueError, ZeroDivisionError):
        return ""
    if rate >= 0.5:
        return "daily"
    if rate >= 1 / 7:
        return "weekly"
    if rate >= 1 / 14:
        return "bi-weekly"
    if rate >= 1 / 31:
        return "monthly"
    return "yearly"


def _cells(header, record):
    return {name: (record[i] if i < len(record) else "") for i, name in enumerate(header)}


def parse(text, fmt=None, group=None):
    """(format, rows). ParseError for a file that can't be read at all (wrong format, too big, too many rows)."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ParseError("FILE_TOO_LARGE", "The file is larger than 1 MB.")
    fmt = fmt or detect(text)
    if fmt not in FORMATS:
        raise ParseError("UNKNOWN_FORMAT", f"Unknown format: {fmt}")
    group = (group or DEFAULT_GROUP).strip()[:200] or DEFAULT_GROUP
    if fmt == "coresync_json":
        rows = _json_rows(text)
    else:
        header, body = _csv_rows(text)
        if fmt == "coresync_csv":
            if "value" not in header:
                raise ParseError("MISSING_COLUMN", "The `value` column is missing.")
            rows = [_row(line, **{k: v for k, v in _cells(header, r).items() if k in FIELDS}) for line, r in body]
        elif fmt == "habits_csv":
            if "habit" not in header:
                raise ParseError("MISSING_COLUMN", "The `habit` column is missing.")
            rows = []
            for line, r in body:
                c = _cells(header, r)
                rows.append(_row(line, value=c.get("value") or group, goal=c.get("habit"), action=c.get("habit"),
                                 repeat=c.get("frequency") or "daily"))
        else:
            if "name" not in header:
                raise ParseError("MISSING_COLUMN", "The `Name` column is missing.")
            rows = []
            for line, r in body:
                c = _cells(header, r)
                rows.append(_row(line, value=group, goal=c.get("name"), min=c.get("question"), action=c.get("name"),
                                 repeat=_frequency(c.get("numrepetitions"), c.get("interval"))))
    if len(rows) > MAX_ROWS:
        raise ParseError("TOO_MANY_ROWS", f"The file has more than {MAX_ROWS} rows.")
    if not rows:
        raise ParseError("EMPTY_FILE", "The file has no rows to import.")
    return fmt, rows


def _json_rows(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError("INVALID_JSON", f"This isn't valid JSON (line {exc.lineno}).") from None
    values = data.get("values") if isinstance(data, dict) else data
    if not isinstance(values, list):
        raise ParseError("INVALID_JSON", "Expected {\"values\": [...]}.")
    rows = []

    def text_of(node, key):
        value = node.get(key) if isinstance(node, dict) else None
        return value if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""

    for vi, value in enumerate(values):
        base = f"values[{vi}]"
        if not isinstance(value, dict):
            rows.append(_row(base))
            continue
        v = {"value": text_of(value, "title"), "value_weight": text_of(value, "weight")}
        goals = value.get("goals") if isinstance(value.get("goals"), list) else []
        if not goals:
            rows.append(_row(base, **v))
        for gi, goal in enumerate(goals):
            gref = f"{base}.goals[{gi}]"
            goal = goal if isinstance(goal, dict) else {}
            g = {**v, "goal": text_of(goal, "title"), "goal_weight": text_of(goal, "weight"),
                 **{k: text_of(goal, k) for k in ("min", "mid", "max", "deadline")}}
            actions = goal.get("actions") if isinstance(goal.get("actions"), list) else []
            if not actions:
                rows.append(_row(gref, **g))
            for ai, action in enumerate(actions):
                action = action if isinstance(action, dict) else {}
                rows.append(_row(f"{gref}.actions[{ai}]", **g, action=text_of(action, "summary"),
                                 repeat=text_of(action, "repeat"), level=text_of(action, "level")))
    return rows
