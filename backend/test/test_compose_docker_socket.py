"""SF-045: no container but the read-only Docker API proxy holds the Docker socket, and none mounts the host's root
filesystem with capabilities. The Docker socket is root on the host, read-only bind mount or not."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PROXY = "docker-socket-proxy"


def _load(name):
    class Loader(yaml.SafeLoader):
        pass

    def tagged(loader, suffix, node):
        if isinstance(node, yaml.MappingNode):
            return loader.construct_mapping(node, deep=True)
        if isinstance(node, yaml.SequenceNode):
            return loader.construct_sequence(node, deep=True)
        return loader.construct_scalar(node)

    Loader.add_multi_constructor("!", tagged)
    return yaml.load((ROOT / name).read_text(encoding="utf-8"), Loader=Loader)


def _mounts(service):
    return [v if isinstance(v, str) else f"{v.get('source')}:{v.get('target')}" for v in service.get("volumes") or []]


def test_only_the_api_proxy_holds_the_docker_socket():
    for name in ("docker-compose.yml", "docker-compose.prod.yml"):
        for service_name, service in _load(name)["services"].items():
            if service_name == PROXY:
                continue
            for mount in _mounts(service):
                source = mount.split(":")[0]
                assert "docker.sock" not in mount and source.rstrip("/") not in ("/var/run", "/run"), (name, service_name)


def test_the_proxy_is_read_only_and_isolated():
    compose = _load("docker-compose.yml")
    proxy = compose["services"][PROXY]
    assert _mounts(proxy) == ["/var/run/docker.sock:/var/run/docker.sock:ro"]
    env = proxy["environment"]
    assert env["POST"] == "0" and env["CONTAINERS"] == "1"
    assert all(env.get(k, "0") == "0" for k in ("EXEC", "IMAGES", "VOLUMES", "NETWORKS", "SECRETS", "BUILD", "SERVICES"))
    assert proxy["networks"] == ["docker-api"] and compose["networks"]["docker-api"]["internal"] is True
    assert proxy["cap_drop"] == ["ALL"] and proxy["read_only"] is True
    assert "@sha256:" in proxy["image"]


def test_cadvisor_reads_docker_through_the_proxy_without_host_root():
    cadvisor = _load("docker-compose.yml")["services"]["cadvisor"]
    assert f"--docker=tcp://{PROXY}:2375" in cadvisor["command"]
    assert all(not m.startswith("/:") for m in _mounts(cadvisor))
    assert cadvisor["cap_drop"] == ["ALL"] and "docker-api" in cadvisor["networks"]
