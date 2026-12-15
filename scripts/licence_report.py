#!/usr/bin/env python3
"""Licence report and third-party notices for what we ship (BR-09).

Shipped code: the SPA's production npm packages (package-lock.json entries not marked dev) and the API image's
Python packages (requirements.lock, plus requirements-embeddings.lock for the embeddings image).

    backend/.venv/bin/python scripts/licence_report.py            # writes frontend/coresync/public/third-party-notices.txt
    backend/.venv/bin/python scripts/licence_report.py --check    # exit 1 on a copyleft or unknown licence, or stale notices

Run it with the backend venv: Python licences come from the installed packages' metadata. Packages that aren't
installed locally (e.g. the embeddings image's torch) are looked up in KNOWN. Weak copyleft (LGPL, MPL) is allowed
for unmodified libraries we only link to; strong copyleft (GPL, AGPL) and unknown licences fail the check unless
listed in REVIEWED with the reason.
"""
import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend" / "coresync"
BACKEND = ROOT / "backend"
OUT = FRONTEND / "public" / "third-party-notices.txt"

STRONG_COPYLEFT = re.compile(r"\b(A?GPL|SSPL|EUPL|CC-BY-SA|OSL)|GNU General Public|Affero", re.I)
# Licences confirmed by hand where package metadata is missing or ambiguous.
# Checked 2026-12-15 from the published wheels (embeddings image only; not installed in the local venv).
KNOWN = {
    "annotated-doc": "MIT", "anyio": "MIT", "fsspec": "BSD-3-Clause", "h11": "MIT", "hf-xet": "Apache-2.0",
    "httpcore2": "BSD-3-Clause", "httpx2": "BSD-3-Clause", "kernels": "Apache-2.0", "mpmath": "BSD-3-Clause",
    "networkx": "BSD-3-Clause", "numpy": "BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0",
    "regex": "Apache-2.0 AND CNRI-Python", "shellingham": "ISC", "sympy": "BSD-3-Clause", "tomlkit": "MIT",
    "tqdm": "MPL-2.0 AND MIT", "truststore": "MIT", "typer": "MIT",
    # well-known, from the projects' LICENSE files (wheels too large to fetch just for metadata)
    "torch": "BSD-3-Clause", "transformers": "Apache-2.0", "tokenizers": "Apache-2.0", "safetensors": "Apache-2.0",
    "huggingface-hub": "Apache-2.0",
}
# Package → why a flagged licence is acceptable.
REVIEWED = {
}


def _lock_names(path):
    return [m.group(1).lower() for m in re.finditer(r"^([A-Za-z0-9_.\-]+)==", path.read_text(), re.M)]


def _py_licence(name):
    if name in KNOWN:
        return KNOWN[name]
    try:
        meta = metadata.metadata(name)
    except metadata.PackageNotFoundError:
        return None
    expr = meta.get("License-Expression")
    if expr:
        return expr
    classifiers = [c.split("::")[-1].strip() for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    if classifiers:
        return " / ".join(classifiers)
    raw = (meta.get("License") or "").strip()
    return raw.splitlines()[0][:80] if raw and raw.upper() != "UNKNOWN" else None


def python_packages():
    rows = {}
    for lock, image in (("requirements.lock", "api"), ("requirements-embeddings.lock", "embeddings")):
        for name in _lock_names(BACKEND / lock):
            if name not in rows:
                rows[name] = {"name": name, "version": _py_version(name, BACKEND / lock), "licence": _py_licence(name),
                              "image": image}
    return sorted(rows.values(), key=lambda r: r["name"])


def _py_version(name, lock):
    m = re.search(rf"^{re.escape(name)}==([^\s\\]+)", lock.read_text(), re.M | re.I)
    return m.group(1) if m else ""


def npm_packages():
    lock = json.loads((FRONTEND / "package-lock.json").read_text())
    rows = []
    for path, entry in lock["packages"].items():
        if not path or entry.get("dev") or entry.get("devOptional"):
            continue
        name = path.split("node_modules/")[-1]
        licence = entry.get("license")
        manifest = FRONTEND / path / "package.json"
        if not licence and manifest.exists():
            data = json.loads(manifest.read_text())
            licence = data.get("license") or (data.get("licenses") or [{}])[0].get("type")
            if isinstance(licence, dict):
                licence = licence.get("type")
        rows.append({"name": name, "version": entry.get("version", ""), "licence": licence})
    return sorted(rows, key=lambda r: r["name"])


def problems(rows):
    out = []
    for r in rows:
        lic = r["licence"]
        if r["name"] in REVIEWED:
            continue
        if not lic:
            out.append(f"{r['name']} {r['version']}: unknown licence")
        elif STRONG_COPYLEFT.search(lic) and not re.search(r"\bOR\b.*\b(MIT|BSD|Apache)", lic):
            out.append(f"{r['name']} {r['version']}: {lic}")
    return out


def notices(npm, py):
    lines = ["CoreSync: third-party software", "",
             "CoreSync uses the open-source software listed below. Each package is the copyright of its authors and is",
             "used under the licence shown. Full licence texts come with each package; ask privacy@coresync.me for a copy.",
             "Generated by scripts/licence_report.py.", "", "Web app (browser)", "-----------------", ""]
    lines += [f"{r['name']} {r['version']}: {r['licence']}" for r in npm]
    lines += ["", "Server", "------", ""]
    lines += [f"{r['name']} {r['version']}: {r['licence']}" for r in py]
    lines += ["", "Data", "----", "",
              "City names: GeoNames (geonames.org), CC BY 4.0",
              "Disposable email domains: github.com/disposable-email-domains/disposable-email-domains, CC0 1.0",
              "Common-password list: zxcvbn frequency lists, MIT", ""]
    return "\n".join(lines)


def main(argv):
    npm, py = npm_packages(), python_packages()
    bad = problems(npm) + problems(py)
    if "--check" in argv:
        if not OUT.exists() or OUT.read_text() != notices(npm, py):
            bad.append(f"{OUT.relative_to(ROOT)} is out of date: run `make licences` and commit it")
        for line in bad:
            print("licence:", line)
        print(f"{len(npm)} npm and {len(py)} Python packages; {len(bad)} to review")
        return 1 if bad else 0
    OUT.write_text(notices(npm, py))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(npm)} npm, {len(py)} Python packages; {len(bad)} to review")
    for line in bad:
        print("  review:", line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
