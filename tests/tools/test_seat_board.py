"""Rules and hook side of the seat status page
(TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS)."""
from __future__ import annotations

import datetime as dt
import io
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.sessions import seat_board as sb
from tools.sessions import seat_hook
from tools.sessions import state as st

SEAT = "agent-working-planner-u24"
ROSTER: Any = SimpleNamespace(roles=(SimpleNamespace(role=SEAT, domain="agent-working", max_sessions=2),))
T0 = dt.datetime(2027, 1, 1, 10, 0, tzinfo=dt.timezone.utc)
ASK = "I have two options.\n\nWant me to use the first one?"
# Split so that the file itself holds no secret shape.
FAKE_SECRET = "gh" + "p_" + "a1B2" * 9


def _at(minutes: int) -> dt.datetime:
    return T0 + dt.timedelta(minutes=minutes)


def _bind(root: Path, seat: str = SEAT, session_id: str = "s1") -> None:
    st.record_start(root, st.Binding(session_id=session_id, role=seat, source="startup", worktree="/w", branch="b",
                                     transcript_path="", process=None, manifest_digest="d", ts="2026-12-30T00:00:00Z"))


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    """A state folder with one roster seat bound to session `s1`."""
    _bind(tmp_path)
    return tmp_path


def _note(root: Path, event: str, minute: int = 0, environ: dict | None = None, **extra: Any) -> bool:
    payload = {"hook_event_name": event, "session_id": "s1", **extra}
    return sb.note(payload, root=root, environ=environ or {}, now=_at(minute), roster=ROSTER)


def _stop(root: Path, text: str, minute: int = 0, **extra: Any) -> bool:
    return _note(root, "Stop", minute, last_assistant_message=text, **extra)


def _record(root: Path) -> dict:
    return sb.read_record(root, SEAT)


def _transcript(path: Path, *rows: dict) -> str:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return str(path)


def _row(minute: int, kind: str | None, **extra: Any) -> dict:
    row: dict = {"type": "user", "timestamp": _at(minute).isoformat().replace("+00:00", "Z"), **extra}
    if kind:
        row["origin"] = {"kind": kind}
    return row


@pytest.mark.parametrize("text,expected", [
    ("Shall I merge it?", True),
    ("Done.\n\n**Should I continue?**", True),
    ("Is this right?\n\nI will carry on.", False),
    ("Done.\n\n```\nraise ValueError('why?')\n```", False),
    ("The reviewer asked:\n\n> should this be public?", False),
    ("", False),
])
def test_a_question_is_the_last_paragraph_ending_with_a_question_mark(text: str, expected: bool) -> None:
    """Code fences and quotes do not count."""
    assert bool(sb.asks_in(text)) is expected


def test_a_merge_command_is_an_ask_for_its_pr() -> None:
    """The command inside a fence is found; a message that does not end with a question gives the one naming the PR."""
    end = "\n\n```\ngh pr merge 41 --squash\n```\n\nIt was checked on the head."
    assert sb.asks_in("Ready." + end) == [{"text": "Merge PR #41?", "pr": 41}]
    assert sb.asks_in("Is #410 next?\n\nReady." + end) == [{"text": "Merge PR #41?", "pr": 41}]
    assert sb.asks_in("Can you merge #41 and #40?\n\nBoth are green." + end) == [
        {"text": "Can you merge #41 and #40?", "pr": 41}]


def test_a_merge_command_with_a_question_is_one_ask_with_the_question_as_text() -> None:
    """One ask, not two."""
    (ask,) = sb.asks_in("`gh pr merge 41`\n\nMerge it now?")
    assert ask == {"text": "Merge it now?", "pr": 41}


@pytest.mark.parametrize("question,pr", [
    ("May I merge PR #1542?", 1542),
    ("Will you merge PR 1542, and #1542 only?", 1542),
    ("May I make this fix on the branch of PR #1542?", None),
    ("Do you merge #41 or #42 first?", None),
    ("Should the merged PR #41 be taken back?", None),
    ("May I merge it now?", None),
])
def test_a_merge_question_without_a_command_is_for_the_one_pr_it_names(question: str, pr: int | None) -> None:
    """In any other question a number is only context."""
    assert sb.asks_in("It is green.\n\n" + question) == [{"text": question, "pr": pr}]


def test_an_ask_is_at_most_400_characters() -> None:
    """The end is kept."""
    (ask,) = sb.asks_in("word " * 200 + "now?")
    assert len(ask["text"]) <= 400 and ask["text"].endswith("now?")


def test_the_same_question_keeps_its_first_time_and_a_new_merge_ask_replaces_the_old(root: Path) -> None:
    """Repeats and replacements."""
    _stop(root, ASK, 1)
    _stop(root, ASK, 5)
    assert [a["at"] for a in _record(root)["asks"]] == [_at(1).isoformat()]
    _stop(root, "`gh pr merge 41`\n\nMerge the first head?", 6)
    _stop(root, "`gh pr merge 41`\n\nMerge the second head?", 7)
    merges = [a for a in _record(root)["asks"] if a["pr"] == 41]
    assert [(a["text"], a["at"]) for a in merges] == [("Merge the second head?", _at(7).isoformat())]


@pytest.mark.parametrize("row", [
    _row(2, "peer"),
    _row(2, "task-notification"),
    _row(2, "scheduled"),
    _row(2, None, isCompactSummary=True),
    _row(-2, "human"),
])
def test_only_a_later_human_record_closes_a_question(root: Path, tmp_path: Path, row: dict) -> None:
    """Peer, task, schedule, compaction summary and an older human record leave it open."""
    path = _transcript(tmp_path / "t.jsonl", row)
    _stop(root, ASK, 0, transcript_path=path)
    assert _record(root)["status"] == "needs_you"
    _stop(root, "Noted.", 3, transcript_path=path)
    assert _record(root)["status"] == "needs_you" and len(_record(root)["asks"]) == 1


def test_a_human_record_closes_the_question(root: Path, tmp_path: Path) -> None:
    """Also when a peer message follows it."""
    path = _transcript(tmp_path / "t.jsonl", _row(2, "human"), _row(3, "peer"))
    _stop(root, ASK, 0, transcript_path=path)
    _stop(root, "Noted.", 4, transcript_path=path)
    assert (_record(root)["status"], _record(root)["asks"]) == ("idle", [])


@pytest.mark.parametrize("fields,left", [
    ({"turnOrigin": "human", "promptSource": "queued"}, 0),
    ({"turnOrigin": "human"}, 1),
    ({"turnOrigin": "peer", "promptSource": "system"}, 1),
    ({"turnOrigin": "human", "promptSource": "queued", "origin": {"kind": "peer"}}, 1),
])
def test_an_answer_without_an_origin_is_known_by_its_turn(tmp_path: Path, fields: dict, left: int) -> None:
    """As one host writes them. The output of a command that the owner ran in the window has no `promptSource`."""
    path = _transcript(tmp_path / "t.jsonl", {"type": "user", "timestamp": _at(2).isoformat(), **fields})
    assert len(sb.open_asks([{"text": "Shall I?", "pr": None, "at": T0.isoformat()}], path)) == left


def test_a_question_asked_again_after_its_answer_is_a_new_one(root: Path, tmp_path: Path) -> None:
    """It opens with the new time."""
    path = _transcript(tmp_path / "t.jsonl", _row(2, "human"))
    _stop(root, ASK, 0, transcript_path=path)
    _stop(root, ASK, 5, transcript_path=path)
    assert [a["at"] for a in _record(root)["asks"]] == [_at(5).isoformat()]


def test_the_transcript_is_read_across_blocks(root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A line longer than a block is put together."""
    monkeypatch.setattr(sb, "BLOCK_BYTES", 64)
    path = _transcript(tmp_path / "t.jsonl", _row(2, "human"), _row(3, "peer", text="x" * 500), _row(4, "peer"))
    assert sb.newest_human(path, since=T0) == _at(2)


@pytest.mark.parametrize("state,left", [("OPEN", 1), ("MERGED", 0), ("CLOSED", 0), (None, 1)])
def test_a_merge_ask_is_closed_by_the_state_of_its_pr(state: str | None, left: int) -> None:
    """An unreadable state closes nothing."""
    asks = [{"text": "gh pr merge 41", "pr": 41, "at": T0.isoformat()}]
    assert len(sb.open_asks(asks, "", {41: state})) == left


def test_status_follows_the_events(root: Path) -> None:
    """Each event and its reason."""
    seen = []
    for minute, (event, extra) in enumerate([
        ("UserPromptSubmit", {}),
        ("Stop", {"last_assistant_message": "Done."}),
        ("UserPromptSubmit", {}),
        ("StopFailure", {}),
        ("UserPromptSubmit", {}),
        ("Interrupt", {}),
        ("SessionEnd", {"reason": "prompt_input_exit"}),
    ]):
        _note(root, event, minute, **extra)
        seen.append((_record(root)["status"], _record(root)["reason"]))
    assert seen == [("working", ""), ("idle", ""), ("working", ""), ("idle", "the turn failed"), ("working", ""),
                    ("idle", "interrupted"), ("closed", "")]


def test_a_working_line_keeps_the_time_it_started(root: Path) -> None:
    """A second prompt changes nothing."""
    assert _note(root, "UserPromptSubmit", 1) is True
    assert _note(root, "UserPromptSubmit", 9) is False
    assert _record(root)["since"] == _at(1).isoformat()


@pytest.mark.parametrize("reason", ["clear", "resume"])
def test_a_session_end_for_clear_or_resume_changes_nothing(root: Path, reason: str) -> None:
    """The seat goes on."""
    _note(root, "UserPromptSubmit")
    assert _note(root, "SessionEnd", 1, reason=reason) is False
    assert _record(root)["status"] == "working"


def test_a_permission_prompt_needs_you_until_the_tool_has_run(root: Path) -> None:
    """The older question stays open."""
    _stop(root, ASK, 0)
    _note(root, "UserPromptSubmit", 1)
    assert _note(root, "PostToolUse", 2) is False
    _note(root, "Notification", 3, notification_type="permission_prompt")
    assert (_record(root)["status"], _record(root)["reason"]) == ("needs_you", sb.PERMISSION)
    assert _note(root, "PostToolUse", 4) is True
    assert (_record(root)["status"], _record(root)["reason"]) == ("working", "")
    assert len(_record(root)["asks"]) == 1


def test_another_notification_changes_nothing(root: Path) -> None:
    """Only the permission prompt counts."""
    assert _note(root, "Notification", notification_type="idle_prompt") is False


def test_the_first_sentence_is_kept_without_markdown(root: Path) -> None:
    """At most 200 characters."""
    _stop(root, "## **Built** the `page`. The rest follows.")
    assert _record(root)["last"] == "Built the page."
    _stop(root, "word " * 100, 1)
    assert len(_record(root)["last"]) <= 200


def test_a_text_with_a_secret_shape_is_left_out(root: Path) -> None:
    """Neither the first sentence nor the ask keeps it."""
    _stop(root, f"The token is {FAKE_SECRET}.\n\nUse {FAKE_SECRET}?")
    assert _record(root)["last"] == sb.LEFT_OUT
    assert [a["text"] for a in _record(root)["asks"]] == [sb.LEFT_OUT]
    assert FAKE_SECRET not in sb.record_path(root, SEAT).read_text(encoding="utf-8")


@pytest.mark.parametrize("extra", [
    {"agent_id": "sub-1"},
    {"environ": {"HEADLESS_RUN_ID": "r1"}},
    {"session_id": "unknown"},
])
def test_a_subagent_a_worker_and_an_unknown_session_write_nothing(root: Path, extra: dict) -> None:
    """No record, no mark."""
    assert _note(root, "UserPromptSubmit", **extra) is False
    assert not (root / sb.BOARD_DIR).exists()


def test_a_session_outside_the_roster_writes_nothing(root: Path) -> None:
    """Bound, but no roster role."""
    _bind(root, "stranger", "s2")
    assert _note(root, "UserPromptSubmit", session_id="s2") is False
    assert not (root / sb.BOARD_DIR).exists()


def _row_of(status: str, reason: str = "", asks: list | None = None, function: str = "planner",
            domain: str = "testing", **record: Any) -> dict | None:
    record = {"status": status, "reason": reason, "since": _at(0).isoformat(), **record}
    return sb.seat_row(record, asks or [], domain, function, "u24")


def _page(*rows: dict) -> dict:
    others = {"workers": [], "queue": [], "prs": [], "unread": ["queue not read"]}
    return sb.build_page(list(rows), others, "u24", _at(9))


def test_an_answered_seat_is_idle_and_an_implementer_without_a_need_is_left_out() -> None:
    """The state follows the open asks, not the record."""
    assert _row_of("needs_you")["state"] == "idle"
    assert _row_of("idle", function="implementer") is None
    assert _row_of("needs_you", sb.PERMISSION, function="implementer")["ask"][1] == sb.PERMISSION


def test_the_page_has_its_sections_in_order_and_the_same_data_as_json() -> None:
    """Oldest need first; a working line carries its start."""
    new = {"text": "Newer?", "pr": None, "at": _at(5).isoformat()}
    old = {"text": "@someone <!-- older?", "pr": None, "at": _at(1).isoformat()}
    page = _page(_row_of("needs_you", asks=[new], domain="a"), _row_of("needs_you", asks=[old], domain="b"),
                 _row_of("working", domain="c"))
    text = sb.render(page)
    body, block = text.split("```json\n")
    assert json.loads(block.split("\n```")[0]) == page
    titles = ["### Needs you", "### Seats", "### Workers and test queue", "### Could not be read", "Updated "]
    assert sorted(titles, key=body.index) == titles
    assert [n["domain"] for n in page["needs"]] == ["b", "a"]
    assert "@someone" not in body and "<!--" not in body
    assert f"working since {sb._shown(sb._local(_at(0).isoformat()))}" in body
    assert [s["busy"] for s in page["seats"]] == [False, False, True]


@pytest.fixture()
def hooked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """`seat_hook` over a repository of its own, with the writer's start recorded instead of run."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    state_root = st.state_root(repo)
    _bind(state_root)
    started: list[Path] = []
    monkeypatch.setattr(sb, "start_writer", started.append)
    monkeypatch.setattr("tools.sessions.roster.load_roster", lambda *a, **k: ROSTER)
    monkeypatch.delenv("HEADLESS_RUN_ID", raising=False)

    def run(event: str, **extra: Any) -> int:
        payload = {"hook_event_name": event, "session_id": "s1", "cwd": str(repo), **extra}
        monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
        monkeypatch.setattr("sys.argv", ["seat_hook.py"])
        return seat_hook.main()

    return SimpleNamespace(run=run, root=state_root, started=started, repo=repo)


def test_the_hook_notes_the_turn_prints_nothing_and_starts_the_writer_once(
        hooked: SimpleNamespace, capsys: pytest.CaptureFixture) -> None:
    """Only a changed record starts the writer."""
    assert hooked.run("Stop", last_assistant_message=ASK) == 0
    assert hooked.run("PostToolUse") == 0
    assert capsys.readouterr().out == ""
    assert _record(hooked.root)["status"] == "needs_you"
    assert hooked.started == [hooked.root]


@pytest.mark.parametrize("extra", [{"agent_id": "sub-1"}, {"session_id": "unknown"}])
def test_the_hook_starts_no_writer_for_others(hooked: SimpleNamespace, extra: dict) -> None:
    """A subagent and an unknown session."""
    assert hooked.run("UserPromptSubmit", **extra) == 0
    assert hooked.started == []


def test_a_broken_payload_and_a_write_error_exit_0_without_output(
        hooked: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    """Also with a transcript that is not there."""
    assert hooked.run("Stop", last_assistant_message=12, transcript_path="/nowhere") == 0

    def full(*args: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(sb, "write_json", full)
    assert hooked.run("UserPromptSubmit") == 0
    monkeypatch.setattr("sys.stdin", io.StringIO("not json"))
    assert seat_hook.main() == 0
    assert capsys.readouterr().out == ""


def test_the_whole_message_is_kept_up_to_its_limit_and_scanned_first(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cut at the limit; a text with a secret is left out as a whole, also when the secret lies behind the cut."""
    assert sb.message_text("  One.\n\nTwo. ") == "One.\n\nTwo."
    assert len(sb.message_text("x" * 5000)) == sb.TEXT_CHARS
    monkeypatch.setattr(sb, "safe_text", lambda text: sb.LEFT_OUT if "SECRET" in text else text)
    assert sb.message_text("x" * 5000 + "SECRET") == sb.LEFT_OUT


def test_a_page_too_long_for_one_comment_goes_without_the_whole_messages() -> None:
    """The sentence of each seat stays."""
    at = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
    record = {"status": "idle", "since": at.isoformat(), "last": "Done.", "last_at": at.isoformat(), "text": "w" * 2000}
    others: dict = {"workers": [], "queue": [], "prs": [], "unread": []}

    def body(count: int) -> str:
        rows = [sb.seat_row(record, [], "rpg", "planner", "u24") for _ in range(count)]
        return sb.render(sb.build_page([r for r in rows if r], others, "u24", at))

    assert "w" * 2000 in body(2)
    assert "www" not in body(40) and len(body(40)) < sb.PAGE_CHARS and "Done." in body(40)


@pytest.mark.parametrize(("domain", "function", "role", "label"), [
    ("viewer", "designer", "viewer-designer", "Designer"), ("viewer", "designer", "hud-designer", "HUD designer"),
    ("rpg", "planner", "rpg-planner-ubuntu", "Planner"), ("agent-working", "designer", "agent-working-designer-u24", "Designer"),
    ("lead", "planner", "lead-planner-u24", "Lead"), ("rpg", "planner", "", "Planner")])
def test_the_label_keeps_two_designers_of_one_domain_apart(domain, function, role, label):
    assert sb.role_label(domain, function, role) == label


def test_no_two_roster_seats_of_one_host_share_a_line_on_the_page():
    """Readers key a question by host, domain and label: a shared label would hide one seat's question behind another's."""
    from tools.sessions.roster import load_roster  # noqa: PLC0415

    roles = [r for r in load_roster().roles if r.function != "implementer"]
    lines = [(r.domain, sb.role_label(r.domain, r.function, r.role), r.role.endswith("-u24"), r.role.endswith("-ubuntu")) for r in roles]
    assert len(lines) == len(set(lines))
