"""Turn the raw files in metrics/<name>/ into SUMMARY.md (headline numbers + hotspot top 20)."""
import csv
import json
import os
import re
import sys

OUT = sys.argv[1]
J = lambda f: json.load(open(os.path.join(OUT, f)))
T = lambda f: open(os.path.join(OUT, f)).read() if os.path.exists(os.path.join(OUT, f)) else ""
CC_LIMIT = 10                                   # radon "C" and eslint's default threshold start above this

print(f"# Metrics: {os.path.basename(OUT)}\n")
print("```\n" + T("VERSIONS.txt").strip() + "\n```\n")

print("## Size (hand-written code; see SCOPE.md for exclusions)\n\n| Area | Files | Code LOC | Comment LOC |\n|---|--:|--:|--:|")
for r in csv.DictReader(open(os.path.join(OUT, "loc.csv"))):
    print(f"| {r['area']} | {r['files']} | {r['code']} | {r['comment']} |")

# complexity
py = [(b["complexity"], f"{f}:{b['lineno']} {b.get('classname', '') + '.' if b.get('classname') else ''}{b['name']}")
      for f, bl in J("radon-cc.json").items() if isinstance(bl, list) for b in bl]
py_file = {}
for f, bl in J("radon-cc.json").items():
    if isinstance(bl, list):
        py_file[f] = sum(max(0, b["complexity"] - 1) for b in bl if b["type"] != "class")
js, js_file = [], {}
for r in J("eslint-complexity.json"):
    rel = "frontend/coresync/" + r["filePath"].split("/frontend/coresync/")[-1]
    tot = 0
    for m in r["messages"]:
        if m.get("ruleId") == "complexity":
            n = int(re.search(r"complexity of (\d+)", m["message"]).group(1))
            name = re.search(r"^(.*?) has a complexity", m["message"]).group(1)
            js.append((n, f"{rel.split('frontend/coresync/')[1]}:{m['line']} {name}"))
            tot += n - 1
    js_file[rel] = tot
mi = J("radon-mi.json")
mi_low = sorted((v["mi"], f) for f, v in mi.items() if isinstance(v, dict) and "mi" in v)[:10]
print(f"\n## Complexity\n\n- Backend functions with cyclomatic complexity > {CC_LIMIT}: **{sum(c > CC_LIMIT for c, _ in py)}** of {len(py)} "
      f"(> 20: {sum(c > 20 for c, _ in py)}); average {sum(c for c, _ in py) / max(1, len(py)):.2f}")
print(f"- Frontend functions with complexity > {CC_LIMIT}: **{sum(c > CC_LIMIT for c, _ in js)}** of {len(js)} "
      f"(> 20: {sum(c > 20 for c, _ in js)}); average {sum(c for c, _ in js) / max(1, len(js)):.2f}")
for title, rows in (("Backend", py), ("Frontend", js)):
    print(f"\n### {title}: top 30 functions\n\n| CC | Function |\n|--:|---|")
    for c, n in sorted(rows, reverse=True)[:30]:
        print(f"| {c} | `{n}` |")
print("\n### Backend: lowest maintainability index (radon mi)\n\n| MI | File |\n|--:|---|")
for v, f in mi_low:
    print(f"| {v:.1f} | `{f}` |")

# hotspots = churn x complexity
churn = {}
for line in T("churn.txt").splitlines():
    n, f = line.strip().split(" ", 1)
    churn[f] = int(n)
cx = {**py_file, **js_file}
loc = {}
for f in cx:
    try:
        loc[f] = sum(1 for _ in open(os.path.join(os.path.dirname(OUT), *[".."] * 4, f)))
    except OSError:
        loc[f] = 0
hot = sorted(((churn.get(f, 0) * c, churn.get(f, 0), c, loc[f], f) for f, c in cx.items() if c), reverse=True)[:20]
print("\n## Hotspots: churn × complexity, top 20\n\nChurn = commits touching the file; complexity = sum of (CC − 1) over its functions.\n\n"
      "| # | File | Churn | Complexity | Lines | Score |\n|--:|---|--:|--:|--:|--:|")
for i, (s, ch, c, n, f) in enumerate(hot, 1):
    print(f"| {i} | `{f}` | {ch} | {c} | {n} | {s} |")

# duplication
print("\n## Duplication (jscpd, ≥ 60 tokens)\n\n| Scope | Clones | Duplicated lines | % |\n|---|--:|--:|--:|")
for d in ("jscpd-backend", "jscpd-backend-tests", "jscpd-frontend", "jscpd-frontend-tests"):
    p = os.path.join(OUT, d, "jscpd-report.json")
    if os.path.exists(p):
        t = json.load(open(p))["statistics"]["total"]
        print(f"| {d.replace('jscpd-', '')} | {t['clones']} | {t['duplicatedLines']} | {t['percentage']:.2f} |")

# dead code
vul = T("vulture.txt").splitlines()
kn = {}
try:
    k = J("knip.json")
    issues = k.get("issues", [])
    kn = {"unused files": len(k.get("files", [])) or sum(1 for i in issues if i.get("files")),
          "unused exports": sum(len(i.get("exports", [])) for i in issues),
          "unused dependencies": sum(len(i.get("dependencies", [])) + len(i.get("devDependencies", [])) for i in issues),
          "unlisted/unresolved": sum(len(i.get("unlisted", [])) + len(i.get("unresolved", [])) for i in issues)}
except Exception as e:                                                       # noqa: BLE001
    kn = {"knip": f"not available ({type(e).__name__})"}
print(f"\n## Dead-code candidates (unverified)\n\n- vulture (≥ 60 % confidence): **{len(vul)}** candidates "
      f"({sum('100% confidence' in l for l in vul)} at 100 %, {sum('unused import' in l for l in vul)} unused imports)")
print("- knip: " + ", ".join(f"{k}: **{v}**" for k, v in kn.items()))

# imports
pi = J("py-imports.json")
mc = J("madge-circular.json") if T("madge-circular.json").strip() else []
mg = J("madge-graph.json") if T("madge-graph.json").strip() else {}
fan_in = {}
for f, deps in mg.items():
    for d in deps:
        fan_in[d] = fan_in.get(d, 0) + 1
print(f"\n## Import graph\n\n- Backend: {pi['modules']} modules · module cycles (top-level imports): **{len(pi['module_cycles_eager'])}** "
      f"· cycles counting function-level imports: {len(pi['module_cycles_incl_lazy'])} "
      f"(largest {max([len(c) for c in pi['module_cycles_incl_lazy']] or [0])} modules) · function-level imports: {pi['lazy_imports']} "
      f"· packages in one top-level cycle: {max([len(c) for c in pi['package_cycles_eager']] or [0])}")
print(f"- Frontend: {len(mg)} modules · circular chains: **{len(mc)}**")
print("- Backend fan-in top 5: " + ", ".join(f"`{m}` {n}" for m, n in pi["fan_in_top"][:5]))
print("- Backend fan-out top 5: " + ", ".join(f"`{m}` {n}" for m, n in pi["fan_out_top"][:5]))
print("- Frontend fan-in top 5: " + ", ".join(f"`{m}` {n}" for m, n in sorted(fan_in.items(), key=lambda x: -x[1])[:5]))
print("- Frontend fan-out top 5: " + ", ".join(f"`{m}` {len(d)}" for m, d in sorted(mg.items(), key=lambda x: -len(x[1]))[:5]))

# build + timing
def secs(f):
    m = re.search(r"([\d.]+)", T(f))
    return f"{float(m.group(1)):.1f} s" if m else "n/a"
files = [l.split("\t") for l in T("build-files.tsv").splitlines() if l]
js_gz = sum(int(g) for _, g, f in files if f.endswith(".js"))
css_gz = sum(int(g) for _, g, f in files if f.endswith(".css"))
print(f"\n## Build and runtime\n\n- Budget line: `{T('build-budget.txt').strip()}`")
print(f"- All emitted JS {js_gz / 1024:.1f} KB gzip in {sum(f.endswith('.js') for *_, f in files)} files · CSS {css_gz / 1024:.1f} KB gzip")
print("- Largest chunks (gzip): " + ", ".join(f"`{f[2:]}` {int(g) / 1024:.1f} KB" for _, g, f in sorted(files, key=lambda x: -int(x[1]))[:5]))
print(f"- Backend suite: {secs('time-backend.txt')} ({T('pytest-tail.txt').strip()}) · frontend suite: {secs('time-frontend.txt')} "
      f"({' · '.join(l.strip() for l in T('vitest-tail.txt').splitlines())}) · backend `import app_factory`: {secs('time-import.txt')}")
