"""The hook suite must report the hook's behaviour, not the host's settings.

An operator may legitimately run with CHWEZI_GATEGUARD=off. On 2026-12-22 that
setting leaked into the suite and 44 of 61 cases failed although the hook was
sound.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOST_SETTINGS = {
    "CHWEZI_GATEGUARD": "off",
    "CHWEZI_GATE_EXTRA_PATTERNS": "git status",
    "CLAUDE_PLUGIN_OPTION_HOOKS_ENABLED": "false",
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "remote.origin.mirror",
    "GIT_CONFIG_VALUE_0": "true",
}


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_host_settings_do_not_change_hook_results():
    result = subprocess.run(
        ["node", "hooks/test-destructive-bash-gate.js"],
        cwd=ROOT,
        env={**os.environ, **HOST_SETTINGS},
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    failures = [line for line in result.stdout.splitlines() if line.startswith("FAIL")]
    assert failures == []
    assert result.returncode == 0
