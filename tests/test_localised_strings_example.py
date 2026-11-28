import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / (
    "skills/frontend-ux/ux-content-strategy/references/ux-writing"
)
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="Node Intl runtime unavailable")


def run_example(file, release=False):
    command = [NODE, str(EXAMPLES / "inspect-locales.mjs"), str(file)]
    if release:
        command.append("--release")
    return subprocess.run(command, capture_output=True, encoding="utf-8", timeout=30)


def test_draft_preview_and_release():
    fixture = EXAMPLES / "message-fixture.json"
    preview = run_example(fixture)
    assert preview.returncode == 0, preview.stderr
    assert "{count}" in json.loads(preview.stdout)["pseudo"]["list.rows"]
    release = run_example(fixture, release=True)
    assert release.returncode == 1, release.stderr
    assert len(json.loads(release.stdout)["findings"]) == 10


def test_signed_and_changed_variants(tmp_path):
    data = json.loads((EXAMPLES / "message-fixture.json").read_text(encoding="utf-8"))
    source = data["messages"][0]["source"]
    for locale, branches in data["messages"][0]["drafts"].items():
        for variant in branches.values():
            variant["signoff"] = {
                "state": "reviewed", "by": "Fixture signer", "locale": locale,
                "sourceHash": hashlib.sha256(source.encode()).hexdigest(),
                "hash": hashlib.sha256(variant["text"].encode()).hexdigest(),
            }
    file = tmp_path / "fixture.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    assert run_example(file, release=True).returncode == 0
    data["messages"][0]["source"] = "Visible rows: {count}"
    file.write_text(json.dumps(data), encoding="utf-8")
    changed_source = run_example(file, release=True)
    assert changed_source.returncode == 1
    assert len(json.loads(changed_source.stdout)["findings"]) == 10
    data["messages"][0]["source"] = source
    fr = data["messages"][0]["drafts"]["fr-RW"]
    fr["one"]["text"] = "Ligne : {id}"
    del fr["many"]
    file.write_text(json.dumps(data), encoding="utf-8")
    changed = run_example(file, release=True)
    assert changed.returncode == 1
    assert json.loads(changed.stdout)["findings"] == [
        "list.rows fr-RW: branch mismatch",
        "list.rows fr-RW/one: named slots changed",
        "list.rows fr-RW/one: NOT ASSESSED: native review",
    ]


def test_null_branch_cannot_satisfy_release(tmp_path):
    data = json.loads((EXAMPLES / "message-fixture.json").read_text(encoding="utf-8"))
    data["messages"][0]["drafts"]["fr-RW"]["one"] = None
    file = tmp_path / "fixture.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    changed = run_example(file, release=True)
    assert changed.returncode == 1
    assert "list.rows fr-RW/one: complete variant required" in json.loads(changed.stdout)["findings"]
