"""Lockfile check for `make check` (I-12.16): every `name==version` pinned in requirements*.txt must appear with the
same version, with hashes, in the matching .lock (regenerate with `make lock` after changing a requirement)."""
import re
import sys
from pathlib import Path

PAIRS = (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock"),
         ("requirements-embeddings.txt", "requirements-embeddings.lock"),   # worker image, I-03.18
         ("requirements-onnx.txt", "requirements-onnx.lock"),               # API image, I-16.12
         ("requirements-onnx-export.txt", "requirements-onnx-export.lock"))  # build stage, I-16.12
OPTIONAL = {"requirements-embeddings.txt", "requirements-onnx.txt", "requirements-onnx-export.txt"}   # where they exist
PIN = re.compile(r"^([A-Za-z0-9_.\-]+)(?:\[[^\]]*\])?==(\S+)")


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def pins(path):
    out = {}
    for line in Path(path).read_text().splitlines():
        match = PIN.match(line.split("#")[0].strip())
        if match:
            out[norm(match.group(1))] = match.group(2)
    return out


def problems(root):
    found = []
    for req, lock in PAIRS:
        if req in OPTIONAL and not (root / req).exists():
            continue
        lock_path = root / lock
        if not lock_path.exists():
            found.append(f"{lock} is missing")
            continue
        text = lock_path.read_text()
        locked = pins(lock_path)
        for name, version in pins(root / req).items():
            if locked.get(name) != version:
                found.append(f"{req}: {name}=={version} but {lock} has {locked.get(name) or 'nothing'}")
        if "--hash=sha256:" not in text:
            found.append(f"{lock} has no hashes")
    return found


def main(root="."):
    found = problems(Path(root))
    for line in found:
        print(f"✘ {line}")
    if found:
        print("Run 'make lock' to regenerate the hashed lockfiles.")
    return 1 if found else 0


if __name__ == "__main__":   # pragma: no cover
    sys.exit(main(*(sys.argv[1:] or ["."])))
