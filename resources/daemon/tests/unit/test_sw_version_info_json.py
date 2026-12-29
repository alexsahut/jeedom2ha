"""Version annoncée à Home Assistant : une seule définition, lue dans plugin_info/info.json, avec repli sûr."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import discovery.publisher as publisher
import mapping.system_health as system_health
import transport.http_server as http_server
from models.plugin_version import PLUGIN_VERSION, UNKNOWN_VERSION, read_plugin_version

ROOT = Path(__file__).resolve().parents[4]
DAEMON = ROOT / "resources" / "daemon"

PROBE = """
import json
from discovery.publisher import DiscoveryPublisher
from mapping.system_health import SystemHealthEntity, build_system_health_payload
from models.plugin_version import PLUGIN_VERSION
from transport.http_server import _VERSION
bridge = DiscoveryPublisher.build_bridge_payload(PLUGIN_VERSION)
health = build_system_health_payload(SystemHealthEntity("binary_sensor", "daemon_x", "X", "ON", "running"))
print(json.dumps([bridge["device"].get("sw_version"), bridge["origin"]["sw_version"], health["origin"]["sw_version"], _VERSION]))
"""


def test_every_displayed_version_is_the_plugin_version():
    expected = json.loads((ROOT / "plugin_info" / "info.json").read_text(encoding="utf-8"))["pluginVersion"]
    assert PLUGIN_VERSION == expected
    assert {publisher._SW_VERSION, system_health._SW_VERSION, http_server._VERSION} == {expected}


@pytest.mark.parametrize("content", ['{"pluginVersion": null}', '{"pluginVersion": " "}', '{"pluginVersion": 3}', "[]", "{", ""])
def test_unusable_file_falls_back(tmp_path, content):
    path = tmp_path / "info.json"
    path.write_text(content, encoding="utf-8")
    assert read_plugin_version(str(path)) == UNKNOWN_VERSION


def test_missing_or_non_utf8_file_falls_back(tmp_path):
    assert read_plugin_version(str(tmp_path / "absent.json")) == UNKNOWN_VERSION
    path = tmp_path / "info.json"
    path.write_bytes(b"\xff\xfe\x00")
    assert read_plugin_version(str(path)) == UNKNOWN_VERSION


@pytest.mark.parametrize("content, expected", [
    ('{"pluginVersion": "9.8.7"}', ["9.8.7"] * 4),
    ("{", [None] + [UNKNOWN_VERSION] * 3),
    (None, [None] + [UNKNOWN_VERSION] * 3),
])
def test_a_fresh_daemon_follows_info_json_and_never_crashes(tmp_path, content, expected):
    daemon = tmp_path / "resources" / "daemon"
    shutil.copytree(DAEMON, daemon, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    if content is not None:
        (tmp_path / "plugin_info").mkdir()
        (tmp_path / "plugin_info" / "info.json").write_text(content, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(daemon)}
    out = subprocess.run([sys.executable, "-c", PROBE], cwd=daemon, env=env, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == expected
