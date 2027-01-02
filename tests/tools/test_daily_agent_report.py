"""The rendered daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

Every day file here is made up; no transcript, repository or GitHub call is used.
"""
from __future__ import annotations

import configparser
import copy
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT / "tools" / "agent-monitoring"))

import daily_agent_report  # noqa: E402
import daily_report_numbers as numbers  # noqa: E402
import daily_report_render as render  # noqa: E402
import daily_report_text as text_part  # noqa: E402

HOST = "u24desktop"
HEADINGS = ["## Agent work, 10 March 2026", "### Errors and warnings", "### How tickets moved", "### Numbers",
            "### Extra: what the agents built"]


@pytest.fixture(name="rules")
def _rules() -> dict:
    loaded = numbers.load_rules()
    loaded["hosts"], loaded["switched_off"] = [HOST], {}
    return loaded


def _run(ticket: str = "TCK-A", status: str = "ok", *, denials: int = 0, ends: dict[str, int] | None = None) -> dict:
    return {"ticket": ticket, "status": status, "phase": "build", "seat": "a-implementer-slot", "planner": "a-planner",
            "cost_usd": 1.0, "denials": denials, "stopped_early": status not in ("ok", "waiting_host"), "ticket_run_ends": ends or {status: 1}}


def _ticket(ticket: str, *, tier: str = "standard", layer: str = "ai", age: int = 0, days: int = 0) -> dict:
    return {"id": ticket, "title": f"Title of {ticket}", "layer": layer, "tier": tier, "age_days": age,
            "days_untouched": days, "touched": "2026-02-01"}


def _record() -> dict:
    groups = {"planning": 40.0, "building": 30.0, "helpers": 20.0, "workers": 10.0, "other": 0.0}
    here = {"transcripts": {"cost_usd": {"total": 100.0, "groups": groups, "seats": {}}, "peer_messages": 30,
                            "compactions": {"a-planner": 2}, "models_without_price": []},
            "worker_runs": [_run()], "worker_built": ["TCK-A"],
            "disk": [{"path": "/", "free_gb": 50.0, "used_share": 0.5}]}
    tickets = {"new": [_ticket("TCK-A")], "closed": [_ticket("TCK-A"), _ticket("TCK-B", tier="hotfix", age=3)],
               "waiting": 4, "in_progress": [_ticket("TCK-C")]}
    checks = {"verdicts": 3, "checks": 2, "failed_first": 1, "closed_failed": [], "unresolved": []}
    prs = {"merged": 10, "failed_check": 2, "wait_minutes_middle": 20, "waited_over_limit": 0}
    return {"v": 2, "day": "2026-03-10", "hosts": {HOST: here},
            "project": {"tickets": tickets, "closing_checks": checks, "pull_requests": prs}, "missing": [],
            "day_before": {"merged_prs": 10, "failed_check_prs": 6, "waiting": 6}}


def _usual(rules: dict, **values: float) -> dict:
    base = numbers.usual([_record()] * rules["usual_days"], HOST)
    base["values"].update(values)
    return base


def _line(report: str, start: str) -> str:
    return next(line for line in report.splitlines() if line.startswith(start))


def test_the_sections_stand_in_the_order_of_the_approved_form(rules: dict) -> None:
    """Title, marker, warnings, moves, numbers, built and the footnote."""
    report = render.render(_record(), _usual(rules), rules)
    lines = report.splitlines()
    assert [line for line in lines if line.startswith("#")] == HEADINGS
    assert lines[1] == "<!-- daily-agent-report 2026-03-10 -->"
    assert "The written text is missing today" in report
    assert "No warnings for this day." in report
    assert "🔴 Serious problems: none." in report
    assert "Questions for you are asked in the session, not here." in report
    assert "| Step | 10 Mar | |" in lines
    assert "| | 10 Mar | Usual | | In short |" in lines
    assert "| Domain | Tickets | In short |" in lines
    assert lines[-1].startswith(f"¹ Estimate from list prices. PRs from both computers, cost only of {HOST}")


def test_the_tables_hold_the_counted_values(rules: dict) -> None:
    """Moves, counted short meanings and built domains."""
    report = render.render(_record(), _usual(rules), rules)
    assert _line(report, "| New tickets") == "| New tickets | 1 | 1 of them were closed the same day |"
    assert _line(report, "| Built by") == "| Built by background workers | 1 | the rest by seats |"
    assert _line(report, "| Failed a PR") == "| Failed a PR check at least once | 2 of 10 PRs | 🟢 the day before: 6 of 10 PRs |"
    assert _line(report, "| Closed") == "| Closed | 2 | 1 normal, 1 small fixes |"
    assert _line(report, "| Time from") == ("| Time from new to closed | 0 to 1 day for 1 of 2 | "
                                            "the oldest was open for 3 days |")
    assert _line(report, "| Still waiting") == "| Still waiting to start | 4 | 2 fewer than the day before |"
    assert _line(report, "| – planners") == "| – planners, designer, lead | 40 | 40 | ⚪ | 40% of all cost, usually 40% |"
    assert _line(report, "| – building").endswith("| 40 | 40 | ⚪ | workers alone: 10 |")
    assert _line(report, "| Cost per merged PR") == "| Cost per merged PR ¹ | 10 | 10 | ⚪ |  |"
    assert _line(report, "| Checks done to merge").startswith("| Checks done to merge, middle PR | 20 min | 20 min |")
    assert _line(report, "| Agent working |") == "| Agent working | 2 |  |"
    assert _line(report, "| Checks done to merge").endswith("| 0 waited over 5 hours |")


def test_layers_are_shown_under_plain_domain_names(rules: dict) -> None:
    """Listed layers under their name, every other layer under the RPG."""
    record = _record()
    layers = ("ai", "guidelines", "observability", "testing", "performance", "economy", "")
    record["project"]["tickets"]["closed"] = [_ticket(f"T{i}", layer=layer) for i, layer in enumerate(layers)]
    report = render.render(record, _usual(rules), rules, {"built": {"RPG": "more shops"}})
    built = report.split("### Extra: what the agents built")[1]
    assert "| Agent working | 3 |  |\n| RPG | 2 | more shops |\n| Testing | 2 |  |" in built


def test_a_day_before_without_check_numbers_has_no_note(rules: dict) -> None:
    """A day file made for the usual holds only the merged count."""
    record = _record()
    record["day_before"]["failed_check_prs"] = None
    report = render.render(record, _usual(rules), rules)
    assert _line(report, "| Failed a PR") == "| Failed a PR check at least once | 2 of 10 PRs |  |"


def test_colours_follow_the_change_band(rules: dict) -> None:
    """Better and worse by more than the band; merged PRs and total cost are never coloured."""
    usual = _usual(rules, messages_per_pr=2.0, cost_per_pr=14.0, compactions=1.0, merged_prs=1.0, cost_usd=1.0,
                   planning_usd=30.0)
    report = render.render(_record(), usual, rules)
    assert "| 🟠 |" in _line(report, "| Messages per")  # 3 against 2
    assert "| 🟢 |" in _line(report, "| Cost per merged")  # 10 against 14
    assert "| 🟠 |" in _line(report, "| Full memories")
    assert "| ⚪ |" in _line(report, "| Merged PRs")
    assert "| ⚪ |" in _line(report, "| Cost, USD")
    assert "| ⚪ |" in _line(report, "| – planners")  # the usual share is now 3000%, so no rise


def test_a_usual_of_fewer_days_says_how_many(rules: dict) -> None:
    """In the sentence above the table and beside a number that fewer days hold."""
    usual = numbers.usual([_record()] * 3, HOST)
    usual["counts"]["merged_prs"] = 2
    report = render.render(_record(), usual, rules)
    assert "Usual = average of the 7 days before. Only 3 of them are there." in report
    assert "| 10 (2 days) |" in _line(report, "| Merged PRs")


@pytest.mark.parametrize("part", ["transcripts", "worker_runs", "tickets", "closing_checks", "pull_requests", "disk"])
def test_a_missing_part_is_not_available_and_the_others_stay(rules: dict, part: str) -> None:
    """Each part in turn."""
    record = _record()
    where = record["hosts"][HOST] if part in record["hosts"][HOST] else record["project"]
    where[part] = None
    if part == "worker_runs":
        del record["hosts"][HOST]["worker_built"]
    record["missing"] = [{"part": part, "reason": "could not be read (OSError)"}]
    report = render.render(record, _usual(rules), rules)
    assert [line for line in report.splitlines() if line.startswith("#")] == HEADINGS
    assert f"**These parts could not be read:** {part}" in report
    if part != "disk":
        assert "not available" in report


def test_an_empty_day_renders(rules: dict) -> None:
    """No tickets, runs or PRs."""
    record = _record()
    record["project"]["tickets"].update(new=[], closed=[], in_progress=[])
    record["project"]["pull_requests"].update(merged=0, failed_check=0, wait_minutes_middle=None)
    record["hosts"][HOST]["worker_runs"] = []
    report = render.render(record, numbers.usual([], HOST), rules)
    assert "No tickets were closed." in report
    assert "| – |" in _line(report, "| Messages per")


def test_a_host_without_numbers_is_named(rules: dict) -> None:
    """A host of the rules that the day file does not hold."""
    rules["hosts"] = [HOST, "ubuntu"]
    assert "**No numbers from ubuntu**" in render.render(_record(), _usual(rules), rules)


@pytest.mark.parametrize(("since", "off"), [("2026-03-10", True), ("2026-03-11", False)])
def test_a_host_switched_off_on_purpose_is_no_warning(rules: dict, since: str, off: bool) -> None:
    """From the day it was switched off, one plain line under the numbers."""
    rules["hosts"], rules["switched_off"] = [HOST, "ubuntu"], {"ubuntu": since}
    report = render.render(_record(), _usual(rules), rules)
    assert ("No numbers from ubuntu" not in report) is off
    assert (f"The computer ubuntu is switched off since {since}." in report) is off


def _warned(rules: dict, change: Callable[[dict, dict], object]) -> str:
    record = copy.deepcopy(_record())
    change(record["hosts"][HOST], record["project"])
    return " ".join(what for _, what, _, _ in render.warnings(record, {}, rules))


def test_each_warning_starts_at_its_limit(rules: dict) -> None:
    """Above the limit (below it for the disk); a ticket is stuck from the limit on."""
    limits = rules["limits"]

    def compacted(n: int) -> str:
        return _warned(rules, lambda here, _: here["transcripts"].update(compactions={"a-planner": n}))

    def runs(n: int) -> str:
        return _warned(rules, lambda here, _: here.update(worker_runs=[_run("TCK-C", ends={"waiting_host": 9, "question": n - 1, "ok": 1})]))

    def stuck(days: int) -> str:
        return _warned(rules, lambda _, project: project["tickets"].update(in_progress=[_ticket("T", days=days)]))

    def free(gb: float) -> str:
        return _warned(rules, lambda here, _: here.update(disk=[{"path": "/", "free_gb": gb, "used_share": 0.97}]))

    assert compacted(limits["compactions_per_seat_day"]) == ""
    assert "a-planner filled its memory 9 times" in compacted(limits["compactions_per_seat_day"] + 1)
    assert runs(limits["worker_runs_per_ticket"]) == ""
    assert ('needed 15 worker runs** ("Title of TCK-C"): 9 ended while a test waited, 5 had a question, 1 finished their step'
            in runs(limits["worker_runs_per_ticket"] + 1))
    assert stuck(limits["stale_in_progress_days"] - 1) == ""
    assert "for 10 days or more**, the oldest since 2026-02-01" in stuck(limits["stale_in_progress_days"])
    assert free(limits["disk_free_gb"]) == ""
    assert "The system disk is 97% full**, 4.9 GB free" in free(limits["disk_free_gb"] - 0.1)


def test_a_day_file_without_the_ends_of_the_runs_gives_no_warning_about_them(rules: dict) -> None:
    """Day files made before the ends were counted hold only a total, and the total says nothing about the cause."""
    old = {**_run("TCK-C"), "ticket_runs": 7}
    del old["ticket_run_ends"]
    assert _warned(rules, lambda here, _: here.update(worker_runs=[old])) == ""


def test_stopped_runs_and_failed_checks_are_warned(rules: dict) -> None:
    """Reasons of stopped runs, checks without a note and a ticket closed with a failed check."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [
        _run(), _run(status="waiting_host"), _run(status="question"), _run(status="blocked", denials=1)]
    record["project"]["closing_checks"].update(
        closed_failed=["TCK-B"], unresolved=[{"id": "1", "ticket": "TCK-B", "old": False},
                                             {"id": "2", "ticket": "TCK-OLD", "old": True}])
    report = render.render(record, _usual(rules), rules)
    assert ("**2 of 4 worker runs stopped early:** 1 had a question, 1 had a refused command" in report)
    assert _line(report, "| Worker runs that ended while").startswith("| Worker runs that ended while a test waited | 1 | 0 | ⚪")
    assert "**2 failed closing checks have no note on what was done**: TCK-B; 1 more are older" in report
    assert "| 🔴 | **1 tickets were closed with a failed last check:** TCK-B |" in report
    assert "Serious problems: none" not in report


def test_a_run_cut_off_at_its_time_limit_is_named_as_such(rules: dict) -> None:
    """Also when a command was refused on the way; it has ended, so it is not "still running"."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [_run(), _run(status="stalled", denials=1)]
    report = render.render(record, _usual(rules), rules)
    assert "**1 of 2 worker runs stopped early:** 1 were cut off at their time limit" in report


def test_a_stopped_run_says_who_was_asked_and_what_became_of_its_ticket(rules: dict) -> None:
    """The planner acts only for a ticket nobody went on with."""
    def stopped(done: bool, taken_up: bool, **more: str) -> dict:
        return {**_run(status="question"), "ticket_done": done, "taken_up": taken_up, **more}

    runs = [stopped(True, True, question_for="b-planner"), stopped(False, True)]
    record = _record()
    here = record["hosts"][HOST]
    here["worker_runs"] = runs
    line = _line(render.render(record, _usual(rules), rules), "| 🟠 | **2 of 2")
    assert "1 had a question for b-planner, 1 had a question. Their tickets since then: 1 finished, 1 in a new run |" in line
    assert line.endswith("| nobody, all went on |")
    here["worker_runs"] = [*runs, stopped(False, False)]
    line = _line(render.render(record, _usual(rules), rules), "| 🟠 | **3 of 3")
    assert "1 still waiting |" in line and line.endswith("| a-planner |")


def test_a_waiting_run_is_no_stopped_run_in_an_old_day_file_too(rules: dict) -> None:
    """Old day files mark it as stopped; the count and the usual leave it out."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [{**_run(status="waiting_host"), "stopped_early": True}, _run()]
    found = numbers.metrics(record, HOST)
    assert (found["stopped_runs"], found["waited_runs"]) == (0, 1)
    assert "stopped early:" not in render.render(record, _usual(rules), rules)


def test_written_text_fills_the_empty_cells_and_titles_are_escaped(rules: dict) -> None:
    """The text is used where nothing is counted; a title cannot break a table or mention anyone."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [_run("TCK-A", ends={"ok": 9})]
    record["project"]["tickets"]["closed"][0]["title"] = "a | b @c <d>\ne"
    text = {"summary": "A calm day. Ten PRs.", "notes": {"merged_prs": "steady"}, "built": {"Agent working": "one report"}}
    report = render.render(record, _usual(rules), rules, text)
    assert "**A calm day.** Ten PRs." in report
    assert _line(report, "| Merged PRs").endswith("| steady |")
    assert _line(report, "| Agent working |") == "| Agent working | 2 | one report |"
    assert "a \\| b @\u200bc &lt;d> e" in report
    assert "missing today" not in report


def test_the_command_refuses_a_day_that_has_not_ended(capsys: pytest.CaptureFixture,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    """Exit code 2, one line, nothing collected."""
    monkeypatch.setattr(numbers, "build_day", lambda *a: pytest.fail("a half day was collected"))
    tomorrow = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    assert daily_agent_report.main(["--day", tomorrow]) == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err == f"refused: {tomorrow} has not ended yet\n"


def test_the_command_prints_the_report(capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch,
                                       rules: dict) -> None:
    """`--print` is the default."""
    record = {**_record(), "usual": _usual(rules)}
    monkeypatch.setattr(numbers, "build_day", lambda *a: record)
    monkeypatch.setattr(numbers.session_state, "state_root", lambda repo: repo)
    monkeypatch.setattr(text_part, "run_claude", lambda *a: _envelope({"summary": "A calm day.", "notes": {},
                                                                       "built": {}}))
    assert daily_agent_report.main(["--day", "2026-03-10"]) == 0
    out = capsys.readouterr().out
    assert out.startswith(HEADINGS[0]) and "**A calm day.**" in out
    monkeypatch.setattr(text_part, "run_claude", lambda *a: pytest.fail("--no-text started a run"))
    assert daily_agent_report.main(["--day", "2026-03-10", "--no-text"]) == 0
    assert "missing today" in capsys.readouterr().out


def _unit(name: str) -> configparser.ConfigParser:
    parsed = configparser.ConfigParser(interpolation=None, strict=True)
    parsed.optionxform = str  # systemd keys are case-sensitive
    parsed.read_string((_REPO_ROOT / "tools" / "sessions" / "systemd" / name).read_text(encoding="utf-8"))
    return parsed


def test_the_timer_templates_post_each_morning_with_caps() -> None:
    """No CPU quota, the caps of the plan, and a command whose script and flag exist."""
    service = _unit("daily-agent-report.service")["Service"]
    assert service["Type"] == "oneshot" and service["WorkingDirectory"] == "@REPO@"
    assert (service["Nice"], service["IOSchedulingClass"], service["CPUWeight"]) == ("19", "idle", "1")
    assert (service["MemoryMax"], service["TimeoutStartSec"]) == ("1G", "20min")
    assert not {"CPUQuota", "CPUQuotaPeriodSec"} & set(service)
    assert service["Environment"] == "PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin"
    assert service["ExecStartPre"].startswith("-/usr/bin/git fetch")
    start = service["ExecStart"].split()
    assert start[0] == "@REPO@/.venv/bin/python"
    assert start[1:] == ["tools/agent-monitoring/daily_agent_report.py", "--post"]
    assert (_REPO_ROOT / start[1]).is_file()
    timer = _unit("daily-agent-report.timer")
    assert timer["Timer"]["OnCalendar"] == "*-*-* 07:00:00" and timer["Timer"]["Persistent"] == "true"
    assert timer["Install"]["WantedBy"] == "timers.target"


# ---- the written text --------------------------------------------------------------------------


def _envelope(answer: object, **over: object) -> str:
    return json.dumps({"is_error": False, "total_cost_usd": 0.01, "structured_output": answer, **over})


ANSWER = {"summary": "A calm day. 10 PRs were merged.", "notes": {"merged_prs": "the usual 10", "unknown": "x"},
          "built": {"Agent working": "one report", "No such": "x"}}


def test_the_text_of_a_good_run_is_used(rules: dict) -> None:
    """One run without tools, in an empty folder, with the prompt on its input; unknown names are dropped."""
    seen: list = []

    def run(args: list[str], stdin: str, cwd: str, timeout: int) -> str:
        seen.append((args, stdin, list(Path(cwd).iterdir()), timeout))
        return _envelope(ANSWER)

    found = text_part.write_text(run, _record(), _usual(rules), rules)
    assert found == {"summary": ANSWER["summary"], "notes": {"merged_prs": "the usual 10"},
                     "built": {"Agent working": "one report"}}
    args, stdin, held, timeout = seen[0]
    assert args[:4] == ["claude", "-p", "--tools", ""] and held == [] and timeout == rules["text"]["timeout_s"]
    for flag in ("--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--json-schema"):
        assert flag in args
    assert args[args.index("--setting-sources") + 1] == ""
    assert args[args.index("--max-budget-usd") + 1] == str(rules["text"]["max_budget_usd"])
    assert "Title of TCK-A" in stdin


def _raises(error: Exception) -> Callable[..., str]:
    def run(*_: object) -> str:
        raise error
    return run


@pytest.mark.parametrize("run", [
    _raises(subprocess.CalledProcessError(1, "claude")),
    _raises(subprocess.TimeoutExpired("claude", 180)),
    lambda *_: "not json",
    lambda *_: _envelope(ANSWER, is_error=True),
    lambda *_: _envelope(ANSWER, total_cost_usd=0.31),
    lambda *_: _envelope({**ANSWER, "summary": "x" * 401}),
    lambda *_: _envelope({**ANSWER, "summary": "See https://example.org"}),
    lambda *_: _envelope({**ANSWER, "notes": {"merged_prs": "thanks @someone"}}),
    lambda *_: _envelope({**ANSWER, "built": {"Agent working": "a <b>"}}),
    lambda *_: _envelope({**ANSWER, "built": {"Agent working": "a | b"}}),
    lambda *_: _envelope({**ANSWER, "summary": "Up by 4711 percent."}),
    lambda *_: _envelope({**ANSWER, "summary": ""}),
], ids=["rc", "timeout", "bad-json", "error", "cost", "long", "link", "mention", "html", "bar", "number", "empty"])
def test_a_bad_run_or_text_gives_no_text(rules: dict, run: Callable[..., str]) -> None:
    """The report is then rendered without the written parts and says so."""
    found = text_part.write_text(run, _record(), _usual(rules), rules)
    assert found is None
    assert "The written text is missing today" in render.render(_record(), _usual(rules), rules, found)


def test_a_too_long_report_loses_what_was_built_first(rules: dict) -> None:
    """The head and the footnote stay."""
    record = _record()
    report = render.render(record, _usual(rules), rules, {"built": {"Agent working": "word " * 200}})
    short = render.fit(report, len(report) - 1)
    assert len(short) < len(report) and "Left out: the report was too long." in short
    assert "word word" not in short and "¹ Estimate from list prices" in short and "### Numbers" in short
    assert render.fit(report, len(report)) == report
    assert len(render.fit(report, 100)) == 100


# ---- posting -----------------------------------------------------------------------------------

TARGET = "example/private"
MARKER_LINE = "<!-- daily-agent-report 2026-03-10 -->"


class _Gh:
    """A made-up GitHub: the visibility, comment pages and what was sent."""

    def __init__(self, visibility: str = "PRIVATE", pages: tuple = ((),)) -> None:
        self.visibility, self.pages, self.sent = visibility, pages, []

    def read(self, args: list[str]) -> str:
        if args[0] == "repo":
            return json.dumps({"visibility": self.visibility})
        page = int(args[1].rsplit("=", 1)[1])
        return json.dumps([{"body": body} for body in self.pages[page - 1]])

    def send(self, args: list[str], stdin: str) -> str:
        self.sent.append((args, json.loads(stdin)["body"]))
        return "{}"


@pytest.fixture(name="post")
def _post(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rules: dict) -> Callable[..., tuple[int, dict]]:
    """Runs `--post` against a made-up GitHub; returns the exit code and `last-run.json`."""
    record = {**_record(), "usual": _usual(rules)}
    monkeypatch.setattr(numbers, "build_day", lambda *a: record)
    monkeypatch.setattr(numbers.session_state, "state_root", lambda repo: tmp_path)
    monkeypatch.setattr(text_part, "run_claude", _raises(OSError("no claude")))

    def run(gh: _Gh, target: dict | None = None) -> tuple[int, dict]:
        folder = tmp_path / numbers.DAY_DIR
        folder.mkdir(exist_ok=True)
        if target is not None:
            (folder / "target.json").write_text(json.dumps(target), encoding="utf-8")
        monkeypatch.setattr(numbers, "run_gh", gh.read)
        monkeypatch.setattr(numbers, "gh_once", gh.send)
        rc = daily_agent_report.main(["--post", "--day", "2026-03-10"])
        return rc, json.loads((folder / "last-run.json").read_text(encoding="utf-8"))

    return run


def test_the_report_is_posted_once_to_the_private_issue(post: Callable) -> None:
    """Also without its text; the comment holds the marker."""
    gh = _Gh()
    rc, last = post(gh, {"repo": TARGET, "issue": 7})
    assert rc == 0 and last["rc"] == 0 and last["error"] is None and last["day"] == "2026-03-10"
    [(args, body)] = gh.sent
    assert args == ["api", f"repos/{TARGET}/issues/7/comments", "--input", "-"]
    assert MARKER_LINE in body and "The written text is missing today" in body


def test_the_report_says_when_the_status_page_could_not_be_written(post: Callable, tmp_path: Path) -> None:
    """One line, and only then."""
    board = tmp_path / "_seat_board"
    board.mkdir()
    (board / "target.json").write_text("{}", encoding="utf-8")
    (board / "failure.json").write_text(json.dumps({"at": "2026-03-10T01:00:00+00:00", "error": "OSError"}),
                                        encoding="utf-8")
    gh = _Gh()
    post(gh, {"repo": TARGET, "issue": 7})
    assert "Status page: the last write failed at 2026-03-10T01:00:00+00:00 (OSError)." in gh.sent[0][1]


@pytest.mark.parametrize("target, visibility", [
    (None, "PRIVATE"),
    ({"repo": TARGET}, "PRIVATE"),
    ({"repo": "--flag", "issue": 1}, "PRIVATE"),
    ({"repo": TARGET, "issue": 1}, "PUBLIC"),
    ({"repo": TARGET, "issue": 1}, "INTERNAL"),
    ({"repo": "RPG-sim-lab/rpg-based-simulation", "issue": 1}, "PRIVATE"),
], ids=["no-file", "no-issue", "bad-name", "public", "internal", "source-repo"])
def test_nothing_is_sent_to_a_target_that_may_not_have_it(post: Callable, target: dict | None,
                                                          visibility: str) -> None:
    """Exit 2 and one line in `last-run.json`."""
    gh = _Gh(visibility)
    rc, last = post(gh, target)
    assert rc == 2 and last["error"].startswith("refused: ") and gh.sent == []


@pytest.mark.parametrize("failing", ["repo", "api"])
def test_nothing_is_sent_when_github_cannot_be_asked(post: Callable, failing: str) -> None:
    """Neither the visibility nor the comments may be guessed."""
    gh = _Gh()
    read = gh.read

    def broken(args: list[str]) -> str:
        if args[0] == failing:
            raise OSError("no network")
        return read(args)

    gh.read = broken
    rc, _ = post(gh, {"repo": TARGET, "issue": 1})
    assert rc == 2 and gh.sent == []


def test_a_day_already_posted_is_not_posted_again(post: Callable) -> None:
    """The marker is found on the second page too; only the exact line counts."""
    other = ("about <!-- daily-agent-report 2026-03-10 --> in a sentence",) + ("x",) * 99
    gh = _Gh(pages=(other, (f"## Title\r\n{MARKER_LINE}\r\n",)))
    rc, _ = post(gh, {"repo": TARGET, "issue": 1})
    assert rc == 0 and gh.sent == []
    gh = _Gh(pages=(other, ()))
    assert post(gh)[0] == 0 and len(gh.sent) == 1


def test_a_failed_post_is_noted_and_not_repeated(post: Callable) -> None:
    """Exit 1; the reason carries no message text."""
    gh = _Gh()
    calls: list = []

    def send(*args: object) -> str:
        calls.append(args)
        raise OSError("SECRET")

    gh.send = send
    rc, last = post(gh, {"repo": TARGET, "issue": 1})
    assert rc == 1 and last["error"] == "failed (OSError)" and len(calls) == 1
