"""Routage des PR (`pr-governance.yml`) : exécute le script réellement embarqué dans le workflow."""
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "pr-governance.yml"


def routing_exit_code(base, head):
    job = WORKFLOW.read_text(encoding="utf-8").split("metadata-policy:")[0]
    script = textwrap.dedent(re.search(r"<<'PY'\n(.*?)\n +PY\n", job, re.S).group(1))
    return subprocess.run([sys.executable, "-c", script], capture_output=True,
                          env={**os.environ, "BASE_REF": base, "HEAD_REF": head}).returncode


@pytest.mark.parametrize("base, head", [
    ("beta", "main"),
    ("beta", "release/v1.3.0"),
    ("beta", "release/v10.20.30"),
    ("stable", "beta"),
    ("main", "chore/paquet-public"),
])
def test_routing_accepts(base, head):
    assert routing_exit_code(base, head) == 0


@pytest.mark.parametrize("base, head", [
    ("beta", "release/1.3.0"),
    ("beta", "release/v1.3"),
    ("beta", "release/v1.3.0-rc1"),
    ("beta", "release/v1.3.0.1"),
    ("beta", "release/v01.3.0"),
    ("beta", "x/release/v1.3.0"),
    ("beta", "story/release"),
    ("beta", "stable"),
    ("stable", "main"),
    ("stable", "release/v1.3.0"),
    ("main", "release/v1.3.0"),
    ("main", "beta"),
])
def test_routing_rejects(base, head):
    assert routing_exit_code(base, head) == 1
