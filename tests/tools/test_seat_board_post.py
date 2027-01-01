"""The writer of the seat status page, with a fake `gh`
(TCK-20270101-A-STATUS-PAGE-OF-ALL-SEATS-UPDATED-BY-THEIR-HOOKS)."""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.sessions import seat_board as sb
from tools.sessions import seat_board_post as post
from tools.sessions.host_queue.ledger import CLOSED_STATUSES

PLANNER = "agent-working-planner-u24"
NOW = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
SOURCE = "owner/source"
# Split so that the file itself holds no secret shape.
FAKE_SECRET = "gh" + "p_" + "a1B2" * 9


def _role(name: str, function: str) -> SimpleNamespace:
    return SimpleNamespace(role=name, domain="agent-working", function=function, max_sessions=2)


ROLES = (_role(PLANNER, "planner"), _role("agent-working-implementer-u24", "implementer"))
ROSTER: Any = SimpleNamespace(roles=ROLES, role=lambda name: next((r for r in ROLES if r.role == name), None))


class FakeGh:
    """Answers the writer's calls; `sent` holds the bodies."""

    def __init__(self, visibility: str | None = "PRIVATE", pr_state: str | None = "OPEN") -> None:
        self.visibility, self.pr_state = visibility, pr_state
        self.sent: list[str] = []
        self.prs: list[dict] = []
        self.fail_send = False

    def __call__(self, args: list[str]) -> str:
        """The read calls."""
        if args[:2] == ["repo", "view"]:
            if self.visibility is None:
                raise OSError("no network")
            return json.dumps({"visibility": self.visibility})
        if args[:2] == ["pr", "list"]:
            return json.dumps(self.prs)
        if self.pr_state is None:
            raise OSError("no network")
        return json.dumps({"state": self.pr_state})

    def send(self, args: list[str], body: str) -> str:
        """The one write call."""
        assert args[:4] == ["api", "-X", "PATCH", "repos/owner/private/issues/comments/7"]
        if self.fail_send:
            raise OSError("no network")
        self.sent.append(json.loads(body)["body"])
        return ""


def _reach(gh: FakeGh) -> post.Reach:
    return post.Reach(gh=gh, send=gh.send, roster=ROSTER, rules={"source_repo": SOURCE}, host="u24")


def _target(root: Path, **change: Any) -> None:
    sb.write_json(root / sb.BOARD_DIR / "target.json", {"repo": "owner/private", "issue": 1, "comment": 7, **change})


def _seat(root: Path, seat: str = PLANNER, **record: Any) -> None:
    full = {"seat": seat, "status": "working", "reason": "", "since": NOW.isoformat(), "last": "", "last_at": "",
            "asks": [], "transcript": "", **record}
    sb.write_json(sb.record_path(root, seat), full)


def _page(gh: FakeGh) -> dict:
    return json.loads(gh.sent[-1].split("```json\n")[1].split("\n```")[0])


@pytest.fixture()
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A state folder with a target, a readable queue and one working seat."""
    queue = tmp_path / "queue"
    queue.mkdir()
    (queue / post.QUEUE_LEDGER).write_text("#header\n", encoding="utf-8")
    monkeypatch.setattr(post, "SETTLE_SECONDS", 0)
    _target(tmp_path, queue=str(queue))
    _seat(tmp_path)
    return tmp_path


def test_the_page_is_written_once_and_not_again_when_unchanged(root: Path) -> None:
    """The update time alone is no change."""
    gh = FakeGh()
    assert post.write_once(root, _reach(gh), NOW) is True
    assert post.write_once(root, _reach(gh), NOW + dt.timedelta(minutes=1)) is False
    assert len(gh.sent) == 1
    assert _page(gh)["seats"][0]["busy"] is True and _page(gh)["unread"] == []


@pytest.mark.parametrize("gh,repo", [
    (FakeGh(visibility="PUBLIC"), "owner/private"),
    (FakeGh(visibility=None), "owner/private"),
    (FakeGh(), SOURCE),
])
def test_nothing_is_sent_to_a_target_that_is_not_private(root: Path, gh: FakeGh, repo: str) -> None:
    """Public, unreadable, and the source repository."""
    _target(root, repo=repo)
    assert post.write_once(root, _reach(gh), NOW) is False
    assert gh.sent == []
    assert "Status page: the last write failed" in post.health_line(root)


def test_without_a_setting_file_nothing_happens(tmp_path: Path) -> None:
    """No call at all."""
    gh = FakeGh()
    post.run(tmp_path, _reach(gh))
    assert gh.sent == [] and post.health_line(tmp_path) is None


def test_the_writer_starts_as_a_script(tmp_path: Path) -> None:
    """Its imports work as the hook starts it; with no setting file it ends silently."""
    done = subprocess.run([sys.executable, post.__file__, "--root", str(tmp_path)], capture_output=True, text=True,
                          check=False)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


def test_the_private_answer_is_kept_for_a_day(root: Path) -> None:
    """Asked again after it."""
    gh = FakeGh()
    post.write_once(root, _reach(gh), NOW)
    gh.visibility = "PUBLIC"
    _seat(root, status="idle")
    assert post.write_once(root, _reach(gh), NOW + dt.timedelta(hours=1)) is True
    _seat(root, status="closed")
    assert post.write_once(root, _reach(gh), NOW + dt.timedelta(days=2)) is False


def test_a_failed_call_is_noted_and_the_next_write_tries_again(root: Path) -> None:
    """Once per write, no loop."""
    gh = FakeGh()
    gh.fail_send = True
    assert post.write_once(root, _reach(gh), NOW) is False
    assert "OSError" in post.health_line(root)
    gh.fail_send = False
    assert post.write_once(root, _reach(gh), NOW) is True
    assert post.health_line(root) is None


def test_a_record_much_newer_than_the_last_write_is_reported(root: Path) -> None:
    """More than an hour."""
    sb.write_json(root / sb.BOARD_DIR / "written.json", {"at": "2020-01-01T00:00:00+00:00"})
    assert "more than an hour" in post.health_line(root)


def test_changes_while_the_writer_works_are_written_and_a_second_writer_leaves(
        root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Three changes during the wait are one write; one during the write is not lost."""
    gh = FakeGh()
    waits: list[int] = []

    def settle(_seconds: float) -> None:
        waits.append(1)
        if len(waits) == 1:
            for status in ("idle", "closed", "idle"):
                _seat(root, status=status)
                post.run(root, _reach(gh))  # the lock is held: it only leaves the mark
        elif len(waits) == 2:
            assert len(gh.sent) == 1

    original = gh.send

    def send(args: list[str], body: str) -> str:
        if not gh.sent:
            _seat(root, status="closed")
            post.run(root, _reach(gh))
        return original(args, body)

    gh.send = send
    monkeypatch.setattr(post.time, "sleep", settle)
    post.run(root, _reach(gh))
    assert len(gh.sent) == 2
    assert _page(gh)["seats"][0]["state"] == "closed"
    with (root / sb.BOARD_DIR / "writer.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # let go


def test_a_merged_pr_closes_the_ask_and_an_unreadable_one_is_named(root: Path, tmp_path: Path) -> None:
    """Merged goes; unreadable stays and is said."""
    transcript = tmp_path / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    ask = {"text": "Merge?", "pr": 41, "at": NOW.isoformat()}
    _seat(root, status="needs_you", asks=[ask], transcript=str(transcript))
    gh = FakeGh(pr_state=None)
    post.write_once(root, _reach(gh), NOW)
    assert [n["pr"] for n in _page(gh)["needs"]] == [41] and "the state of PR #41" in _page(gh)["unread"]
    gh.pr_state = "MERGED"
    post.write_once(root, _reach(gh), NOW)
    assert _page(gh)["needs"] == [] and _page(gh)["seats"][0]["state"] == "idle"


def test_prs_of_bots_are_left_out_and_titles_with_a_secret_are_too(root: Path) -> None:
    """A merge ask gives its PR the seat's domain."""
    gh = FakeGh()
    gh.prs = [{"number": 1, "title": f"key {FAKE_SECRET}", "author": {"is_bot": False}, "headRefName": "x"},
              {"number": 2, "title": "bump", "author": {"is_bot": True}, "headRefName": "x"}]
    _seat(root, asks=[{"text": "Merge?", "pr": 1, "at": NOW.isoformat()}])
    post.write_once(root, _reach(gh), NOW)
    assert _page(gh)["prs"] == [{"n": 1, "title": sb.LEFT_OUT, "domain": "agent-working"}]
    assert FAKE_SECRET not in gh.sent[-1]
    assert f"the transcript of {PLANNER}: its questions may be answered" in _page(gh)["unread"]


def test_open_runs_and_jobs_are_listed_and_broken_ones_are_named(root: Path, tmp_path: Path) -> None:
    """Ended runs are left out, and jobs in every closed state of the queue."""
    run = {"ticket_id": "TCK-X", "role": PLANNER, "started_at": "2027-01-01T11:00:00Z", "ended_at": None}
    for name, text in (("r1", json.dumps(run)), ("r2", json.dumps({**run, "ended_at": "x"})), ("r3", "{broken")):
        folder = root / "_runs" / "TCK-X" / name
        folder.mkdir(parents=True)
        (folder / "run.json").write_text(text, encoding="utf-8")
    job = ["q1", PLANNER, "kit", "sha", "head", "-", "running", "-", "-", "-", "2027-01-01T11:00:00Z", "-",
           "2027-01-01T11:05:00Z", "-"]
    done = [[f"q-{state}", *job[1:6], state, *job[7:]] for state in sorted(CLOSED_STATUSES)]
    ledger = tmp_path / "queue" / post.QUEUE_LEDGER
    ledger.write_text("#header\n" + "".join("\t".join(row) + "\n" for row in (job, *done)), encoding="utf-8")
    gh = FakeGh()
    post.write_once(root, _reach(gh), NOW)
    page = _page(gh)
    assert [(w["ticket"], w["domain"], w["host"]) for w in page["workers"]] == [("TCK-X", "agent-working", "u24")]
    assert [(q["status"], bool(q["started"])) for q in page["queue"]] == [("running", True)]
    assert page["unread"] == ["a worker run record"]
    ledger.write_text("one\ttwo\n", encoding="utf-8")
    post.write_once(root, _reach(gh), NOW)
    assert "the test queue: its format is not known" in _page(gh)["unread"] and _page(gh)["queue"] == []


def test_a_host_without_a_test_queue_reports_nothing_unread(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No folder in the setting file and none in the environment: this host has no queue."""
    monkeypatch.delenv("HOST_QUEUE_ROOT", raising=False)
    page = post.gather(root, _reach(FakeGh()), {}, NOW)
    assert (page["queue"], page["unread"]) == ([], [])
