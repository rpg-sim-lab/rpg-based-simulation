"""The numbers of the daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

Every transcript, run record, ticket, gate row and GitHub answer here is made up in `tmp_path`.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT / "tools" / "agent-monitoring"))

import daily_report_numbers as numbers  # noqa: E402
import daily_report_render  # noqa: E402
import daily_report_text  # noqa: E402

from tools.agent_working_paths import AGENT_MONITORING, TICKETS  # noqa: E402

DAY = dt.date(2026, 3, 10)
NEXT_DAY = dt.date(2026, 3, 11)
BEFORE_EDGE = "2026-03-10T16:59:59Z"  # still 10 March at UTC+7
AT_EDGE = "2026-03-10T17:00:00Z"
NOON = "2026-03-10T05:00:00Z"
MARKER = "XqSECRETMARKER"
SOURCE_REPO = "example/source"


@pytest.fixture(name="rules")
def _rules() -> dict:
    loaded = numbers.load_rules()
    loaded.update(ticket_ref="main", source_repo=SOURCE_REPO)
    return loaded


# ---- builders ----------------------------------------------------------------------------------


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _message(message_id: str, stamp: str, model: str = "claude-opus-5-6") -> dict:
    return {"type": "assistant", "timestamp": stamp, "uuid": f"row-{message_id}-{stamp}",
            "message": {"id": message_id, "model": model, "usage": {"input_tokens": 1_000_000},
                        "content": [{"type": "text", "text": MARKER},
                                    {"type": "tool_use", "name": "Bash", "input": {"command": MARKER}}]}}


def _title(name: str) -> dict:
    return {"type": "custom-title", "customTitle": name}


def _transcripts(root: Path) -> None:
    project = root / "-x-rpg-based-simulation"
    peer = {"type": "user", "timestamp": NOON, "uuid": "peer-1", "origin": {"kind": "peer"},
            "message": {"content": f"Another Claude session sent a message:\n{MARKER}"}}
    queued = {"type": "attachment", "timestamp": NOON, "uuid": "peer-2",
              "attachment": {"type": "queued_command",
                             "prompt": f'<cross-session-message from="a">{MARKER}</cross-session-message>'}}
    typed = {"type": "user", "timestamp": NOON, "uuid": "typed-1",
             "message": {"content": f'<cross-session-message from="a">{MARKER}'}}
    summary = {"type": "user", "timestamp": NOON, "uuid": "sum-1", "isCompactSummary": True,
               "message": {"content": MARKER}}
    tool = {"type": "user", "timestamp": NOON, "uuid": "tool-1",
            "message": {"content": [{"type": "tool_result", "content": MARKER}]}}
    _write(project / "plan.jsonl", [
        _title("a-planner-x"), _message("m1", BEFORE_EDGE), _message("m1", BEFORE_EDGE), _message("m2", AT_EDGE),
        peer, peer, queued, typed, summary, tool, _message("m3", NOON, model="claude-opus-4-1"),
        {"type": "summary", "summary": MARKER}])
    _write(project / "plan" / "subagents" / "agent-1.jsonl",
           [_message("m4", NOON), {**summary, "uuid": "sum-helper"}, {**peer, "uuid": "peer-helper"}])
    _write(project / "build.jsonl", [_title("a-implementer-x"), _message("m5", NOON)])
    _write(project / "odd.jsonl", [_title(MARKER), _message("m6", NOON)])
    _write(root / "-x-rpg-wt-a" / "work.jsonl", [_message("m7", NOON)])
    _write(root / "-x-rpg-wt-probe" / "probe.jsonl", [_message("m8", NOON)])
    _write(root / "-x-unrelated" / "u.jsonl", [_message("m9", NOON)])


def _run(state_root: Path, run_id: str, **over: Any) -> None:
    """A run record; `over` replaces any of its fields."""
    record = {"run_id": run_id, "ticket_id": "TCK-X", "seat": "a-implementer-slot", "role": "r", "phase": "build",
              "step": "s", "planner": "p", "host_lead": "l", "session_id": run_id, "worktree": "w", "branch": "b",
              "base_sha": "0", "supervisor": None, "started_at": NOON, "deadline_at": NOON,
              "max_budget_usd": 1.0, "status": "ok", "ended_at": NOON, "cost_usd": 0.5,
              "denials": [], "question": MARKER, "evidence": [MARKER], **over}
    folder = state_root / "_runs" / record["ticket_id"] / run_id
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps(record), encoding="utf-8")


def _git(repo: Path, *args: str, stamp: str = NOON) -> None:
    env = {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_NAME": "t",
           "GIT_AUTHOR_EMAIL": "t@example.org", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.org"}
    subprocess.run(["git", *args], cwd=str(repo), env=env, check=True, capture_output=True)


def _ticket(repo: Path, state: str, ticket: str, date: str = "2026-03-08", tier: str = "standard") -> Path:
    path = repo / TICKETS / state / f"{ticket}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nlayer: ai\ndate: {date}\n---\n\n# {ticket}\n\n## Title\nTitle of {ticket}\n\n"
                    f"## Tier\n{tier}\n\n## Request Summary\n{ticket}\n", encoding="utf-8")
    return path


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _ticket(repo, "todos", "TCK-WAITS")
    moving = _ticket(repo, "todos", "TCK-MOVES")
    _ticket(repo, "inprogress", "TCK-STUCK")
    _git(repo, "add", ".", stamp="2026-02-20T05:00:00Z")
    _git(repo, "commit", "-m", "before", stamp="2026-02-20T05:00:00Z")
    done = repo / TICKETS / "done" / moving.name
    done.parent.mkdir(parents=True, exist_ok=True)
    moving.rename(done)
    _ticket(repo, "done", "TCK-FAST", date=DAY.isoformat(), tier="hotfix")
    _ticket(repo, "todos", "TCK-NEW", date=DAY.isoformat())
    _git(repo, "add", "-A", stamp=BEFORE_EDGE)
    _git(repo, "commit", "-m", "in the day", stamp=BEFORE_EDGE)
    _ticket(repo, "todos", "TCK-LATE", date=NEXT_DAY.isoformat())
    _git(repo, "add", "-A", stamp=AT_EDGE)
    _git(repo, "commit", "-m", "next day", stamp=AT_EDGE)
    return repo


def _verdict(vid: str, ticket: str, stamp: str, *, blocking: bool, gate: str = "g") -> dict:
    return {"ts": stamp, "gate_verdict_id": vid, "ticket_id": ticket, "gate_id": gate, "execution_mode": "hand",
            "verdict": "FAIL" if blocking or vid.startswith("warn") else "PASS", "blocking": blocking,
            "inputs_ref": {"head_sha": vid}}


ROWS = [
    _verdict("warn-1", "TCK-MOVES", NOON, blocking=False),
    _verdict("fixed-1", "TCK-FAST", "2026-03-10T05:00:00Z", blocking=True),
    _verdict("fixed-2", "TCK-FAST", "2026-03-10T06:00:00Z", blocking=False),
    _verdict("open-1", "TCK-MOVES", "2026-03-10T07:00:00Z", blocking=True, gate="other"),
    _verdict("nobody", "TCK-X", NOON, blocking=True),
    _verdict("later", "TCK-MOVES", AT_EDGE, blocking=True, gate="late"),
]


def _gh(prs: list[dict], runs: list[dict], calls: list | None = None) -> numbers.RunGh:
    def call(args: list[str]) -> str:
        if calls is not None:
            calls.append(args)
        return json.dumps(prs if args[0] == "pr" else {"workflow_runs": runs})
    return call


def _pr(number: int, merged: str) -> dict:
    return {"number": number, "mergedAt": merged, "headRefName": f"a/b{number}", "headRefOid": "head"}


def _check(conclusion: str, updated: str, sha: str = "head") -> dict:
    return {"conclusion": conclusion, "created_at": "2026-03-10T00:00:00Z", "updated_at": updated, "head_sha": sha}


def _sources(tmp_path: Path, gh: numbers.RunGh, transcripts: str = "projects") -> numbers.Sources:
    return numbers.Sources(repo=tmp_path / "repo", state_root=tmp_path / "state",
                           transcript_root=tmp_path / transcripts, gh=gh, host="u24desktop")


def _everything(tmp_path: Path) -> None:
    _transcripts(tmp_path / "projects")
    repo = _repo(tmp_path)
    _write(repo / AGENT_MONITORING / "data" / "2026-W11" / "gate_verdicts.jsonl", ROWS)
    _run(tmp_path / "state", "r1", session_id="work", ticket_id="TCK-MOVES")
    _run(tmp_path / "state", "r2", status="blocked", denials=[{"command": MARKER}] * 2)
    _run(tmp_path / "state", "r3", status="failed", started_at=AT_EDGE)


# ---- tests -------------------------------------------------------------------------------------


def test_day_runs_from_midnight_to_midnight_at_the_offset(rules: dict) -> None:
    """The bounds and the default day."""
    start, end = numbers.day_bounds(DAY, rules)
    assert (start.isoformat(), end.isoformat()) == ("2026-03-09T17:00:00+00:00", "2026-03-10T17:00:00+00:00")
    assert numbers.yesterday(rules, dt.datetime(2026, 3, 10, 17, tzinfo=dt.timezone.utc)) == DAY


def test_transcripts_are_counted_per_day_group_and_seat(tmp_path: Path, rules: dict) -> None:
    """The day edge, one message id once, each group, compactions, peer messages and unpriced models."""
    _transcripts(tmp_path)
    runs = {"work": numbers.token_report_runs.HeadlessRun("r1", "work", "a-implementer-slot", "r", "TCK-X", "build")}
    counted = numbers.count_transcripts(tmp_path, [DAY, NEXT_DAY], rules, runs)
    day = counted[DAY.isoformat()]
    # one message id on two rows counts once; 4 USD per priced message of a million input tokens
    assert day["cost_usd"]["groups"] == {"planning": 4.0, "building": 4.0, "helpers": 4.0, "workers": 4.0,
                                         "other": 4.0}
    assert day["cost_usd"]["total"] == 20.0
    assert day["cost_usd"]["seats"] == {"a-implementer-slot": 4.0, "a-implementer-x": 4.0, "a-planner-x": 8.0,
                                        "unnamed": 4.0}
    assert day["peer_messages"] == 2  # one user row and one queued one; the helper's and the typed one are none
    assert day["compactions"] == {"a-planner-x": 1}  # the helper's is not the seat's
    assert day["models_without_price"] == ["claude-opus-4-1"]
    assert day["folders_read"] == 2
    assert counted[NEXT_DAY.isoformat()]["cost_usd"]["total"] == 4.0


def test_a_file_older_than_the_day_is_not_read(tmp_path: Path, rules: dict) -> None:
    """The file time is the coarse filter."""
    _transcripts(tmp_path)
    old = dt.datetime(2026, 3, 1, tzinfo=dt.timezone.utc).timestamp()
    os.utime(tmp_path / "-x-rpg-wt-a" / "work.jsonl", (old, old))
    counted = numbers.count_transcripts(tmp_path, [DAY], rules, {})
    assert counted[DAY.isoformat()]["cost_usd"]["total"] == 16.0


def test_worker_runs_of_the_day(tmp_path: Path, rules: dict) -> None:
    """Runs started in the day, with their denials counted."""
    _run(tmp_path, "r1")
    _run(tmp_path, "r2", status="question", denials=[{}, {}], started_at=BEFORE_EDGE, question_for="a-planner")
    _run(tmp_path, "r3", started_at=AT_EDGE)
    found = numbers.worker_runs(tmp_path, DAY, rules)
    assert [(r["status"], r["denials"], r["stopped_early"]) for r in found] == [("ok", 0, False), ("question", 2, True)]
    assert [(r["question_for"], r["taken_up"]) for r in found] == [(None, True), ("a-planner", True)]
    ends = {"ok": 1, "question": 1}  # the next day's run is not yet one
    assert [(r["planner"], r["ticket_run_ends"]) for r in found] == [("p", ends), ("p", ends)]


def test_only_the_form_of_a_seat_name_passes_as_the_one_asked(tmp_path: Path, rules: dict) -> None:
    """A worker writes the field itself; the last run of a ticket was not taken up."""
    _run(tmp_path, "r1", status="question", question_for=f"the planner: {MARKER}")
    (found,) = numbers.worker_runs(tmp_path, DAY, rules)
    assert (found["question_for"], found["taken_up"]) == (None, False)


def test_prices_are_per_model_version(rules: dict) -> None:
    """A model version that is not listed has no price."""
    rows = rules["prices_usd_per_mtok"]
    assert numbers.price_of("claude-haiku-5-5-20260101", rows)["output"] == 0.5
    assert numbers.price_of("claude-sonnet-5-5", rows)["output"] == 10.0
    assert numbers.price_of("claude-sonnet-4-5", rows) is None


def test_one_disk_entry_per_file_system(tmp_path: Path) -> None:
    """Two folders on one file system are one entry, under the first."""
    (tmp_path / "sub").mkdir()
    found = numbers.disk([tmp_path, tmp_path / "sub"])
    assert [entry["path"] for entry in found] == [str(tmp_path)]
    assert found[0]["free_gb"] >= 0


def test_a_day_has_ended_at_its_last_midnight(rules: dict) -> None:
    """The end of the day at the offset."""
    end = dt.datetime(2026, 3, 10, 17, tzinfo=dt.timezone.utc)
    assert numbers.has_ended(DAY, rules, end)
    assert not numbers.has_ended(DAY, rules, end - dt.timedelta(seconds=1))


def test_a_number_per_pr_is_averaged_over_all_prs() -> None:
    """Sum of the days by the sum of their PRs, not the average of the daily ratios."""
    def one(cost: float, peers: int, merged: int) -> dict:
        transcripts = {"cost_usd": {"total": cost, "groups": {"planning": 0, "building": 0, "helpers": 0,
                                                               "workers": 0, "other": 0}},
                       "peer_messages": peers, "compactions": {}}
        return {"hosts": {"h": {"transcripts": transcripts, "worker_runs": []}},
                "project": {"tickets": None, "pull_requests": {"merged": merged}}}

    found = numbers.usual([one(10.0, 2, 1), one(20.0, 6, 9), one(5.0, 1, 0)], "h")
    assert found["values"]["cost_per_pr"] == 3.5
    assert found["values"]["messages_per_pr"] == 0.9
    assert (found["counts"]["cost_per_pr"], found["counts"]["failed_check_prs"]) == (3, 0)


def test_ticket_moves_between_the_start_and_the_end_of_the_day(tmp_path: Path, rules: dict) -> None:
    """New, closed, waiting and in progress from the two commits around the day."""
    moves = numbers.ticket_moves(_repo(tmp_path), DAY, rules)
    assert [t["id"] for t in moves["new"]] == ["TCK-FAST", "TCK-NEW"]
    assert moves["closed"] == [
        {"id": "TCK-FAST", "title": "Title of TCK-FAST", "layer": "ai", "tier": "hotfix", "age_days": 0},
        {"id": "TCK-MOVES", "title": "Title of TCK-MOVES", "layer": "ai", "tier": "standard", "age_days": 2}]
    assert moves["waiting"] == 2
    assert [(t["id"], t["days_untouched"]) for t in moves["in_progress"]] == [("TCK-STUCK", 18)]
    assert "TCK-LATE" not in moves["ids_on_main"]
    assert moves["done_long_ago"] == []
    assert moves["in_progress"][0]["touched"] == "2026-02-20"


def test_only_blocking_rows_of_tickets_on_main_are_failures(rules: dict) -> None:
    """A fixed check counts as failed first, not as closed with a failed check."""
    found = numbers.closing_checks(ROWS, DAY, {"TCK-MOVES", "TCK-FAST"}, {"TCK-MOVES", "TCK-FAST"}, rules)
    assert found == {"verdicts": 4, "checks": 3, "failed_first": 2, "closed_failed": ["TCK-MOVES"],
                     "unresolved": [{"id": "open-1", "ticket": "TCK-MOVES"}]}


def test_a_report_only_fail_is_no_failure(rules: dict) -> None:
    """A FAIL with `blocking` false holds report-only findings."""
    found = numbers.closing_checks(ROWS[:1], DAY, {"TCK-MOVES"}, {"TCK-MOVES"}, rules)
    assert (found["failed_first"], found["closed_failed"], found["unresolved"]) == (0, [], [])


def test_pull_requests_of_the_day(rules: dict) -> None:
    """Merged in the day, a failed check on an older head, and the wait after the last check of the merged head."""
    prs = [_pr(1, "2026-03-10T12:00:00Z"), _pr(2, AT_EDGE)]
    runs = [_check("failure", "2026-03-10T01:00:00Z", sha="older"), _check("success", "2026-03-10T06:00:00Z"),
            _check("success", "2026-03-10T11:00:00Z")]
    calls: list = []
    found = numbers.pull_requests(_gh(prs, runs, calls), DAY, rules)
    assert found == {"merged": 1, "failed_check": 1, "wait_minutes_middle": 60, "waited_over_limit": 0}
    assert calls[0][calls[0].index("--search") + 1] == "merged:2026-03-09T17:00:00Z..2026-03-10T16:59:59Z"
    assert "branch=a%2Fb1" in calls[1][1]
    calls.clear()
    assert numbers.pull_requests(_gh(prs, runs, calls), DAY, rules, checks=False)["failed_check"] is None
    assert len(calls) == 1


def test_a_wait_over_the_limit_is_counted(rules: dict) -> None:
    """Six hours is over the limit of five."""
    found = numbers.pull_requests(
        _gh([_pr(1, "2026-03-10T12:00:00Z")], [_check("success", "2026-03-10T06:00:00Z")]), DAY, rules)
    assert (found["wait_minutes_middle"], found["waited_over_limit"]) == (360, 1)


def test_the_day_holds_every_part_and_no_transcript_text(tmp_path: Path, rules: dict) -> None:
    """The marker sits in every text field of the transcripts and run records."""
    _everything(tmp_path)
    record = numbers.collect_day(DAY, rules, _sources(tmp_path, _gh([_pr(1, NOON)], [])))
    assert record["missing"] == []
    here = record["hosts"]["u24desktop"]
    assert here["transcripts"]["cost_usd"]["groups"]["workers"] == 4.0
    assert [r["ticket"] for r in here["worker_runs"]] == ["TCK-MOVES", "TCK-X"]
    assert [r["ticket_done"] for r in here["worker_runs"]] == [True, False]
    assert here["disk"][0]["free_gb"] >= 0
    assert here["worker_built"] == ["TCK-MOVES"]
    assert record["project"]["closing_checks"]["closed_failed"] == ["TCK-MOVES"]
    assert record["project"]["closing_checks"]["unresolved"] == [{"id": "open-1", "ticket": "TCK-MOVES", "old": False}]
    assert not {"ids_on_main", "done_long_ago", "done_by_now"} & set(record["project"]["tickets"])
    assert record["project"]["pull_requests"]["merged"] == 1
    assert MARKER not in json.dumps(record)
    usual = numbers.usual([record], "u24desktop")
    assert MARKER not in daily_report_render.render(record, usual, rules)
    given = daily_report_text.given_data(record, usual, rules)
    assert MARKER not in daily_report_text.prompt(given, rules)


def test_a_part_that_cannot_be_read_is_named_and_the_others_stay(tmp_path: Path, rules: dict) -> None:
    """The reason carries no message text."""
    _everything(tmp_path)

    def broken(args: list[str]) -> str:
        raise OSError(MARKER)

    record = numbers.collect_day(DAY, rules, _sources(tmp_path, broken, transcripts="nothing"))
    assert [m["part"] for m in record["missing"]] == ["transcripts", "pull requests"]
    assert record["hosts"]["u24desktop"]["transcripts"] is None
    assert record["project"]["tickets"]["waiting"] == 2
    assert MARKER not in json.dumps(record)


def test_no_tickets_means_no_closing_checks(tmp_path: Path, rules: dict) -> None:
    """Without a repository neither part is there."""
    record = numbers.collect_day(DAY, rules, _sources(tmp_path, _gh([], [])))
    assert {"tickets", "closing checks"} <= {m["part"] for m in record["missing"]}


def test_the_days_before_are_made_once_and_averaged(tmp_path: Path, rules: dict) -> None:
    """Missing day files are made without check calls and then reused."""
    _everything(tmp_path)
    rules["usual_days"] = 2
    calls: list = []
    sources = _sources(tmp_path, _gh([_pr(1, NOON)], [], calls))
    record = numbers.build_day(DAY, rules, sources)
    assert record["usual"]["days"] == 2
    assert record["day_before"] == {"merged_prs": 0, "failed_check_prs": None, "waiting": 2}
    assert record["usual"]["values"]["cost_usd"] == 0.0
    assert record["usual"]["values"]["failed_check_prs"] is None
    assert len([c for c in calls if c[0] == "api"]) == 1  # the asked day only
    stored = numbers.day_file(tmp_path / "state", DAY)
    assert json.loads(stored.read_text(encoding="utf-8")) == record
    calls.clear()
    numbers.build_day(DAY, rules, sources)
    assert len([c for c in calls if c[0] == "pr"]) == 1


@pytest.mark.parametrize("failures", [1, 2])
def test_a_reading_gh_call_is_tried_twice(monkeypatch: pytest.MonkeyPatch, failures: int) -> None:
    """A second try after a timeout or an error, then the error; the single call is never repeated."""
    calls: list = []

    def run(command: list[str], **_: Any) -> subprocess.CompletedProcess:
        calls.append(command)
        if len(calls) <= failures:
            raise subprocess.TimeoutExpired(command, 60)
        return subprocess.CompletedProcess(command, 0, stdout="out")

    monkeypatch.setattr(numbers.subprocess, "run", run)
    if failures == 1:
        assert numbers.run_gh(["x"]) == "out"
    else:
        with pytest.raises(subprocess.TimeoutExpired):
            numbers.run_gh(["x"])
    assert len(calls) == 2
    calls.clear()
    with pytest.raises(subprocess.TimeoutExpired):
        numbers.gh_once(["x"])
    assert len(calls) == 1


def test_a_stored_day_with_a_missing_part_is_collected_again(tmp_path: Path, rules: dict) -> None:
    """A day made while GitHub could not be reached is not kept as it is."""
    _everything(tmp_path)
    rules["usual_days"] = 1

    def broken(args: list[str]) -> str:
        raise OSError("no network")

    first = numbers.build_day(DAY, rules, _sources(tmp_path, broken))
    assert first["usual"]["values"]["merged_prs"] is None
    again = numbers.build_day(DAY, rules, _sources(tmp_path, _gh([], [])))
    assert again["usual"]["values"]["merged_prs"] == 0


def test_host_name_is_the_one_in_the_rules(rules: dict) -> None:
    """A machine name that starts with a host of the rules is that host."""
    assert numbers.host_name(rules, "u24desktop-Virtual-Machine") == "u24desktop"
    assert numbers.host_name(rules, "somewhere") == "somewhere"
