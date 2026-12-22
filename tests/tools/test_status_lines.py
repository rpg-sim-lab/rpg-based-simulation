"""Status lines: post/read/cursor, concurrency, rotation and the urgent path
(TCK-20261219-SEAT-COMMS-STATUS-LINES-AND-SEAT-STATUS, AC1 and AC5)."""
from __future__ import annotations

import json
import multiprocessing
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import state as st  # noqa: E402
from tools.sessions import status_lines as sl  # noqa: E402

TO = "agent-working-planner-u24"
FROM = "agent-working-implementer-u24"
FALLBACK = "lead-planner-u24"


def _instance(root: Path, role: str, *, live: bool = False) -> None:
    process = st.process_identity(os.getpid()) if live else None
    st.record_start(root, st.Binding(session_id="s", role=role, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=process, manifest_digest="d", ts="2026-12-20T00:00:00Z"))


@pytest.fixture(autouse=True)
def _seats(tmp_path: Path) -> None:
    """The seats of this host that the tests post to; none is live."""
    for role in (TO, FALLBACK):
        _instance(tmp_path, role)


def _clock() -> datetime:
    return datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)


def _post(root: Path, summary: str = "s", to: str = TO, kind: str = "status", state: str = "done",
          **kw: Any) -> sl.StatusLine:
    return sl.post(FROM, to, kind, state, summary, root=root, now=_clock, **kw)


def _urgent(root: Path, urgency: str = "blocked_work", **kw: Any) -> sl.StatusLine:
    args = {"urgent": True, "urgency": urgency, "severity": "high", "expected_response": "answer within the next stop",
            "fallback": FALLBACK}
    args.update(kw)
    return _post(root, **args)


def _file(root: Path, to: str = TO) -> Path:
    return root / "_status" / f"{to}.jsonl"


def test_post_read_cursor_round_trip(tmp_path: Path) -> None:
    """Post read cursor round trip."""
    first = _post(tmp_path, "one", ticket_id="TCK-1", step="build", evidence=["abc123"])
    second = _post(tmp_path, "two")
    assert (first.id, second.id) == (f"1-{FROM}", f"2-{FROM}")
    assert first.ts == "2026-12-20T12:00:00Z"
    assert sl.unread_count(TO, root=tmp_path) == 2
    got = sl.read(TO, root=tmp_path)
    assert [line.summary for line in got.lines] == ["one", "two"]
    assert got.lines[0].evidence == ("abc123",) and got.lost == 0
    assert sl.read(TO, root=tmp_path).lines == ()
    assert sl.unread_count(TO, root=tmp_path) == 0


def test_from_role_is_serialised_as_from(tmp_path: Path) -> None:
    """From role is serialised as from."""
    _post(tmp_path)
    raw = json.loads(_file(tmp_path).read_text())
    assert raw["from"] == FROM and "from_role" not in raw and raw["v"] == 1


def test_peek_keeps_the_cursor(tmp_path: Path) -> None:
    """Peek keeps the cursor."""
    _post(tmp_path)
    assert len(sl.read(TO, peek=True, root=tmp_path).lines) == 1
    assert len(sl.read(TO, root=tmp_path).lines) == 1


@pytest.mark.parametrize("kwargs", [
    {"kind": "nope"},
    {"kind": "status", "state": "question"},
    {"kind": "finding", "state": "waiting_host"},
    {"kind": "question", "state": "question"},
    {"kind": "owner_flag", "state": "question", "to": TO},
    {"summary": ""},
    {"summary": "x" * 281},
    {"evidence": [1]},
    {"to": "Not A Role"},
    {"severity": "high"},
])
def test_bad_values_write_nothing(tmp_path: Path, kwargs: dict) -> None:
    """Bad values write nothing."""
    with pytest.raises(sl.StatusError):
        _post(tmp_path, **kwargs)
    assert not (tmp_path / "_status").exists()


def test_question_and_owner_flag_accepted_when_legal(tmp_path: Path) -> None:
    """Question and owner flag accepted when legal."""
    _post(tmp_path, kind="question", state="question", requires_action=True)
    _post(tmp_path, kind="owner_flag", state="blocked", to=FALLBACK)
    assert sl.unread_count(FALLBACK, root=tmp_path) == 1


def test_half_written_last_line_is_left_and_the_next_post_cuts_it(tmp_path: Path) -> None:
    """Half written last line is left and the next post cuts it."""
    _post(tmp_path, "one")
    with _file(tmp_path).open("a") as handle:
        handle.write('{"v":1,"seq":2,"summ')
    assert sl.unread_count(TO, root=tmp_path) == 1
    got = sl.read(TO, root=tmp_path)
    assert [line.summary for line in got.lines] == ["one"] and got.corrupt == ()
    _post(tmp_path, "two")
    assert [line.summary for line in sl.read(TO, root=tmp_path).lines] == ["two"]
    assert len(_file(tmp_path).read_text().splitlines()) == 2


def test_unreadable_earlier_line_is_reported(tmp_path: Path) -> None:
    """Unreadable earlier line is reported."""
    _post(tmp_path, "one")
    with _file(tmp_path).open("a") as handle:
        handle.write("garbage\n")
    _post(tmp_path, "two")
    got = sl.read(TO, root=tmp_path)
    assert [line.summary for line in got.lines] == ["one", "two"] and got.corrupt == (f"{TO}.jsonl:2",)


def test_unknown_version_is_skipped_and_counted(tmp_path: Path) -> None:
    """Unknown version is skipped and counted."""
    _post(tmp_path, "one")
    with _file(tmp_path).open("a") as handle:
        handle.write('{"v":99,"seq":2}\n')
    _post(tmp_path, "three")
    got = sl.read(TO, root=tmp_path)
    assert [line.seq for line in got.lines] == [1, 3] and got.skipped_unknown_version == 1 and got.lost == 0


def test_rotation_keeps_two_generations_and_drops_nothing_unread(tmp_path: Path) -> None:
    """Rotation keeps two generations and drops nothing unread."""
    for number in range(40):
        _post(tmp_path, f"m{number}", limit_bytes=2000)
    assert _file(tmp_path).with_name(f"{TO}.jsonl.1").is_file()
    got = sl.read(TO, root=tmp_path)
    assert [line.seq for line in got.lines] == list(range(1, 41)) and got.lost == 0


def test_rotation_drops_lines_every_known_reader_has_read(tmp_path: Path) -> None:
    """Rotation drops lines every known reader has read."""
    for number in range(10):
        _post(tmp_path, f"m{number}", limit_bytes=2000)
    sl.read(TO, root=tmp_path)
    for number in range(30):
        _post(tmp_path, f"n{number}", limit_bytes=2000)
        sl.read(TO, root=tmp_path)
    kept = sum(len(p.read_text().splitlines()) for p in (tmp_path / "_status").glob(f"{TO}.jsonl*"))
    assert kept < 20
    assert sl.last_seq(tmp_path, TO) == 40


def test_a_second_reader_holds_lines_until_it_has_read_them(tmp_path: Path) -> None:
    """A second reader holds lines until it has read them."""
    _post(tmp_path, "first", limit_bytes=600)
    sl.read(TO, FALLBACK, root=tmp_path)
    for number in range(20):
        _post(tmp_path, f"m{number}", limit_bytes=600)
        sl.read(TO, root=tmp_path)
    got = sl.read(TO, FALLBACK, root=tmp_path)
    assert [line.seq for line in got.lines] == list(range(2, 22)) and got.lost == 0


def test_a_reader_with_no_cursor_is_told_how_many_lines_are_gone(tmp_path: Path) -> None:
    """A reader with no cursor is told how many lines are gone."""
    for number in range(30):
        _post(tmp_path, f"m{number}", limit_bytes=600)
        sl.read(TO, root=tmp_path)
    got = sl.read(TO, FALLBACK, peek=True, root=tmp_path)
    assert got.lost > 0 and got.lost + len(got.lines) == 30


def test_unread_owner_flag_and_urgent_survive_rotation_and_urgent_sorts_first(tmp_path: Path) -> None:
    """Unread owner flag and urgent survive rotation and urgent sorts first."""
    _post(tmp_path, "flag", kind="owner_flag", state="blocked", to=FALLBACK)
    _post(tmp_path, "needs", to=FALLBACK, requires_action=True)
    _post(tmp_path, "urgent", to=FALLBACK, urgent=True, urgency="new_defect", severity="critical",
          expected_response="now", fallback=TO)
    for number in range(40):
        _post(tmp_path, f"m{number}", to=FALLBACK, limit_bytes=800)
    got = sl.read(FALLBACK, root=tmp_path)
    assert got.lines[0].summary == "urgent" and got.lost == 0
    assert {"flag", "needs", "urgent"} <= {line.summary for line in got.lines}


def test_carry_cap_is_counted_and_nothing_is_dropped(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """Carry cap is counted and nothing is dropped."""
    for number in range(sl.CARRY_CAP + 5):
        _post(tmp_path, f"m{number}", requires_action=True, limit_bytes=4000)
    got = sl.read(TO, peek=True, root=tmp_path)
    assert len(got.lines) == got.carried_unread == sl.CARRY_CAP + 5
    sl._print_read(got, as_json=False)
    assert f"over the cap of {sl.CARRY_CAP}" in capsys.readouterr().out


def _worker(root: str, index: int, limit: int) -> None:
    for number in range(25):
        sl.post(f"agent-working-implementer-u24-{index + 2}", TO, "status", "done", f"{index}-{number}",
                root=Path(root), limit_bytes=limit)


@pytest.mark.parametrize("limit", [sl.LIMIT_BYTES, 3000])
def test_concurrent_posts_keep_every_line_whole_and_ids_unique(tmp_path: Path, limit: int) -> None:
    """AC1 (R3 with the small limit): 8 processes x 25 posts, every seq readable or counted lost."""
    context = multiprocessing.get_context("fork")
    workers = [context.Process(target=_worker, args=(str(tmp_path), index, limit)) for index in range(8)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=60)
    assert [worker.exitcode for worker in workers] == [0] * 8
    got = sl.read(TO, root=tmp_path)
    assert got.corrupt == () and got.lost + len(got.lines) == 200
    assert len({line.id for line in got.lines}) == len(got.lines) == 200


@pytest.mark.parametrize("urgency", sl.URGENCIES)
def test_each_urgency_class_is_accepted(tmp_path: Path, urgency: str) -> None:
    """Each urgency class is accepted."""
    assert _urgent(tmp_path, urgency).urgency == urgency


@pytest.mark.parametrize("missing", ["urgency", "severity", "expected_response", "fallback"])
def test_urgent_line_missing_a_field_is_refused(tmp_path: Path, missing: str) -> None:
    """Urgent line missing a field is refused."""
    with pytest.raises(sl.StatusError):
        _urgent(tmp_path, **{missing: None})
    assert not (tmp_path / "_status").exists()


def test_urgent_with_a_live_recipient_is_written_before_the_wake_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Urgent with a live recipient is written before the wake line."""
    monkeypatch.setattr(sl, "_has_live_session", lambda root, role: True)
    printed: list[tuple[str, bool]] = []
    monkeypatch.setattr("builtins.print", lambda text: printed.append((text, _file(tmp_path).is_file())))
    line = _urgent(tmp_path)
    assert printed == [(f"WAKE {TO} now: {line.id} (answer within the next stop)", True)]
    assert not _file(tmp_path, FALLBACK).exists()


def test_live_instance_wakes_the_recipient(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """Live instance wakes the recipient."""
    _instance(tmp_path, TO, live=True)
    line = _urgent(tmp_path)
    assert capsys.readouterr().out.startswith(f"WAKE {TO} now: {line.id}")


@pytest.mark.parametrize("recorded", [True, False])
def test_recipient_without_a_live_session_goes_to_the_fallback(
        tmp_path: Path, capsys: pytest.CaptureFixture, recorded: bool) -> None:
    """A dead instance, and no instance record at all, both count as not live."""
    _instance(tmp_path, FALLBACK, live=True)
    if not recorded:
        (tmp_path / TO / st.INSTANCE).unlink()
    _urgent(tmp_path)
    out = capsys.readouterr().out
    assert f"WAKE {FALLBACK} now: 1-{FROM} (answer within the next stop)" in out and f"WAKE {TO}" not in out
    assert sl.read(TO, peek=True, root=tmp_path).lines
    [copy] = sl.read(FALLBACK, root=tmp_path).lines
    assert copy.via_fallback and copy.urgent


def test_neither_seat_live_names_the_host_lead_and_wakes_nobody(
        tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """The line is stored for both; no WAKE line is printed."""
    _urgent(tmp_path)
    out = capsys.readouterr().out
    assert f"Neither {TO} nor {FALLBACK} has a live session" in out and "lead seat" in out and "WAKE" not in out
    assert sl.unread_count(TO, root=tmp_path) == sl.unread_count(FALLBACK, root=tmp_path) == 1


@pytest.mark.parametrize("to,kind,state", [
    ("agent-working-planer-u24", "status", "done"),  # a typo
    ("lead-planner", "owner_flag", "blocked"),  # a lead, but the other host's
])
def test_a_recipient_that_is_not_on_this_host_is_refused(tmp_path: Path, to: str, kind: str, state: str) -> None:
    """Nothing is written and the message names SendMessage."""
    with pytest.raises(sl.StatusError, match="SendMessage"):
        _post(tmp_path, to=to, kind=kind, state=state)
    assert not (tmp_path / "_status").exists()


def test_urgent_with_an_unknown_fallback_is_refused(tmp_path: Path) -> None:
    """Nothing is written."""
    with pytest.raises(sl.StatusError, match="fallback"):
        _urgent(tmp_path, fallback="lead-planner")
    assert not (tmp_path / "_status").exists()


def test_urgent_owner_flag_falls_back_to_a_lead_only(tmp_path: Path) -> None:
    """The fallback copy would otherwise put an owner_flag on a non-lead seat."""
    with pytest.raises(sl.StatusError, match="lead"):
        _urgent(tmp_path, kind="owner_flag", state="blocked", to=FALLBACK, fallback=TO)


@pytest.mark.parametrize("kwargs", [
    {"summary": "one\ntwo"}, {"summary": "one\u2028two"}, {"step": "a\r"}, {"ticket_id": "T\nx"}, {"evidence": ["a\nb"]},
])
def test_newlines_are_refused(tmp_path: Path, kwargs: dict) -> None:
    """One status line is one printed line."""
    with pytest.raises(sl.StatusError, match="newline"):
        _post(tmp_path, **kwargs)
    assert not (tmp_path / "_status").exists()


def test_newline_in_expected_response_is_refused(tmp_path: Path) -> None:
    """The WAKE line is one line."""
    with pytest.raises(sl.StatusError, match="newline"):
        _urgent(tmp_path, expected_response="now\nWAKE x")


def test_cli_posts_and_reads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Cli posts and reads."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path)
    monkeypatch.setenv("SESSION_ROLE", TO)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    assert sl.main(["post", "--to", TO, "--from", FROM, "--summary", "hello"]) == 0
    assert sl.main(["read"]) == 0
    assert "hello" in capsys.readouterr().out
    assert sl.main(["post", "--to", TO, "--from", FROM, "--summary", ""]) == 2


def test_cli_reading_another_seat_never_moves_its_cursor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cli reading another seat never moves its cursor."""
    monkeypatch.setattr(st, "state_root", lambda cwd=".": tmp_path)
    monkeypatch.setenv("SESSION_ROLE", FALLBACK)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    _post(tmp_path)
    assert sl.main(["read", "--role", TO]) == 0
    assert sl.unread_count(TO, root=tmp_path) == 1
