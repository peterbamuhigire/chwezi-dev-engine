"""Tests for scripts/content_hygiene.py: machine paths, duplicate headings, links, model IDs."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import content_hygiene as ch  # noqa: E402


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# --- machine paths -----------------------------------------------------------------

@pytest.mark.parametrize("line", [
    "Use the engine at `C:\\wamp64\\www\\digital-research-engine`.",
    "Use the engine at `d:/wamp64/www/x`.",
    "Profile `C:\\Users\\Peter\\AppData` is hard-coded.",
    "Copy from /home/peter/work/notes",
    "See [log](/tmp/run/output.log) for detail.",
])
def test_host_specific_paths_are_flagged(tmp_path, line):
    write(tmp_path, "skills/a/SKILL.md", line + "\n")
    findings = ch.check_machine_paths(tmp_path, allowlist=[])
    assert [f[0] for f in findings] == ["machine-path"], line
    assert findings[0][1] == "skills/a/SKILL.md"


@pytest.mark.parametrize("line", [
    "Home folder example /home/you/project and /home/username/app.",
    "Windows example C:\\Users\\username\\Documents.",
    "Teaching path /Users/alice/Desktop/report.pdf.",
    "Relative <project>/public/api/ is fine and so is engine-name/skills/x.",
    "Link to [site](https://example.org/tmp/x) and [local](references/a.md).",
])
def test_examples_and_relative_paths_are_not_flagged(tmp_path, line):
    write(tmp_path, "skills/a/SKILL.md", line + "\n")
    assert ch.check_machine_paths(tmp_path, allowlist=[]) == []


def test_dated_records_fixtures_and_changelog_are_out_of_scope(tmp_path):
    bad = "C:\\wamp64\\www\\x\n"
    for rel in ("docs/audits/2026/a.md", "docs/updates/a.md", "tests/fixtures/a.md", "CHANGELOG.md", "benchmarks/a.md"):
        write(tmp_path, rel, bad)
    assert ch.check_machine_paths(tmp_path, allowlist=[]) == []
    write(tmp_path, "docs/kaizen/2026-10-engine-kaizen-pass-2/a.md", bad)
    assert len(ch.check_machine_paths(tmp_path, allowlist=[])) == 1


def test_allowlist_needs_path_contains_and_reason(tmp_path):
    write(tmp_path, "skills/a/SKILL.md", "Layout C:\\wamp64\\www\\{project}\\\n")
    entry = {"path": "skills/a/SKILL.md", "contains": "{project}", "reason": "documented WAMP layout"}
    assert ch.check_machine_paths(tmp_path, allowlist=[entry]) == []
    gates = tmp_path / "docs/quality-gates"
    gates.mkdir(parents=True)
    (gates / "machine-path-allowlist.yml").write_text("allow:\n  - path: skills/a/SKILL.md\n    contains: x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ch.check_machine_paths(tmp_path)


def test_repository_has_no_machine_specific_paths_in_active_content():
    assert ch.check_machine_paths(ROOT) == []


# --- duplicate headings --------------------------------------------------------------

SKILL = "---\nname: x\ndescription: d\n---\n\n# X\n\n## Use When\n\n- a\n\n## References\n\n- one\n\n```md\n## References\n```\n"


def test_duplicate_h2_outside_code_fences_is_found(tmp_path):
    write(tmp_path, "skills/a/SKILL.md", SKILL)
    assert ch.duplicate_headings(tmp_path) == {}
    write(tmp_path, "skills/b/SKILL.md", SKILL + "\n## references\n\n- two\n")
    assert ch.duplicate_headings(tmp_path) == {"skills/b/SKILL.md": ["references"]}


def test_new_duplicate_fails_and_fixed_baseline_entry_must_be_removed(tmp_path):
    write(tmp_path, "skills/b/SKILL.md", SKILL + "\n## References\n\n- two\n")
    baseline = tmp_path / "docs/quality-gates/duplicate-heading-baseline.json"
    write(tmp_path, "docs/quality-gates/duplicate-heading-baseline.json", json.dumps({"skills": {}}))
    findings = ch.check_duplicate_headings(tmp_path, baseline)
    assert [f[0] for f in findings] == ["duplicate-heading"]
    baseline.write_text(json.dumps({"skills": {"skills/b/SKILL.md": ["references"]}}), encoding="utf-8")
    assert ch.check_duplicate_headings(tmp_path, baseline) == []
    write(tmp_path, "skills/b/SKILL.md", SKILL)  # the duplicate is fixed
    findings = ch.check_duplicate_headings(tmp_path, baseline)
    assert [f[0] for f in findings] == ["duplicate-heading-baseline"]


def test_repository_duplicate_headings_match_the_recorded_baseline():
    assert ch.check_duplicate_headings(ROOT) == []
    recorded = json.loads((ROOT / "docs/quality-gates/duplicate-heading-baseline.json").read_text(encoding="utf-8"))["skills"]
    assert recorded == ch.duplicate_headings(ROOT)


# --- broken links --------------------------------------------------------------------

def test_broken_relative_links_are_found_and_placeholders_and_urls_are_ignored(tmp_path):
    write(tmp_path, "skills/a/SKILL.md", "---\nname: a\ndescription: d\n---\n[ok](references/r.md) [gone](references/missing.md#x) [web](https://e.org/x) [tpl](references/<topic>.md) [anchor](#top)\n")
    write(tmp_path, "skills/a/references/r.md", "[parent](../SKILL.md) [bad](../nothing.md)\n```md\n[fenced](ignored.md)\n```\n")
    found = ch.broken_links(tmp_path)
    assert found == {"skills/a/SKILL.md": ["references/missing.md#x"], "skills/a/references/r.md": ["../nothing.md"]}


def test_existing_untracked_working_tree_target_resolves_without_staging(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    write(tmp_path, "skills/a/SKILL.md", "[new reference](references/new.md)\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "--", "skills/a/SKILL.md"], check=True)
    target = write(tmp_path, "skills/a/references/new.md", "Working-tree reference.\n")
    status = subprocess.run(
        ["git", "-C", str(tmp_path), "status", "--short", "--", "skills/a/references/new.md"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert status.startswith("??")
    assert target.is_file()
    baseline = tmp_path / "docs/quality-gates/broken-link-baseline.json"
    write(tmp_path, "docs/quality-gates/broken-link-baseline.json", json.dumps({"files": {}}))
    assert ch.check_broken_links(tmp_path, baseline) == []


def test_new_broken_link_fails_and_repaired_baseline_entry_must_be_removed(tmp_path):
    write(tmp_path, "skills/a/SKILL.md", "[gone](missing.md)\n")
    baseline = tmp_path / "docs/quality-gates/broken-link-baseline.json"
    write(tmp_path, "docs/quality-gates/broken-link-baseline.json", json.dumps({"files": {}}))
    assert [f[0] for f in ch.check_broken_links(tmp_path, baseline)] == ["broken-link"]
    baseline.write_text(json.dumps({"files": {"skills/a/SKILL.md": ["missing.md"]}}), encoding="utf-8")
    assert ch.check_broken_links(tmp_path, baseline) == []
    write(tmp_path, "skills/a/missing.md", "now present\n")
    assert [f[0] for f in ch.check_broken_links(tmp_path, baseline)] == ["broken-link-baseline"]


def test_repository_broken_links_match_the_recorded_baseline():
    assert ch.check_broken_links(ROOT) == []
    recorded = json.loads((ROOT / "docs/quality-gates/broken-link-baseline.json").read_text(encoding="utf-8"))["files"]
    assert recorded == ch.broken_links(ROOT)


# --- retired model IDs -------------------------------------------------------------

@pytest.mark.parametrize("model", [
    "claude-3-haiku", "claude-3.7-sonnet", "anthropic.claude-3-5-sonnet", "claude-sonnet-4-5-20250929", "claude-opus-4-1",
    "claude-opus-4-5", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo", "gpt-4o", "gpt-4o-mini-2024-07-18", "gpt-4.1-mini",
    "deepseek-chat", "deepseek-reasoner", "models/gemini-2.0-flash", "gemini-2.5-flash",
])
def test_retired_model_ids_are_flagged(tmp_path, model):
    write(tmp_path, "skills/a/SKILL.md", f'    model="{model}",\n')
    findings = ch.check_retired_models(tmp_path, registry=ch.RETIRED_MODELS)
    assert [f[0] for f in findings] == ["retired-model"], model


@pytest.mark.parametrize("model", [
    "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5", "claude-fable-5-2", "claude-sonnet-4-6", "claude-opus-4-8",
    "claude-haiku-4-5", "gpt-6.2-sol", "gpt-6-luna", "gpt-5.6-luna", "deepseek-flash", "deepseek-v4-pro", "deepseek-r1:7b",
    "gemini-helium", "gemini-4-neon",
])
def test_served_model_ids_are_not_flagged(tmp_path, model):
    write(tmp_path, "skills/a/SKILL.md", f'    model="{model}",\n')
    assert ch.check_retired_models(tmp_path, registry=ch.RETIRED_MODELS) == []


def test_retired_model_scan_skips_aliases_and_honours_a_reasoned_allow_entry(tmp_path):
    registry = write(tmp_path, "docs/quality-gates/retired-ai-models.yml", (
        "models:\n  - {provider: x, pattern: 'old-1', status: retired, replacement: new-2}\n"
        "allow:\n  - {path: skills/a/SKILL.md, contains: 'migrate from old-1', reason: migration table}\n"
    ))
    write(tmp_path, "skills/a/SKILL.md", "migrate from old-1\nuse old-1\n")
    write(tmp_path, "skills/b/ALIAS.md", "old-1\n")
    assert [(f[1], f[2].split(":")[0]) for f in ch.check_retired_models(tmp_path)] == [("skills/a/SKILL.md", "line 2")]
    registry.write_text("models:\n  - {provider: x, pattern: 'old-1'}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ch.check_retired_models(tmp_path)


def test_repository_names_no_retired_model():
    assert ch.check_retired_models(ROOT) == []
