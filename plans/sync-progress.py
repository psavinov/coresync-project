#!/usr/bin/env python3
"""Rebuild the root progress trackers from the individual task files.

Usage (from any directory):
    python3 plans/sync-progress.py

Each task file is the source of truth for its own status. This script reads,
for every task file in Decomposition-internal/ and Decomposition-external/:
  * the title line            "# I-01.03 · Title"
  * the metadata table rows   "| **Type** | ... |", "| **Status** | ... |",
                              "| **Estimate** | ... |", "| **Depends on** | ... |"
  * the checkboxes in the "## Progress tracker" section ("- [x]" / "- [ ]")
and rewrites PROGRESS.md in each decomposition folder. Hand edits to
PROGRESS.md outside the marked intro block are overwritten.

Decomposition-internal/NEXT.md (next-wave queue + working conventions) is copied
into PROGRESS.md under "Resume here". It may be edited by hand; once every
required task of the wave in its `<!-- auto-wave: X -->` marker is done, it is
archived to NEXT-history/ and regenerated for the next wave (see WAVE_* below).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "Decomposition-internal": {
        "title": "Internal improvements: progress tracker",
        "blurb": (
            "Everything here can be built and tested **fully locally** with our own code, "
            "open-source libraries and Docker images (MongoDB, Redis, Mailpit, GreenMail, "
            "MinIO, Prometheus/Grafana, OWASP ZAP). No third-party account, payment "
            "provider, hosted repository or CI/CD is needed."
        ),
    },
    "Decomposition-external": {
        "title": "External improvements: progress tracker",
        "blurb": (
            "Everything here needs a **third party**: a hosting platform, a hosted repository "
            "and CI/CD, DNS and a public mail server, Stripe, app stores, Google/Apple consoles, "
            "browser push services, or legal/accounting review. Most tasks build on internal "
            "tasks (see *Depends on*)."
        ),
    },
}

STATUS_ORDER = ["⬜", "🟨", "🟥", "✅"]
STATUS_NAMES = {"⬜": "Not started", "🟨": "In progress", "🟥": "Blocked", "✅": "Done"}

ORDER_NOTES = {
    "Decomposition-internal": """\
## Suggested order (follows the roadmap phases in `00-overview-run-deploy.md`)

| Wave | Goal | Start with |
|------|------|------------|
| **A. Foundation** | Safe to build anything | `12` compose stack, health, migrations, jobs, logs · `13` headers, password checks, ALTCHA · `11` SMTP adapter, MJML, email tokens · `05` account essentials · `14` event schema + pipeline |
| **B. Private-beta product** | People set up and follow through | `09` tokens/palette/icons → `04` router, shell, new screens, Today · `01` i18n · `03` catalogue + suggestions · `02` check-ins + report v2 · `08` inbox, SSE, scheduler · `11` router + digests |
| **C. Monetisation prep** | Tiers enforceable | `07` RBAC · `14` flags, experiments, dashboard |
| **D. Social** | Accountability network | `05` profile/social settings · `06` matching, invites, chat, moderation |
| **E. Reach** | Integrations | `15` API v1, pagination, ICS · `16` AI coach (gated on real usage data) |

Within a folder, task numbers are already in a sensible order; always check *Depends on*.
""",
    "Decomposition-external": """\
## Suggested order

| Wave | Goal | Start with |
|------|------|------------|
| **A. Foundation** | Repo, CI/CD, staging, production | `00` secret rotation, platform decision, SSE spike · `12` git repo → CI → IaC → CD → backups/monitoring · `11` domain mail auth · `13` legal documents |
| **B. Private beta** | Out-of-app reminders | `11` Web Push · `12` Redis + `/events/*` routing |
| **C. Monetisation** | Take payments | `10` Stripe billing (needs internal `07` RBAC) |
| **D. Social** | Compliance before launch | `13` DPIA, DSA basics |
| **E. Reach** | Stores and integrations | `15` Google Calendar sync, Sign in with Apple, Capacitor apps, store billing |

Tasks marked *consent-gated* in the source plans (paid SaaS: PostHog, Sentry SaaS, hosted email APIs, hosted LLMs, cloud TMS, RevenueCat, external pentest) are **not decomposed**: they need the author's explicit consent first. The exceptions listed here are the `16` AI model back-ends (self-hosted Ollama model and hosted LLM), kept as clearly consent-gated optional tasks.
""",
}

TITLE_RE = re.compile(r"^#\s+([IE]-\d{2}\.\d{2})\s+·\s+(.+?)\s*$")
ROW_RE = re.compile(r"^\|\s*\*\*(Type|Status|Estimate|Depends on)\*\*\s*\|\s*(.*?)\s*\|\s*$")
BOX_RE = re.compile(r"^\s*-\s+\[( |x|X)\]")

# --- waves and the auto-generated NEXT.md (Decomposition-internal) -------------------------
#
# Each task belongs to a wave: its folder's wave (or an override), raised to the latest
# wave of any task it depends on (a task can't be done before its dependencies' wave).
# Optional/ongoing tasks don't hold a wave open. When every required task of the wave named
# in NEXT.md (`<!-- auto-wave: X -->`) is ✅, NEXT.md is archived to NEXT-history/ and a new
# one is generated for the next unfinished wave, carrying over the "Working conventions"
# section (everything after `<!-- conventions -->`).
WAVE_ORDER = ["A", "B", "C", "D", "E"]
WAVE_NAMES = {
    "A": "Foundation: safe to build anything",
    "B": "Private-beta product: people set up and follow through",
    "C": "Monetisation prep: tiers enforceable",
    "D": "Social: accountability network",
    "E": "Reach: integrations",
}
FOLDER_WAVE = {
    "01": "B", "02": "B", "03": "B", "04": "B", "08": "B", "09": "B", "11": "B", "12": "B", "13": "B",
    "07": "C", "14": "C",
    "05": "D", "06": "D",
    "15": "E", "16": "E",
}
# Folder order inside a wave's queue (mirrors the "Start with" column of the suggested order).
FOLDER_PRIORITY = ["09", "04", "01", "03", "02", "08", "11", "05", "12", "13", "07", "14", "06", "15", "16"]
TASK_WAVE = {  # account essentials left over from wave A
    "I-05.02": "B", "I-05.03": "B", "I-05.04": "B", "I-05.09": "B", "I-05.10": "B",
}
WAVE_MARKER_RE = re.compile(r"<!--\s*auto-wave:\s*([A-E])\s*-->")
CONVENTIONS_MARKER = "<!-- conventions -->"
QUEUE_LIMIT = 15


def _deps(task: dict) -> list[str]:
    return re.findall(r"I-\d{2}\.\d{2}", task.get("Depends on", ""))


def _optional(task: dict) -> bool:
    return "ongoing" in task.get("Estimate", "").lower() or "optional" in task["title"].lower()


def assign_waves(tasks: dict[str, dict]) -> dict[str, str]:
    waves: dict[str, str] = {}

    def wave_of(tid: str, seen=()) -> str:
        if tid in waves:
            return waves[tid]
        task = tasks.get(tid)
        if task is None or tid in seen:
            return "A"
        wave = TASK_WAVE.get(tid) or FOLDER_WAVE.get(tid[2:4], "E")
        for dep in _deps(task):
            dep_wave = wave_of(dep, seen + (tid,))
            if WAVE_ORDER.index(dep_wave) > WAVE_ORDER.index(wave):
                wave = dep_wave
        waves[tid] = wave
        return wave

    for tid in tasks:
        wave_of(tid)
    return waves


def wave_complete(wave: str, tasks: dict[str, dict], waves: dict[str, str]) -> bool:
    return all(t["status_icon"] == "✅" or _optional(t)
               for tid, t in tasks.items() if waves[tid] == wave)


def _ready(task: dict, tasks: dict[str, dict]) -> bool:
    return task["status_icon"] != "✅" and all(
        tasks.get(d, {}).get("status_icon") == "✅" for d in _deps(task))


def _sort_key(task: dict):
    folder = task["id"][2:4]
    pri = FOLDER_PRIORITY.index(folder) if folder in FOLDER_PRIORITY else 99
    return (task["status_icon"] not in ("🟨", "🟥"), pri, task["id"])


def generate_next(wave: str | None, tasks: dict[str, dict], waves: dict[str, str], base: Path,
                  conventions: str, finished: str | None) -> str:
    import datetime
    today = datetime.date.today().isoformat()
    out = []
    if wave is None:
        out += ["### All waves complete", "", "<!-- auto-wave: E -->", "",
                f"_Generated by `sync-progress.py`._ Every required task is ✅. "
                "Remaining optional/ongoing tasks:", ""]
        out += [f"- {t['id']} · {t['title']}" for t in sorted(tasks.values(), key=_sort_key)
                if t["status_icon"] != "✅"] or ["- none"]
    else:
        scope = [t for tid, t in tasks.items() if waves[tid] == wave]
        todo = [t for t in scope if t["status_icon"] != "✅"]
        ready = sorted((t for t in todo if _ready(t, tasks)), key=_sort_key)
        later = WAVE_ORDER[WAVE_ORDER.index(wave):]
        out += [f"### Next up: Wave {wave} ({WAVE_NAMES[wave]})", "", f"<!-- auto-wave: {wave} -->", "",
                f"_Generated by `sync-progress.py`"
                + (f" because wave {finished} is complete" if finished else "")
                + ". It is regenerated automatically when this wave is done; until then you may edit "
                  "the queue by hand (keep the `auto-wave` marker)._", "",
                f"**Status:** wave {wave} has {len(scope) - len(todo)}/{len(scope)} tasks ✅, "
                f"{len(ready)} ready to start, {len(todo) - len(ready)} waiting on dependencies.", "",
                "**Work queue (dependencies ✅), in suggested order:**", ""]
        for i, t in enumerate(ready[:QUEUE_LIMIT], 1):
            rel = t["file"].relative_to(base).as_posix()
            note = " _(optional)_" if _optional(t) else ""
            out.append(f"{i}. {t['status_icon']} [{t['id']} · {t['title']}]({rel}) ({t.get('Estimate', '?')}){note}")
        if len(ready) > QUEUE_LIMIT:
            out.append(f"\n…and {len(ready) - QUEUE_LIMIT} more ready tasks in this wave (see the tables below).")
        carry = sorted((t for tid, t in tasks.items() if t["status_icon"] != "✅" and waves[tid] not in later),
                       key=_sort_key)
        if carry:
            out += ["", "**Still open from earlier waves** (optional/ongoing):", ""]
            out += [f"- {t['id']} · {t['title']}" for t in carry]
        out += ["", "Before starting a task: open it, check *Depends on*, read *Resume notes*. "
                "After it: update the task file and rerun `sync-progress.py`."]
    out += ["", CONVENTIONS_MARKER, conventions.strip() if conventions.strip() else "**Working conventions:** —"]
    return "\n".join(out) + "\n"


def refresh_next(base: Path, all_tasks: list[dict]) -> None:
    """Regenerate NEXT.md when the wave it describes is complete (or when it has no marker yet)."""
    path = base / "NEXT.md"
    tasks = {t["id"]: t for t in all_tasks if t["id"].startswith("I-")}
    if not tasks:
        return
    waves = assign_waves(tasks)
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    marker = WAVE_MARKER_RE.search(text)
    current = marker.group(1) if marker else None
    if current and not wave_complete(current, tasks, waves):
        return
    if current and current == "E" and text.startswith("### All waves complete"):
        return
    conventions = text.rsplit(CONVENTIONS_MARKER, 1)[1] if CONVENTIONS_MARKER in text else ""
    nxt = next((w for w in WAVE_ORDER if not wave_complete(w, tasks, waves)), None)
    if text:
        history = base / "NEXT-history"
        history.mkdir(exist_ok=True)
        (history / f"NEXT-wave-{current or 'unmarked'}.md").write_text(text, encoding="utf-8")
    path.write_text(generate_next(nxt, tasks, waves, base, conventions, current), encoding="utf-8")
    print(f"{base.name}/NEXT.md regenerated for wave {nxt or 'none (all done)'}")


def parse_task(path: Path) -> dict:
    meta = {"file": path, "id": "?", "title": path.stem}
    done = total = 0
    in_tracker = False
    for line in path.read_text(encoding="utf-8").splitlines():
        m = TITLE_RE.match(line)
        if m:
            meta["id"], meta["title"] = m.group(1), m.group(2)
            continue
        m = ROW_RE.match(line)
        if m:
            meta[m.group(1)] = m.group(2)
            continue
        if line.startswith("## "):
            in_tracker = line.strip().lower().startswith("## progress tracker")
            continue
        if in_tracker:
            b = BOX_RE.match(line)
            if b:
                total += 1
                done += b.group(1).lower() == "x"
    meta["done"], meta["total"] = done, total
    status = meta.get("Status", "⬜")
    meta["status_icon"] = next((s for s in STATUS_ORDER if status.startswith(s)), "⬜")
    return meta


def est_days(text: str) -> float:
    m = re.match(r"\s*([\d.]+)", text or "")
    return float(m.group(1)) if m else 0.0


def build(group: str) -> str:
    base = ROOT / group
    cfg = GROUPS[group]
    folders = sorted(p for p in base.iterdir() if p.is_dir() and p.name != "NEXT-history")
    data = {f.name: [parse_task(p) for p in sorted(f.glob("*.md"))] for f in folders}

    out = [f"# {cfg['title']}", ""]
    out.append(cfg["blurb"])
    out.append("")
    out.append(
        "> Generated by `../sync-progress.py` from the task files (plus the hand-written `NEXT.md`). **Update the task file** "
        "(Status row + checkboxes + Resume notes), then rerun the script. Don't edit the tables below by hand."
    )
    out.append("")
    out.append("**Legend:** ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done  ")
    out.append("**Types:** Story = clear user value · Task = implementation detail · Technical = infra/tooling · UX = design/style/theme/a11y")
    out.append("")

    # Summary
    all_tasks = [t for ts in data.values() for t in ts]
    out.append("## Summary")
    out.append("")
    out.append("| Folder | Tasks | ✅ | 🟨 | 🟥 | ⬜ | Steps done | Est. dev-days |")
    out.append("|--------|------:|---:|---:|---:|---:|-----------:|--------------:|")
    for name, ts in data.items():
        c = {s: sum(t["status_icon"] == s for t in ts) for s in STATUS_ORDER}
        steps = f"{sum(t['done'] for t in ts)}/{sum(t['total'] for t in ts)}"
        est = sum(est_days(t.get("Estimate", "")) for t in ts)
        out.append(
            f"| [{name}](#{name}) | {len(ts)} | {c['✅']} | {c['🟨']} | {c['🟥']} | {c['⬜']} | {steps} | {est:g} |"
        )
    c = {s: sum(t["status_icon"] == s for t in all_tasks) for s in STATUS_ORDER}
    steps = f"{sum(t['done'] for t in all_tasks)}/{sum(t['total'] for t in all_tasks)}"
    est = sum(est_days(t.get("Estimate", "")) for t in all_tasks)
    out.append(f"| **Total** | **{len(all_tasks)}** | {c['✅']} | {c['🟨']} | {c['🟥']} | {c['⬜']} | {steps} | **{est:g}** |")
    out.append("")

    # Resume pointer
    active = [t for t in all_tasks if t["status_icon"] in ("🟨", "🟥")]
    out.append("## Resume here")
    out.append("")
    if active:
        out.append("Tasks currently in progress or blocked (open the file and read **Resume notes** first):")
        out.append("")
        for t in active:
            rel = t["file"].relative_to(base).as_posix()
            out.append(f"- {t['status_icon']} [{t['id']} · {t['title']}]({rel}) ({t['done']}/{t['total']} steps)")
    else:
        out.append("Nothing in progress. Pick the next ⬜ task from the suggested order below whose dependencies are ✅.")
    out.append("")
    out.append("How to resume a task: open its file → read the *Resume notes* → continue from the first unchecked step "
               "in *Progress tracker* → when pausing, tick finished steps, set **Status**, write Resume notes, "
               "and rerun `sync-progress.py`.")
    out.append("")
    # Next-wave queue + working conventions: hand-edited, regenerated when its wave is done.
    if group == "Decomposition-internal":
        refresh_next(base, all_tasks)
    notes = base / "NEXT.md"
    if notes.is_file():
        out.append(notes.read_text(encoding="utf-8").rstrip())
        out.append("")
    out.append(ORDER_NOTES[group])

    for name, ts in data.items():
        out.append(f"## {name}")
        out.append("")
        out.append("| ID | Task | Type | Est. | Depends on | Steps | Status |")
        out.append("|----|------|------|-----:|------------|------:|--------|")
        for t in ts:
            rel = t["file"].relative_to(base).as_posix()
            status = t.get("Status", "⬜ Not started")
            out.append(
                f"| {t['id']} | [{t['title']}]({rel}) | {t.get('Type', '')} | {t.get('Estimate', '')} "
                f"| {t.get('Depends on', '—')} | {t['done']}/{t['total']} | {status} |"
            )
        out.append("")
    return "\n".join(out)


def main() -> None:
    for group in GROUPS:
        if not (ROOT / group).is_dir():
            continue
        (ROOT / group / "PROGRESS.md").write_text(build(group) + "\n", encoding="utf-8")
        print(f"updated {group}/PROGRESS.md")


if __name__ == "__main__":
    main()
