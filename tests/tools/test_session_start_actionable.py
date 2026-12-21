"""SessionStart prints the note's path and NOW section, not the note (TCK-20261220-SESSION-START-OUTPUT-ACTIONABLE-ONLY)."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
for _p in (str(_REPO_ROOT), str(_REPO_ROOT / "tools" / "agent-monitoring")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tools.sessions import session_start_hook as hook  # noqa: E402

ROLE: Any = SimpleNamespace(role="seat-x", handover=".claude/handover/seat-x.md")
REL = cast(str, ROLE.handover)


def _write_note(root: Path, text: str) -> Path:
    path = root / REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _big_note(now_body: str = "- item: owner seat-x. Next: ship.") -> str:
    filler = "\n".join(f"- lesson line {i} " + "x" * 60 for i in range(120))
    rules = "## Seat rules\n- authority-marker: dispatch only from the planner.\n- needs-the-user: merge, push_default_branch.\n\n"
    return f"# Handover\nReconciled against: rules_in_force 2026-12-01\n\n## NOW\n{now_body}\n\n{rules}## Lessons\n{filler}\n"


def test_eight_kb_note_output_drops_by_at_least_half(tmp_path: Path) -> None:
    """AC1: an 8 KB note prints at most half its size."""
    text = _big_note()
    assert len(text) >= 8000
    _write_note(tmp_path, text)
    out = hook._handover_text(ROLE, tmp_path)
    assert len(out) <= len(text) / 2


def test_now_section_reaches_the_session_and_later_sections_do_not(tmp_path: Path) -> None:
    """AC3: the NOW section and the note path print; later sections do not."""
    _write_note(tmp_path, _big_note("- the-now-marker: owner seat-x."))
    out = hook._handover_text(ROLE, tmp_path)
    assert "the-now-marker" in out
    assert "lesson line 5" not in out
    assert str(tmp_path / REL) in out


def test_seat_rules_block_is_in_the_output_and_lessons_are_not(tmp_path: Path) -> None:
    """The Seat rules (authority, needs-the-user) stay inline; Lessons become a path pointer."""
    _write_note(tmp_path, _big_note())
    out = hook._handover_text(ROLE, tmp_path)
    assert "## Seat rules" in out
    assert "authority-marker" in out and "needs-the-user" in out
    assert "lesson line 5" not in out
    assert "Lessons and History: read the note at" in out


def test_seat_rules_are_not_cut_when_the_now_section_is(tmp_path: Path) -> None:
    """A long NOW section is cut; the Seat rules after it still print."""
    long_now = "\n".join("y" * 100 for _ in range(100))
    _write_note(tmp_path, _big_note(long_now))
    out = hook._handover_text(ROLE, tmp_path)
    assert f"cut at {hook.NOW_CAP_CHARS} chars" in out
    assert "authority-marker" in out


def test_note_without_now_section_prints_whole(tmp_path: Path) -> None:
    """A note with no NOW heading prints whole, as before (planner notes have neither NOW nor a first-lines excerpt)."""
    lines = [f"row {i}" for i in range(100)]
    _write_note(tmp_path, "\n".join(lines))
    out = hook._handover_text(ROLE, tmp_path)
    assert "row 0" in out and "row 99" in out
    assert out.startswith(f"Your handover note ({REL}):")


def test_note_without_now_section_over_cap_cut_and_flagged(tmp_path: Path) -> None:
    """A no-NOW note over the cap is cut at the cap and says so, as before."""
    _write_note(tmp_path, "q" * (hook.HANDOVER_CAP_CHARS + 10))
    out = hook._handover_text(ROLE, tmp_path)
    assert "over the" in out and "note cut at" in out


def test_long_now_section_is_cut_and_says_so(tmp_path: Path) -> None:
    """An over-long NOW section is cut and the cut is named."""
    _write_note(tmp_path, "## NOW\n" + "\n".join("y" * 100 for _ in range(100)) + "\n## NEXT\nz\n")
    out = hook._handover_text(ROLE, tmp_path)
    assert f"cut at {hook.NOW_CAP_CHARS} chars" in out


def test_missing_note_line_is_unchanged(tmp_path: Path) -> None:
    """The no-note line is the same as before."""
    out = hook._handover_text(ROLE, tmp_path)
    assert out == f"(no handover note yet at {REL}; create one at the first HARD reset boundary)"


def test_over_cap_flag_still_printed(tmp_path: Path) -> None:
    """AC2: the over-cap flag still prints."""
    _write_note(tmp_path, "## NOW\nshort\n" + "q" * (hook.HANDOVER_CAP_CHARS + 10))
    out = hook._handover_text(ROLE, tmp_path)
    assert "over the" in out and str(hook.HANDOVER_CAP_CHARS) in out and "Compact it" in out


def test_no_over_cap_flag_for_a_note_within_the_cap(tmp_path: Path) -> None:
    """No over-cap flag for a short note."""
    _write_note(tmp_path, "## NOW\nshort\n")
    assert "over the" not in hook._handover_text(ROLE, tmp_path)


def test_reread_line_and_stale_flag_still_printed(tmp_path: Path) -> None:
    """AC2: the reread line and the stale-note flag still print."""
    _write_note(tmp_path, "## NOW\nno reconciled line here\n")
    lines = hook._reread_lines("startup", ROLE, tmp_path, None)
    joined = "\n".join(lines)
    assert "reread" in joined
    assert "your note is stale: no `Reconciled against:` line" in joined


def test_reread_lines_not_printed_on_resume(tmp_path: Path) -> None:
    """No reread line on resume, as before."""
    _write_note(tmp_path, "## NOW\nx\n")
    assert hook._reread_lines("resume", ROLE, tmp_path, None) == []


def test_symlinked_path_warning_still_printed(tmp_path: Path) -> None:
    """AC2: the symlinked-path warning still prints."""
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    lines = hook._context_lines("compact", str(link), str(real))
    assert any("symlinked path" in line for line in lines)


@pytest.mark.parametrize("source", ["startup", "clear", "compact"])
def test_reread_sources_all_print_the_reread_line(tmp_path: Path, source: str) -> None:
    """The reread line prints on startup, clear and compact."""
    _write_note(tmp_path, "## NOW\nx\n")
    assert hook._reread_lines(source, ROLE, tmp_path, None)
