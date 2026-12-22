"""Fixture-transcript tests for skill_list_report.py (TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "agent-monitoring"))
import skill_list_report as slr  # noqa: E402

LISTING = "- alpha: does a\n- beta: does b\n  second line\n- acme:gamma: does g\n- ship-local (ship): ships"
NAMES = ["alpha", "beta", "acme:gamma", "ship-local"]


def _user(text: str, uuid: str, **extra: object) -> dict:
    return {"type": "user", "uuid": uuid, "timestamp": "2026-12-20T00:00:00Z", "message": {"content": text}, **extra}


def _tool(name: str, data: dict, uuid: str) -> dict:
    block = {"type": "tool_use", "name": name, "input": data}
    return {"type": "assistant", "uuid": uuid, "timestamp": "2026-12-21T00:00:00Z", "message": {"content": [block]}}


def _uses(tmp_path: Path, rows: list[dict], name: str = "s1") -> dict[str, dict]:
    path = tmp_path / "-x-rpg-based-simulation" / f"{name}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return slr.collect_uses(sorted(tmp_path.glob("*/*.jsonl")), tmp_path, "2026-12-01")


def test_listing_entries_cover_the_whole_listing_and_give_aliases() -> None:
    """Entry sizes add up to the listing and the alias is read."""
    sizes, aliases = slr.parse_listing(LISTING, NAMES)
    assert sum(sizes.values()) == len(LISTING) + 1
    assert sizes["beta"] == len("- beta: does b\n  second line\n")
    assert aliases == {"ship": "ship-local"}


def test_a_skill_tool_call_is_counted_with_the_seat(tmp_path: Path) -> None:
    """Channel 1: a Skill call, with seat and date."""
    title = {"type": "custom-title", "customTitle": "rpg-implementer"}
    uses = _uses(tmp_path, [title, _tool("Skill", {"skill": "alpha"}, "1")])
    assert uses["alpha"]["counts"]["skill_tool"] == 1
    assert uses["alpha"]["seats"] == {"rpg-implementer"} and uses["alpha"]["last"] == "2026-12-21"


def test_a_slash_command_is_counted_once_even_with_its_base_directory_row(tmp_path: Path) -> None:
    """Channel 2: a slash command, not counted again as loaded."""
    rows = [_user("<command-message>beta</command-message>\n<command-name>/beta</command-name>", "1"),
            _user("Base directory for this skill: /r/.claude/skills/beta\n\n# B", "2", isMeta=True)]
    assert _uses(tmp_path, rows)["beta"]["counts"] == {"skill_tool": 0, "slash": 1, "loaded": 0}


def test_a_workflow_call_and_an_uncaused_skill_load_are_loaded(tmp_path: Path) -> None:
    """Channel 3: a Workflow call or a load with no Skill call behind it."""
    rows = [_tool("Workflow", {"name": "alpha"}, "1"),
            _user("Base directory for this skill: /r/.claude/skills/beta\n", "2"),
            _user("Base directory for this skill: /r/.claude/skills/gamma\n", "3", sourceToolUseID="toolu_1")]
    uses = _uses(tmp_path, rows)
    assert uses["alpha"]["counts"]["loaded"] == 1 and uses["beta"]["counts"]["loaded"] == 1
    assert "gamma" not in uses


def test_a_row_copied_into_a_resumed_session_counts_once_and_quoted_text_does_not_count(tmp_path: Path) -> None:
    """Resumed-session copies and quoted command text add no use."""
    row = _tool("Skill", {"skill": "alpha"}, "1")
    quoted = _user("I typed <command-name>/beta</command-name> yesterday", "2")
    _uses(tmp_path, [row, quoted], "s1")
    uses = _uses(tmp_path, [row], "s2")
    assert uses["alpha"]["counts"]["skill_tool"] == 1 and "beta" not in uses


def test_used_names_map_to_listed_entries() -> None:
    """A bare or alias name maps to the listed entry."""
    assert slr.canonical("gamma", NAMES, {}) == "acme:gamma"
    assert slr.canonical("ship", NAMES, {"ship": "ship-local"}) == "ship-local"
    assert slr.canonical("clear", NAMES, {}) == "clear"


def test_the_proposal_skips_used_and_tag_routed_skills_and_names_a_setting(tmp_path: Path) -> None:
    """Used and tag-routed skills are left out; each proposed one names its setting."""
    for name in ("alpha", "beta"):
        skill = tmp_path / ".claude" / "skills" / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("x", encoding="utf-8")
    sizes, _ = slr.parse_listing(LISTING, NAMES)
    used = {"ship-local": {"counts": {"skill_tool": 0, "slash": 1, "loaded": 0}, "last": "2026-12-20", "seats": {"s"}}}
    rows = slr.build_rows(sizes, used, {"beta"}, repo=tmp_path, home=tmp_path / "home")
    assert {r["skill"] for r in rows if r["propose"]} == {"alpha", "acme:gamma"}
    text = slr.render(rows, listing_chars=len(LISTING), listing_stamp="2026-12-22", since="2026-11-22", unlisted=[])
    assert '`skillOverrides`: `{"alpha": "off"}` in `.claude/settings.json`' in text
    assert '`"acme@<marketplace>": false`' in text and "routed by ticket tags: beta." in text


@pytest.mark.parametrize("source", ["built-in", "synced (claude.ai)", "user", "project workflow"])
def test_every_source_has_an_instruction(source: str) -> None:
    """Every source gets a setting."""
    assert "`" in slr.disable_instruction("x", source)


def test_no_listing_reports_unavailable(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """No transcripts is reported, not failed."""
    assert slr.main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.startswith("unavailable")
