"""Production Prometheus and Alertmanager (OB-20): keeps the committed files from drifting.

`make alert-rules-test` runs promtool/amtool on them; the live checks (wrong token, WAL replay, size cap) are in
docs/observability/prometheus-production.md.
"""
import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
MON = ROOT / "monitoring"
TOKEN_FILE = "/run/secrets/metrics_token"
TOKEN_JOBS = {"api", "events", "business"}      # the jobs whose /metrics needs METRICS_TOKEN outside dev mode


def _load(name):
    return yaml.safe_load((MON / name).read_text(encoding="utf-8"))


def _jobs(config):
    return {job["job_name"]: job for job in config["scrape_configs"]}


def _compose_prod():
    class Loader(yaml.SafeLoader):
        pass

    def tagged(loader, suffix, node):
        if isinstance(node, yaml.MappingNode):
            return loader.construct_mapping(node, deep=True)
        if isinstance(node, yaml.SequenceNode):
            return loader.construct_sequence(node, deep=True)
        return loader.construct_scalar(node)

    Loader.add_multi_constructor("!", tagged)
    return yaml.load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"), Loader=Loader)


def test_prod_jobs_equal_the_local_ones_with_the_same_limits_and_keep_lists():
    local, prod = _jobs(_load("prometheus.yml")), _jobs(_load("prometheus.prod.yml"))
    assert set(prod) == set(local)
    for name, job in prod.items():
        for key in ("sample_limit", "label_limit", "metric_relabel_configs", "relabel_configs"):
            assert job.get(key) == local[name].get(key), f"{name}: {key} differs from prometheus.yml"


def test_prod_scrapes_use_the_token_file_where_metrics_need_it():
    prod = _jobs(_load("prometheus.prod.yml"))
    for name, job in prod.items():
        auth = job.get("authorization")
        if name in TOKEN_JOBS:
            assert auth == {"credentials_file": TOKEN_FILE}, f"{name} must send the bearer token from the secret file"
        else:
            assert auth is None, f"{name}: no token expected"
        assert "bearer_token" not in job and "basic_auth" not in job      # never inline credentials


def test_prod_intervals_and_discovery():
    config = _load("prometheus.prod.yml")
    assert config["global"]["scrape_interval"] == "15s" and config["global"]["evaluation_interval"] == "30s"
    prod = _jobs(config)
    assert prod["business"]["scrape_interval"] == "60s" and prod["blackbox"]["scrape_interval"] == "30s"
    for name in ("api", "events", "worker"):                  # scaled tiers are found by DNS, not by a fixed address
        assert prod[name].get("dns_sd_configs") and not prod[name].get("static_configs"), name


def test_prod_prometheus_service_flags_and_secrets():
    service = _compose_prod()["services"]["prometheus"]
    flags = service["command"]
    assert "--storage.tsdb.retention.time=30d" in flags and "--storage.tsdb.retention.size=8GB" in flags
    assert "--storage.tsdb.wal-compression" in flags
    assert "--web.enable-lifecycle=false" in flags and "--web.enable-admin-api=false" in flags
    assert "--web.enable-lifecycle" not in flags and "--web.enable-admin-api" not in flags
    assert service["ports"] == [] or service["ports"] is None or service["ports"] == ""     # `!reset []`: no host port
    assert service["secrets"] == ["metrics_token"]
    assert any(v.startswith("./monitoring/prometheus.prod.yml:/etc/prometheus/prometheus.yml") for v in service["volumes"])
    assert service["read_only"] is True and service["mem_limit"] and service["cpus"]
    assert "metrics_token" in _compose_prod()["secrets"]


def test_disk_alert_uses_the_retention_size():
    alerts = (MON / "alerts.yml").read_text(encoding="utf-8")
    assert "prometheus_tsdb_storage_blocks_bytes / (8 * 1024 * 1024 * 1024)" in alerts     # retention.size = 8GB


def test_alertmanager_production_example():
    example = _load("alertmanager.prod.yml.example")
    assert example["global"]["smtp_auth_password_file"] == "/run/secrets/alertmanager_smtp_password"
    assert "smtp_auth_password" not in example["global"]
    assert example["global"]["smtp_require_tls"] is True
    ops = next(r for r in example["receivers"] if r["name"] == "ops")
    assert all(c["send_resolved"] for c in ops["email_configs"])
    assert any(r["receiver"] == "deadman" and r["matchers"] == ['alertname="Watchdog"'] for r in example["route"]["routes"])
    assert len(example["inhibit_rules"]) >= 3
    service = _compose_prod()["services"]["alertmanager"]
    assert service["secrets"] == ["alertmanager_smtp_password"]


def test_alertmanager_inhibits_name_existing_alerts():
    known = {line.split("alert:")[1].split()[0] for line in (MON / "alerts.yml").read_text(encoding="utf-8").splitlines()
             if "- alert:" in line}
    import re
    for name in ("alertmanager.yml", "alertmanager.prod.yml.example"):
        for rule in _load(name)["inhibit_rules"]:
            for matcher in rule["source_matchers"] + rule["target_matchers"]:
                if matcher.startswith("alertname"):
                    names = re.findall(r"[A-Z][A-Za-z0-9]+", matcher.split("=", 1)[1].replace("~", ""))
                    expanded = {n for n in names if n in known} | {n for n in names for k in known if k.startswith(n)}
                    assert expanded, f"{name}: {matcher} matches no alert in alerts.yml"


@pytest.mark.parametrize("password, starts", [("", False), ("local-mongo-monitor-change-me", False), ("a-real-password", True)])
def test_prod_mongo_refuses_the_local_monitoring_password(password, starts, tmp_path):
    mongo = _compose_prod()["services"]["mongo"]
    assert mongo["environment"]["MONGO_MONITOR_PASSWORD"].startswith("${MONGO_MONITOR_PASSWORD:?")
    stub = tmp_path / "docker-entrypoint.sh"
    stub.write_text('#!/bin/sh\necho "started $*"\n')
    stub.chmod(0o755)
    command = [part.replace("$$", "$") for part in mongo["entrypoint"] + mongo["command"]]
    env = {"PATH": f"{tmp_path}:{os.environ['PATH']}", "MONGO_MONITOR_PASSWORD": password}
    run = subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)
    assert (run.returncode == 0) is starts
    assert run.stdout == ("started mongod\n" if starts else "")
