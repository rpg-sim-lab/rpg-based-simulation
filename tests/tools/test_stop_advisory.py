"""The Stop advisory and the seat_hook registrations (TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC2)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import seat_hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions import status_lines as sl  # noqa: E402
from tools.sessions import stop_advisory as sa  # noqa: E402

PLANNER = "agent-working-planner-u24"
LEAD = "lead-planner-u24"
TICKET_SEAT = "ticket-seat"
ASK = "I have two options.\n\nWant me to push the branch?"


def _role(role: str, domain: str, **extra: Any) -> SimpleNamespace:
    return SimpleNamespace(role=role, domain=domain, max_sessions=2, **extra)


ROSTER: Any = SimpleNamespace(roles=(_role(PLANNER, "agent-working"), _role(LEAD, "lead"),
                                     _role(TICKET_SEAT, "agent-working", lifetime="per_ticket")))


def _bind(root: Path, instance: str, session_id: str) -> None:
    st.record_start(root, st.Binding(session_id=session_id, role=instance, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=None, manifest_digest="d", ts="2026-12-20T00:00:00Z"))


def _payload(session_id: str = "s1", text: str | None = ASK, **extra: Any) -> dict:
    payload = {"hook_event_name": "Stop", "session_id": session_id, **extra}
    if text is not None:
        payload["last_assistant_message"] = text
    return payload


# The labelled set (N2): (text, is a question to the user).
LABELLED = [
    ("Shall I merge it?", True),
    (ASK, True),
    ("Done.\n\n**Should I continue?**", True),
    ("Which one do you want (A or B?)", True),
    ("Options:\n\n- push now\n- or wait until tomorrow?", True),
    ("Should I continue?   \n", True),
    ("Is this right?\n\nI will carry on with the next step.", False),
    ("Why did it fail? Because the path was wrong. Fixed.", False),
    ("Done.\n\n```\nraise ValueError('why?')\n```", False),
    ("Done.\n\n~~~\nwhat?\n~~~", False),
    ("Done.\n\n```\nunclosed fence?", False),
    ("The reviewer asked:\n\n> should this be public?", False),
    ("x " * 2000 + "really? no.", False),
    ("", False),
    ("Tell me which option you prefer.", False),  # a known false negative: an ask with no question mark
    ("The open question is in the ticket: who owns this?", True),  # a known false positive
]
TRUTH_DIFFERS = {"Tell me which option you prefer.": True, "The open question is in the ticket: who owns this?": False}


def test_detector_over_the_labelled_set_with_counted_errors() -> None:
    """Detector over the labelled set with counted errors."""
    for text, expected in LABELLED:
        assert sa.is_user_question(text) is expected, repr(text[:60])
    truth = [(TRUTH_DIFFERS.get(text, expected), sa.is_user_question(text)) for text, expected in LABELLED]
    assert sum(found and not real for real, found in truth) == 1  # false positives
    assert sum(real and not found for real, found in truth) == 1  # false negatives


def test_fires_for_a_long_lived_non_lead_seat_with_the_exact_stop_shape(tmp_path: Path) -> None:
    """Fires for a long lived non lead seat with the exact stop shape."""
    _bind(tmp_path, PLANNER, "s1")
    assert sa.stop_advisory(_payload(), ROSTER, tmp_path) == {"decision": "block", "reason": sa.REASON}
    assert "owner_flag" in sa.REASON and "\n" not in sa.REASON


def test_fires_for_a_second_instance(tmp_path: Path) -> None:
    """Fires for a second instance."""
    _bind(tmp_path, f"{PLANNER}-2", "s1")
    assert sa.stop_advisory(_payload(), ROSTER, tmp_path) is not None


@pytest.mark.parametrize("instance,payload", [
    (LEAD, _payload()),
    (TICKET_SEAT, _payload()),
    (PLANNER, _payload(text="All done.")),
    (PLANNER, _payload(text="Done.\n\n```\nwhy?\n```")),
    (PLANNER, _payload(agent_id="a1")),
    (PLANNER, _payload(stop_hook_active=True)),
    (PLANNER, _payload(session_id="unbound")),
    (PLANNER, _payload(text=None)),
    (PLANNER, _payload(text=None, transcript_path="/nonexistent/t.jsonl")),
])
def test_silent_cases(tmp_path: Path, instance: str, payload: dict) -> None:
    """Silent cases."""
    _bind(tmp_path, instance, "s1")
    assert sa.stop_advisory(payload, ROSTER, tmp_path) is None


def test_broken_roster_or_payload_is_silent(tmp_path: Path) -> None:
    """Broken roster or payload is silent."""
    _bind(tmp_path, PLANNER, "s1")
    assert sa.stop_advisory(_payload(), None, tmp_path) is None  # type: ignore[arg-type]
    assert sa.stop_advisory("not a dict", ROSTER, tmp_path) is None  # type: ignore[arg-type]


def _assistant(text: str, **extra: Any) -> str:
    row = {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}, **extra}
    return json.dumps(row) + "\n"


def test_large_transcript_is_read_from_its_tail_in_bounded_time(tmp_path: Path) -> None:
    """Large transcript is read from its tail in bounded time."""
    path = tmp_path / "t.jsonl"
    filler = json.dumps({"type": "user", "message": {"content": "x" * 1000}}) + "\n"
    with path.open("w") as handle:
        for _ in range(50_000):
            handle.write(filler)
        handle.write(_assistant("Want me to push?"))
        handle.write(_assistant("a sidechain statement.", isSidechain=True))
    assert path.stat().st_size > 50_000_000
    _bind(tmp_path, PLANNER, "s1")
    started = time.monotonic()
    assert sa.stop_advisory(_payload(text=None, transcript_path=str(path)), ROSTER, tmp_path) is not None
    assert time.monotonic() - started < 2.0


# ---- seat_hook ---------------------------------------------------------------------------------


def test_stop_is_registered_in_seat_hook(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Stop is registered in seat hook."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path)
    _bind(tmp_path, PLANNER, "s1")  # the real roster: this role is a long-lived non-lead seat
    assert seat_hook.run(_payload()) == {"decision": "block", "reason": sa.REASON}
    assert seat_hook.run(_payload(text="Done.")) is None


def test_unread_line_prints_once_per_change(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Unread line prints once per change."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path)
    _bind(tmp_path, PLANNER, "s1")
    _bind(tmp_path, LEAD, "s2")
    payload = {"hook_event_name": "UserPromptSubmit", "session_id": "s1"}
    assert seat_hook.unread_line(payload) is None
    sl.post(LEAD, PLANNER, "status", "done", "one", root=tmp_path)
    assert seat_hook.unread_line(payload) == "1 unread status lines (python3 tools/sessions/status_lines.py read)"
    assert seat_hook.unread_line(payload) is None
    sl.post(LEAD, PLANNER, "status", "done", "two", root=tmp_path, urgent=True, urgency="new_defect",
            severity="high", expected_response="now", fallback=LEAD)
    assert "2 unread status lines, 1 urgent" in (seat_hook.unread_line(payload) or "")
    sl.read(PLANNER, root=tmp_path)
    assert seat_hook.unread_line(payload) is None
    sl.post(LEAD, PLANNER, "status", "done", "three", root=tmp_path)
    assert seat_hook.run(payload)["hookSpecificOutput"]["additionalContext"].startswith("1 unread")


def test_seat_hook_errors_give_no_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """Seat hook errors give no output."""
    def boom(cwd: str = ".") -> Path:
        raise st.StateError("no")

    monkeypatch.setattr(st, "state_root", boom)
    assert seat_hook.run(_payload()) is None
    assert seat_hook.run({"hook_event_name": "UserPromptSubmit", "session_id": "s1"}) is None
