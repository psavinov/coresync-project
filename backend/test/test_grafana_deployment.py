"""Production Grafana (OB-19): the access model of monitoring/grafana/bootstrap.py and the invariants of the prod config.

The live checks (anonymous → login, Basic auth refused at the edge, lock-out, folder permissions against a throwaway
Grafana) are in docs/observability/grafana.md; these tests keep the committed files from drifting.
"""
import configparser
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
GRAFANA = ROOT / "monitoring" / "grafana"


def _load_bootstrap():
    spec = importlib.util.spec_from_file_location("grafana_bootstrap", GRAFANA / "bootstrap.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bootstrap = _load_bootstrap()


class _ComposeLoader(yaml.SafeLoader):
    """Reads compose files with their `!reset` / `!override` tags (kept as ('!tag', value))."""


def _tagged(loader, suffix, node):
    if isinstance(node, yaml.MappingNode):
        value = loader.construct_mapping(node, deep=True)
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node, deep=True)
    else:
        value = loader.construct_scalar(node)
    return ("!" + suffix, value)


_ComposeLoader.add_multi_constructor("!", _tagged)


def _untag(value):
    return value[1] if isinstance(value, tuple) and len(value) == 2 and str(value[0]).startswith("!") else value


@pytest.fixture(scope="module")
def prod():
    return yaml.load((ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8"), Loader=_ComposeLoader)


@pytest.fixture(scope="module")
def ini():
    parser = configparser.RawConfigParser(strict=True)
    parser.read(GRAFANA / "grafana.prod.ini", encoding="utf-8")
    return parser


ACCESS = {"admins": ["Owner@Example.com"],
          "teams": {"Ops": ["ops@example.com", "both@example.com"], "Security": ["sec@example.com"],
                    "Product": ["pm@example.com", "both@example.com"]}}


@pytest.fixture
def access(tmp_path):
    path = tmp_path / "access.json"
    path.write_text(json.dumps(ACCESS), encoding="utf-8")
    return bootstrap.load_access(path)


def test_roles_owner_admin_ops_security_editor_product_viewer(access):
    assert bootstrap.roles(access) == {"owner@example.com": "Admin", "ops@example.com": "Editor",
                                       "both@example.com": "Editor", "sec@example.com": "Editor",
                                       "pm@example.com": "Viewer"}


def test_role_path_lists_only_known_accounts(access):
    path = bootstrap.role_path(access)
    assert path.startswith("contains(['owner@example.com'], email) && 'Admin'")
    assert "contains(['both@example.com', 'ops@example.com', 'sec@example.com'], email) && 'Editor'" in path
    assert path.endswith("contains(['pm@example.com'], email) && 'Viewer'")
    assert "GrafanaAdmin" not in path      # the owner is an org admin; the server admin is the break-glass account


@pytest.mark.parametrize("bad", [
    {"admins": [], "teams": {}},                                         # nobody could administer
    {"admins": ["o@example.com"], "teams": {"Marketing": ["m@example.com"]}},
    {"admins": ["o@example.com'], email) || 'Admin"], "teams": {}},       # JMESPath injection
    {"admins": ["not-an-email"], "teams": {}},
])
def test_access_file_is_validated(tmp_path, bad):
    path = tmp_path / "access.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError):
        bootstrap.load_access(path)


def test_example_access_file_is_valid():
    bootstrap.load_access(GRAFANA / "access.example.json")


def test_folder_access_follows_the_dashboards_plan():
    ids = {"Ops": 1, "Security": 2, "Product": 3}
    folders = sorted(p.name[:2] for p in (GRAFANA / "dashboards").iterdir() if p.is_dir())
    assert folders == sorted(bootstrap.FOLDER_ACCESS)
    assert {i.get("role") for i in bootstrap.folder_items("00", ids)} == {"Viewer", "Editor"}
    assert bootstrap.folder_items("30", ids) == [{"teamId": 2, "permission": 1}]      # Security only
    assert bootstrap.folder_items("40", ids) == [{"teamId": 3, "permission": 1}]      # Product only
    assert {i["teamId"] for i in bootstrap.folder_items("90", ids)} == {1, 2}
    for prefix in ("10", "20"):
        assert bootstrap.folder_items(prefix, ids) == [{"teamId": 1, "permission": 1}]


class FakeGrafana:
    """Just enough of the Grafana HTTP API for `apply`: teams, members, user lookup, folders and permissions."""

    def __init__(self, users):
        self.users = {email: n for n, email in enumerate(users, start=10)}
        self.teams, self.members = {}, {}
        self.folders = [{"uid": f"f{p}", "title": f"{p}-x"} for p in ("00", "10", "20", "30", "40", "90")]
        self.permissions = {f["uid"]: [{"role": "Viewer", "permission": 1}, {"role": "Editor", "permission": 2}]
                            for f in self.folders}
        self.writes = []

    def call(self, method, path, body=None, ok_missing=False):
        if method != "GET":
            self.writes.append((method, path))
        if path.startswith("/api/teams/search"):
            name = path.split("name=")[1]
            return {"teams": [{"id": i, "name": n} for n, i in self.teams.items() if n == name]}
        if path == "/api/teams" and method == "POST":
            self.teams[body["name"]] = len(self.teams) + 1
            return {"teamId": self.teams[body["name"]]}
        if path.startswith("/api/teams/") and path.endswith("/members"):
            team = int(path.split("/")[3])
            members = self.members.setdefault(team, set())
            if method == "POST":
                members.add(body["userId"])
                return {}
            return [{"userId": uid, "email": e} for e, uid in self.users.items() if uid in members]
        if path.startswith("/api/teams/") and method == "DELETE":
            _, _, _, team, _, uid = path.split("/")
            self.members[int(team)].discard(int(uid))
            return {}
        if path.startswith("/api/users/lookup"):
            email = path.split("loginOrEmail=")[1].replace("%40", "@")
            return {"id": self.users[email]} if email in self.users else None
        if path.startswith("/api/folders?"):
            return self.folders
        if path.endswith("/permissions"):
            uid = path.split("/")[3]
            if method == "POST":
                self.permissions[uid] = body["items"]
                return {}
            return self.permissions[uid]
        raise AssertionError(f"unexpected call {method} {path}")


def test_apply_is_idempotent_and_reports_pending_users(access):
    api = FakeGrafana(["owner@example.com", "ops@example.com", "sec@example.com", "both@example.com"])
    changes, pending = bootstrap.apply(api, access, out=lambda _line: None)
    assert "created team Ops" in changes and "add ops@example.com to Ops" in changes
    assert pending == ["pm@example.com (Product): no Grafana user yet, sign in once and run apply again"]
    security = api.teams["Security"]
    assert api.permissions["f30"] == [{"teamId": security, "permission": 1}]
    assert api.permissions["f40"] == [{"teamId": api.teams["Product"], "permission": 1}]

    api.writes.clear()
    changes, _ = bootstrap.apply(api, access, out=lambda _line: None)
    assert changes == [] and api.writes == []          # second run: nothing to do


def test_apply_removes_members_no_longer_listed_and_dry_run_writes_nothing(access):
    api = FakeGrafana(["owner@example.com", "ops@example.com", "sec@example.com", "both@example.com",
                       "pm@example.com", "gone@example.com"])
    bootstrap.apply(api, access, out=lambda _line: None)
    api.members[api.teams["Ops"]].add(api.users["gone@example.com"])
    api.writes.clear()
    changes, _ = bootstrap.apply(api, access, dry_run=True, out=lambda _line: None)
    assert changes == ["remove gone@example.com from Ops"] and api.writes == []
    bootstrap.apply(api, access, out=lambda _line: None)
    assert api.users["gone@example.com"] not in api.members[api.teams["Ops"]]


def test_prod_grafana_has_no_port_no_secret_in_env_and_runs_the_guard(prod):
    grafana = prod["services"]["grafana"]
    assert _untag(grafana["ports"]) == []
    assert grafana["entrypoint"] == ["/bin/sh", "/etc/grafana/check-prod.sh"]
    env = _untag(grafana["environment"])
    assert isinstance(grafana["environment"], tuple) and grafana["environment"][0] == "!override"   # base env dropped
    assert not [k for k in env if "PASSWORD" in k or "SECRET" in k or k == "GF_AUTH_ANONYMOUS_ENABLED"]
    assert set(grafana["secrets"]) == {"grafana_admin_password", "grafana_secret_key", "grafana_google_client_secret"}
    assert grafana["read_only"] is True and grafana["mem_limit"] == "256m"
    assert "/api/health" in " ".join(grafana["healthcheck"]["test"])
    for name in ("prometheus", "alertmanager"):
        assert _untag(prod["services"][name]["ports"]) == [], name
    published = {n: _untag(s["ports"]) for n, s in prod["services"].items() if s.get("ports") and _untag(s["ports"]) != []}
    # Only the proxy publishes to the network (443 from the base file, 80 here for ACME + redirect); the analytics
    # UIs (Umami, Metabase) are reachable through an SSH tunnel only: bound to the host's loopback.
    exposed = {n: p for n, p in published.items() if n != "proxy" and not all(str(x).startswith("127.0.0.1:") for x in p)}
    assert exposed == {}, exposed


def test_prod_ini_locks_grafana_down(ini):
    expect = {
        ("auth.anonymous", "enabled"): "false", ("users", "allow_sign_up"): "false",
        ("users", "allow_org_create"): "false", ("security", "disable_gravatar"): "true",
        ("security", "cookie_secure"): "true", ("security", "cookie_samesite"): "lax",
        ("security", "strict_transport_security"): "true", ("security", "content_security_policy"): "true",
        ("security", "allow_embedding"): "false", ("security", "disable_brute_force_login_protection"): "false",
        ("snapshots", "external_enabled"): "false", ("public_dashboards", "enabled"): "false",
        ("analytics", "reporting_enabled"): "false", ("analytics", "check_for_updates"): "false",
        ("news", "news_feed_enabled"): "false", ("plugins", "plugin_admin_enabled"): "false",
        ("auth.google", "role_attribute_strict"): "true", ("auth.google", "allow_assign_grafana_admin"): "false",
        ("server", "router_logging"): "true",
    }
    for (section, key), value in expect.items():
        assert ini.get(section, key) == value, f"[{section}] {key}"
    for section, key in (("security", "admin_password"), ("security", "secret_key"), ("auth.google", "client_secret")):
        assert ini.get(section, key).startswith("$__file{/run/secrets/"), f"[{section}] {key} must come from a file"


def test_local_stack_keeps_anonymous_viewer_only_there():
    base = yaml.load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"), Loader=_ComposeLoader)
    env = base["services"]["grafana"]["environment"]
    assert env["GF_AUTH_ANONYMOUS_ENABLED"] == "true" and env["GF_AUTH_ANONYMOUS_ORG_ROLE"] == "Viewer"
    assert "monitoring" in base["services"]["grafana"]["profiles"]
