"""B-123: scripts/prune_images.sh keeps the newest KEEP tags and every image a container uses, removes the rest.

A fake `docker` on PATH reads its images and containers from a JSON file and logs every call.
"""
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPT = ROOT / "scripts" / "prune_images.sh"

FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.environ["FAKE_DOCKER_STATE"]))
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\n")
args = sys.argv[1:]
if args[:2] == ["ps", "-aq"]:
    print("\n".join(state["containers"]))
elif args[0] == "inspect":
    for cid in args[3:]:
        print(state["containers"][cid])
elif args[:2] == ["image", "ls"] and args[-1] == "{{.Repository}}":
    print("\n".join(i["repo"] for i in state["images"]))
elif args[:2] == ["image", "ls"]:
    for i in state["images"]:
        if i["repo"] == args[-1]:
            print(f'{i["created"]}|{i["tag"]}|{i["id"]}')
elif args[:2] == ["image", "rm"]:
    sys.exit(1 if args[2] in state.get("rm_fails", []) else 0)
'''


def image(repo, tag, n):  # n: day of the month, so a higher n is newer
    return {"repo": repo, "tag": tag, "id": f"sha256:{repo}{n}", "created": f"2026-12-{n:02d} 10:00:00 +0000 UTC"}


def run(tmp_path, images, containers=None, rm_fails=(), **env_extra):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    docker = bin_dir / "docker"
    docker.write_text(FAKE_DOCKER.replace("#!/usr/bin/env python3", f"#!{sys.executable}", 1))
    docker.chmod(docker.stat().st_mode | stat.S_IEXEC)
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"images": images, "containers": containers or {}, "rm_fails": list(rm_fails)}))
    log = tmp_path / "docker.log"
    log.write_text("")
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "FAKE_DOCKER_STATE": str(state),
           "FAKE_DOCKER_LOG": str(log), **env_extra}
    result = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, timeout=60)
    calls = log.read_text().splitlines()
    return result, [c.split()[2] for c in calls if c.startswith("image rm ")], calls


pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="bash script")


def test_keeps_newest_three_tags_per_repository_and_removes_older(tmp_path):
    images = [image("coresync-api", f"t{n}", n) for n in range(1, 6)] + [image("coresync-web", "w1", 1)]
    result, removed, calls = run(tmp_path, images)
    assert result.returncode == 0, result.stderr
    assert sorted(removed) == ["coresync-api:t1", "coresync-api:t2"]
    assert "image prune -f" in calls
    assert "builder prune -f --filter until=168h" in calls
    assert not [c for c in calls if "volume" in c or c.startswith(("rm ", "container", "system"))]


def test_two_tags_of_one_image_count_as_one_release(tmp_path):
    images = [image("coresync-api", f"t{n}", n) for n in range(1, 6)]
    images.insert(0, {**image("coresync-api", "latest", 5)})                     # same id as t5
    result, removed, _ = run(tmp_path, images)
    assert result.returncode == 0, result.stderr
    assert sorted(removed) == ["coresync-api:t1", "coresync-api:t2"]


def test_never_removes_an_image_a_container_uses(tmp_path):
    images = [image("coresync-worker", f"t{n}", n) for n in range(1, 6)]
    result, removed, _ = run(tmp_path, images, containers={"c1": "sha256:coresync-worker1"})
    assert result.returncode == 0, result.stderr
    assert removed == ["coresync-worker:t2"]
    assert "keep coresync-worker:t1 (used by a container)" in result.stdout


def test_dry_run_removes_and_prunes_nothing(tmp_path):
    images = [image("coresync-api", f"t{n}", n) for n in range(1, 6)]
    result, removed, calls = run(tmp_path, images, DRY_RUN="1")
    assert result.returncode == 0, result.stderr
    assert removed == [] and not [c for c in calls if "prune" in c]
    assert "would remove coresync-api:t1" in result.stdout and "would remove 2 tag(s)" in result.stdout


def test_other_repositories_and_dangling_tags_are_left_alone(tmp_path):
    images = ([image("mongo", f"m{n}", n) for n in range(1, 6)]
              + [image("ghcr.io/org/coresync-web", f"t{n}", n) for n in range(1, 5)]
              + [{**image("coresync-api", "<none>", 9)}])
    result, removed, _ = run(tmp_path, images, KEEP="2")
    assert result.returncode == 0, result.stderr
    assert sorted(removed) == ["ghcr.io/org/coresync-web:t1", "ghcr.io/org/coresync-web:t2"]


def test_a_failed_removal_is_reported_and_the_run_goes_on(tmp_path):
    images = [image("coresync-api", f"t{n}", n) for n in range(1, 6)]
    result, removed, calls = run(tmp_path, images, rm_fails=["coresync-api:t2"])
    assert result.returncode == 0, result.stderr
    assert sorted(removed) == ["coresync-api:t1", "coresync-api:t2"]
    assert "could not remove coresync-api:t2, kept" in result.stderr
    assert "image prune -f" in calls


@pytest.mark.parametrize("keep", ["0", "two", "-1"])
def test_rejects_a_bad_keep(tmp_path, keep):
    result, removed, _ = run(tmp_path, [image("coresync-api", "t1", 1)], KEEP=keep)
    assert result.returncode == 2 and removed == []
