"""The compact reconcile line (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC4)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import seat_notes  # noqa: E402
from tools.sessions import session_start_hook as hook  # noqa: E402

SEAT = "agent-working-implementer-u24"
PAGE = seat_notes.Page((), "a" * 40, "2026-12-10")
ENV = {"SESSION_ROLE": SEAT}


@pytest.fixture
def note(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """This seat's note path, with a fixed rules page."""
    path = tmp_path / "note.md"
    monkeypatch.setattr(seat_notes, "seat_notes", lambda root, roster=None: [(SEAT, path)])
    monkeypatch.setattr(seat_notes, "load_page", lambda root: PAGE)
    return path


def _line(tmp_path: Path, source: str = "compact") -> str | None:
    return hook.compact_reconcile_line({"source": source}, tmp_path, ENV)


def test_stale_note_gives_one_line_naming_the_flag(note: Path, tmp_path: Path) -> None:
    """Stale note gives one line naming the flag."""
    note.write_text("Reconciled against: rules_in_force 2026-12-01\n")
    line = _line(tmp_path)
    assert line is not None and line.startswith("seat-notes: reconcile your note (flags: reconciled against")
    assert "\n" not in line and "/clear" not in line


@pytest.mark.parametrize("text", ["Reconciled against: rules_in_force 2026-12-15\n", "no such line\n"])
def test_current_note_and_missing_line_are_silent(note: Path, tmp_path: Path, text: str) -> None:
    """Current note and missing line are silent."""
    note.write_text(text)
    assert _line(tmp_path) is None


@pytest.mark.parametrize("source", ["startup", "resume", "clear"])
def test_other_sources_are_unchanged(note: Path, tmp_path: Path, source: str) -> None:
    """Other sources are unchanged."""
    note.write_text("Reconciled against: rules_in_force 2026-12-01\n")
    assert _line(tmp_path, source) is None


def test_missing_note_or_error_is_silent(note: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing note or error is silent."""
    assert _line(tmp_path) is None  # the note file does not exist

    def boom(root: Path) -> None:
        raise OSError("no")

    note.write_text("Reconciled against: rules_in_force 2026-12-01\n")
    monkeypatch.setattr(seat_notes, "load_page", boom)
    assert _line(tmp_path) is None
