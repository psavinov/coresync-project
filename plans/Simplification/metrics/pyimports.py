"""Backend import graph (static, module level and function level): cycles between top-level packages and modules,
fan-in / fan-out per module. Usage: python pyimports.py backend/src > py-imports.json"""
import ast
import warnings
import json
import os
import sys

warnings.simplefilter("ignore", SyntaxWarning)
ROOT = sys.argv[1]
SKIP = {"migrations", "__pycache__", "frontend", "compiled", "data"}


def modules():
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            if f.endswith(".py"):
                rel = os.path.relpath(os.path.join(d, f), ROOT)[:-3].replace(os.sep, ".")
                yield (rel[:-9] if rel.endswith(".__init__") else rel), os.path.join(d, f)


mods = dict(modules())
names = set(mods)


def resolve(name):
    while name and name not in names:
        name = name.rpartition(".")[0]
    return name or None


graph, lazy, eager = {}, {}, {}


def eager_names(tree):
    """Modules imported outside any function body."""
    found, todo = set(), list(tree.body)
    while todo:
        node = todo.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Import):
            found.update(r for r in (resolve(a.name) for a in node.names) if r)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.update(r for r in [resolve(node.module)] + [resolve(f"{node.module}.{a.name}") for a in node.names] if r)
        todo.extend(ast.iter_child_nodes(node))
    return found


for mod, path in mods.items():
    tree = ast.parse(open(path, encoding="utf-8").read())
    deps, lazy_deps = set(), set()
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Import):
            targets = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            targets = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
        for t in targets:
            r = resolve(t)
            if r and r != mod:
                deps.add(r)
    # imports inside functions count as "lazy" (often used to dodge a cycle)
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for node in ast.walk(fn):
                if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    r = resolve(node.module)
                    if r and r != mod:
                        lazy_deps.add(r)
                elif isinstance(node, ast.Import):
                    for a in node.names:
                        r = resolve(a.name)
                        if r and r != mod:
                            lazy_deps.add(r)
    graph[mod] = sorted(deps)
    lazy[mod] = sorted(lazy_deps)
    eager[mod] = sorted(deps - (lazy_deps - eager_names(tree)))


def sccs(g):
    index, low, stack, on, out, i = {}, {}, [], set(), [], [0]

    def visit(v):
        index[v] = low[v] = i[0]; i[0] += 1; stack.append(v); on.add(v)
        for w in g.get(v, ()):
            if w not in index:
                visit(w); low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop(); on.discard(w); comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))
    sys.setrecursionlimit(10000)
    for v in g:
        if v not in index:
            visit(v)
    return out


top = {}
for m, ds in eager.items():
    a = m.split(".")[0]
    top.setdefault(a, set()).update(d.split(".")[0] for d in ds if d.split(".")[0] != a)
fan_in = {m: 0 for m in graph}
for m, ds in graph.items():
    for d in ds:
        fan_in[d] = fan_in.get(d, 0) + 1
json.dump({
    "modules": len(graph),
    "module_cycles_eager": sccs(eager),
    "module_cycles_incl_lazy": sccs(graph),
    "package_cycles_eager": sccs({k: sorted(v) for k, v in top.items()}),
    "lazy_imports": sum(len(v) for v in lazy.values()),
    "fan_in_top": sorted(fan_in.items(), key=lambda x: -x[1])[:20],
    "fan_out_top": sorted(((m, len(d)) for m, d in graph.items()), key=lambda x: -x[1])[:20],
}, sys.stdout, indent=1)
