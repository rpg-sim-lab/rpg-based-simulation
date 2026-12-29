"""CLAUDE.md stays short, and what was moved out of it stays reachable (#1093 8177857682)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_MD = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
SKILL = ROOT / ".claude" / "skills" / "closing-a-ticket" / "SKILL.md"
RULES = {name: ROOT / ".claude" / "rules" / name for name in ("tickets.md", "game-laws-and-docs.md")}
LINE_LIMIT = 200


def _frontmatter(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])


def test_claude_md_is_under_200_lines() -> None:
    """Every session pays for this file. Move text to a skill, a path rule or a guide instead of raising the limit."""
    assert len(CLAUDE_MD.splitlines()) < LINE_LIMIT


def test_claude_md_names_the_skill_and_both_rules() -> None:
    """A rule loads only when a matching file is read, so CLAUDE.md must say where each one is."""
    assert f"`{_frontmatter(SKILL)['name']}`" in CLAUDE_MD
    for name in RULES:
        assert f"`.claude/rules/{name}`" in CLAUDE_MD


@pytest.mark.parametrize("name", RULES)
def test_every_path_of_a_rule_matches_a_tracked_file(name: str) -> None:
    for pattern in _frontmatter(RULES[name])["paths"]:
        assert pattern.endswith("/**")
        found = subprocess.run(["git", "ls-files", "--", pattern.removesuffix("/**")], cwd=ROOT, capture_output=True, text=True, check=True)
        assert found.stdout, pattern


def test_the_paths_claude_md_names_exist() -> None:
    names = re.findall(r"`((?:docs|tools|\.claude|registries)/[\w./-]+)`", CLAUDE_MD)
    assert names
    local = {"docs/REGISTRY.yaml"}  # generated, not tracked
    assert [n for n in names if n not in local and not (ROOT / n).exists()] == []


def test_the_moved_text_still_holds_its_main_parts() -> None:
    skill = SKILL.read_text(encoding="utf-8")
    for part in ("## After Work", "## Definition of Done", "close_ticket.py", "--clean-data-runs", "gate_ledger.py outcome"):
        assert part in skill, part
    assert "## Revert Path" in RULES["tickets.md"].read_text(encoding="utf-8")
    assert "### Parity Ledger" in RULES["game-laws-and-docs.md"].read_text(encoding="utf-8")
