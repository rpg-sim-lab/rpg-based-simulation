"""Tests for tools/agent-monitoring/startup_inventory.py on a small synthetic transcript (TCK-20261220-CONTEXT-STARTUP-INVENTORY)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

_MONITORING_TOOLS_DIR = Path(__file__).resolve().parent.parent.parent / "tools" / "agent-monitoring"
if str(_MONITORING_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_MONITORING_TOOLS_DIR))

import startup_inventory as si  # noqa: E402

CARD = "You are `rpg-implementer`. Owns: src/**."
HANDOVER = "Your handover note (notes/rpg-implementer.md):\nnote body"
HOOK_TEXT = f"{CARD}\n\nsession-roles: a notice\n\n{HANDOVER}\n\nseat-notes: reread the rules"
STAMP = "2026-12-20T10:00:00Z"
WINDOW = (si.parse_time("2026-12-19T00:00:00Z") or 0.0, si.parse_time("2026-12-21T00:00:00Z") or 0.0)


def _row(kind: str, **fields: Any) -> Dict[str, Any]:
    return {"type": kind, "timestamp": STAMP, **fields}


def _attachment(kind: str, **fields: Any) -> Dict[str, Any]:
    return _row("attachment", attachment={"type": kind, **fields})


def _transcript(rows: List[Dict[str, Any]], path: Path) -> Path:
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def _session_rows() -> List[Dict[str, Any]]:
    return [
        _row("agent-name", agentName="rpg-implementer"),
        _attachment("hook_additional_context", hookName="SessionStart", content=[HOOK_TEXT]),
        _attachment("instructions", files=[
            {"type": "Project", "content": "p" * 100}, {"type": "User", "content": "u" * 40},
        ]),
        _attachment("skill_listing", content="s" * 70),
        _attachment("agent_listing_delta", addedLines=["a" * 30]),
        _attachment("environment", snapshot={"cwd": "/x"}),
        _row("assistant", message={"id": "m1", "usage": {
            "input_tokens": 2, "cache_creation_input_tokens": 500, "cache_read_input_tokens": 300,
        }, "content": [{"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "x/rules_in_force.md"}}]}),
        _row("user", message={"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "r" * 55}]}),
        _row("assistant", message={"content": [{"type": "tool_use", "id": "t2", "name": "Read", "input": {"file_path": "x/rules_in_force_game.md"}}]}),
        _row("user", message={"content": [{"type": "tool_result", "tool_use_id": "t2", "content": "g" * 20}]}),
        _row("assistant", message={"content": [{"type": "tool_use", "id": "t3", "name": "Read", "input": {"file_path": "x/rules_in_force.md"}}]}),
        _row("user", message={"content": [{"type": "tool_result", "tool_use_id": "t3", "content": "r" * 55}]}),
        _attachment("hook_additional_context", hookName="PreToolUse:Bash", content=["hint"]),
        _attachment("hook_additional_context", hookName="PreToolUse:Bash", content=["hint"]),
    ]


def test_scan_session_reads_first_turn_and_byte_sources(tmp_path: Path) -> None:
    """Scan session reads first turn and byte sources."""
    path = _transcript(_session_rows(), tmp_path / "sess1.jsonl")
    inventory = si.Inventory()
    si.scan_session(path, WINDOW, {}, inventory)
    (startup,) = inventory.startups
    assert startup.role == "rpg-implementer"
    assert startup.first_turn == (2, 500, 300)
    assert startup.sizes["claude_md"] == 100
    assert startup.sizes["user_claude_md_and_memory"] == 40
    assert startup.sizes["skills_list"] == 70
    assert startup.sizes["rules_in_force"] == 55 + 20  # one read of each page; the second read of one is not added
    assert startup.sizes["role_card"] == len(CARD)
    assert startup.sizes["handover_note"] == len(HANDOVER)
    assert startup.sizes["session_start_hook_total"] == len(HOOK_TEXT)
    assert startup.sizes["platform_other"] > 0
    assert startup.sizes["agent_list"] > 0


def test_hook_injections_counted_by_hook_and_day(tmp_path: Path) -> None:
    """Hook injections counted by hook and day."""
    path = _transcript(_session_rows(), tmp_path / "sess1.jsonl")
    inventory = si.Inventory()
    si.scan_session(path, WINDOW, {}, inventory)
    assert inventory.hooks[("PreToolUse:Bash", "2026-12-20")] == [2, 8]
    assert inventory.hooks[("SessionStart", "2026-12-20")][0] == 1


def test_hooks_outside_the_window_are_not_counted(tmp_path: Path) -> None:
    """Hooks outside the window are not counted."""
    path = _transcript(_session_rows(), tmp_path / "sess1.jsonl")
    inventory = si.Inventory()
    si.scan_session(path, (0.0, 1.0), {}, inventory)
    assert not inventory.hooks


def test_role_falls_back_to_the_seat_name_map(tmp_path: Path) -> None:
    """Role falls back to the seat name map."""
    rows = [r for r in _session_rows() if "SessionStart" not in json.dumps(r)]
    path = _transcript(rows, tmp_path / "sess2.jsonl")
    inventory = si.Inventory()
    si.scan_session(path, WINDOW, {"rpg-implementer": "rpg-implementer-2"}, inventory)
    assert inventory.startups[0].role == "rpg-implementer-2"


def test_scan_skips_subagents_and_sessions_without_a_first_turn(tmp_path: Path) -> None:
    """Scan skips subagents and sessions without a first turn."""
    root = tmp_path / "-x-rpg-based-simulation"
    (root / "s1" / "subagents").mkdir(parents=True)
    _transcript(_session_rows(), root / "s1.jsonl")
    _transcript(_session_rows(), root / "s1" / "subagents" / "agent-1.jsonl")
    _transcript([_row("agent-name", agentName="idle")], root / "s2.jsonl")
    inventory = si.scan(tmp_path, WINDOW, {})
    assert inventory.files == 2
    assert [s.session for s in inventory.startups] == ["s1"]


def test_render_labels_bytes_estimated_and_marks_every_source(tmp_path: Path) -> None:
    """Render labels bytes estimated and marks every source."""
    path = _transcript(_session_rows(), tmp_path / "sess1.jsonl")
    inventory = si.Inventory()
    si.scan_session(path, WINDOW, {}, inventory)
    report = si.render(inventory, 7)
    assert "ESTIMATED" in report
    assert "rpg-implementer" in report
    for name, label in si.SOURCES:
        assert f"{name} [{label}]" in report
    assert "PreToolUse:Bash" in report and "2 (8 B)" in report


def test_split_session_start_without_handover_marker() -> None:
    """Split session start without handover marker."""
    sizes = si.split_session_start("You are `x`. card only")
    assert sizes == {"role_card": len("You are `x`. card only"), "handover_note": 0}


def test_new_note_heading_is_split_from_the_card() -> None:
    """New note heading is split from the card."""
    note = "Your handover note: /x/notes/a.md (12 chars; read it in full):\nbody"
    sizes = si.split_session_start(f"{CARD}\n\n{note}\n\nseat-notes: reread")
    assert sizes == {"role_card": len(CARD), "handover_note": len(note)}


def test_over_the_cap_line_is_neither_card_nor_note() -> None:
    """Over the cap line is neither card nor note."""
    over = "session-roles: your handover note is 9000 chars, over the 8000 cap. Compact it."
    note = "Your handover note: /x/notes/a.md (9000 chars; read it):\nbody"
    sizes = si.split_session_start(f"{CARD}\n\n{over}\n{note}")
    assert sizes == {"role_card": len(CARD), "handover_note": len(note)}


def test_cut_session_start_is_counted_and_left_out_of_the_split_medians(tmp_path: Path) -> None:
    """Cut session start is counted and left out of the split medians."""
    preview = f"<persisted-output>\nOutput too large. Preview:\n{CARD}"
    cut_rows = _session_rows()
    cut_rows[1] = _attachment("hook_additional_context", hookName="SessionStart", content=[preview])
    inventory = si.Inventory()
    si.scan_session(_transcript(_session_rows(), tmp_path / "whole.jsonl"), WINDOW, {}, inventory)
    si.scan_session(_transcript(cut_rows, tmp_path / "cut.jsonl"), WINDOW, {}, inventory)
    cut = inventory.startups[1]
    assert cut.cut and cut.role == "rpg-implementer"
    assert cut.sizes["session_start_hook_total"] == len(preview)
    assert "role_card" not in cut.sizes and "handover_note" not in cut.sizes
    report = si.render(inventory, 7, si.parse_time("2026-12-21T00:00:00Z"))
    assert "| rpg-implementer | 1 / 2 | 0 / 0 |" in report
    row = next(line for line in report.splitlines() if line.startswith("| rpg-implementer | 100 |"))
    assert f"| {len(CARD)} | {len(HANDOVER)} |" in row
