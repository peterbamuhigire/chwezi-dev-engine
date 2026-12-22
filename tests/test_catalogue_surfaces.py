"""Published catalogue numbers and lists must match the files on disk.

The active-count test in test_engine_control_plane.py guards four surfaces. The
README category table, the shipped-skill count, the fixture count, the
marketplace description and the catalogue page drifted without failing a check
until 2026-12-22, so they are compared here.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import routing_smoke_test  # noqa: E402

ACTIVE_ROOTS = ("skills", "00-meta-initialization")
CATEGORY_ROW_RE = re.compile(r"^\| [^|]+ \| \[`([^`]+)/`\]\([^)]+\) \| (\d+) \|$", re.MULTILINE)
SKILL_LINK_RE = re.compile(r"\]\(\.\./([^)#]+)/SKILL\.md\)")


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def active_skills() -> set[str]:
    return {
        path.parent.relative_to(ROOT).as_posix()
        for root in ACTIVE_ROOTS
        for path in (ROOT / root).rglob("SKILL.md")
    }


def category(skill: str) -> str:
    parts = skill.split("/")
    return "/".join(parts[:2]) if parts[0] == "skills" else parts[0]


def manifest_skills() -> set[str]:
    manifest = json.loads(read(".claude-plugin/plugin.json"))
    return {entry.removeprefix("./").rstrip("/") for entry in manifest["skills"]}


def test_catalogue_page_lists_every_active_skill_once():
    text = read("docs/skill-catalogue.md")
    listed = [link for link in SKILL_LINK_RE.findall(text)]
    skills = active_skills()
    assert sorted(listed) == sorted(skills)
    assert re.findall(r"by category: (\d+) skills in (\d+) categories", text) == [
        (str(len(skills)), str(len({category(skill) for skill in skills})))
    ]


def test_readme_category_table_matches_disk():
    text = read("README.md")
    rows = {folder: int(count) for folder, count in CATEGORY_ROW_RE.findall(text)}
    skills = active_skills()
    assert rows == dict(Counter(category(skill) for skill in skills))
    assert re.findall(r"^\| \*\*Total\*\* \| \| \*\*(\d+)\*\* \|$", text, re.MULTILINE) == [str(len(skills))]


def test_plugin_manifest_ships_every_skill_under_skills():
    assert manifest_skills() == {skill for skill in active_skills() if skill.startswith("skills/")}


def test_shipped_skill_count_is_consistent():
    shipped = str(len(manifest_skills()))
    readme = read("README.md")
    for pattern in (
        r"\*\*(\d+) skills\*\* ship in the Claude Code plugin",
        r"\((\d+) ship in the Claude Code plugin\)",
        r"Skills shipped by the Claude plugin manifest \| (\d+) \|",
        r"ships the (\d+) skills under `skills/`",
    ):
        assert re.findall(pattern, readme) == [shipped], pattern
    marketplace = json.loads(read(".claude-plugin/marketplace.json"))
    assert marketplace["plugins"][0]["description"].startswith(f"{shipped} skills ")


def test_readme_fixture_count_matches_the_routing_suite():
    fixtures = routing_smoke_test.load_fixtures()
    readme = read("README.md")
    for pattern in (r"\*\*(\d+) routing fixtures\.\*\*", r"\| Routing fixtures \| (\d+) \|"):
        assert re.findall(pattern, readme) == [str(len(fixtures))], pattern
