"""The rendered daily agent report (TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING).

Every day file here is made up; no transcript, repository or GitHub call is used.
"""
from __future__ import annotations

import copy
import datetime as dt
import sys
from pathlib import Path
from typing import Callable

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_REPO_ROOT / "tools" / "agent-monitoring"))

import daily_agent_report  # noqa: E402
import daily_report_numbers as numbers  # noqa: E402
import daily_report_render as render  # noqa: E402

HOST = "u24desktop"
HEADINGS = ["## Agent work, 10 March 2026", "### Errors and warnings", "### How tickets moved", "### Numbers",
            "### Extra: what the agents built"]


@pytest.fixture(name="rules")
def _rules() -> dict:
    loaded = numbers.load_rules()
    loaded["hosts"] = [HOST]
    return loaded


def _run(ticket: str = "TCK-A", status: str = "ok", *, denials: int = 0, ticket_runs: int = 1) -> dict:
    return {"ticket": ticket, "status": status, "phase": "build", "seat": "a-implementer-slot", "planner": "a-planner",
            "cost_usd": 1.0, "denials": denials, "stopped_early": status != "ok", "ticket_runs": ticket_runs}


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
        return _warned(rules, lambda here, _: here.update(worker_runs=[_run("TCK-C", ticket_runs=n)]))

    def stuck(days: int) -> str:
        return _warned(rules, lambda _, project: project["tickets"].update(in_progress=[_ticket("T", days=days)]))

    def free(gb: float) -> str:
        return _warned(rules, lambda here, _: here.update(disk=[{"path": "/", "free_gb": gb, "used_share": 0.97}]))

    assert compacted(limits["compactions_per_seat_day"]) == ""
    assert "a-planner filled its memory 9 times" in compacted(limits["compactions_per_seat_day"] + 1)
    assert runs(limits["worker_runs_per_ticket"]) == ""
    assert 'needed 6 worker runs** ("Title of TCK-C")' in runs(limits["worker_runs_per_ticket"] + 1)
    assert stuck(limits["stale_in_progress_days"] - 1) == ""
    assert "for 10 days or more**, the oldest since 2026-02-01" in stuck(limits["stale_in_progress_days"])
    assert free(limits["disk_free_gb"]) == ""
    assert "The system disk is 97% full**, 4.9 GB free" in free(limits["disk_free_gb"] - 0.1)


def test_stopped_runs_and_failed_checks_are_warned(rules: dict) -> None:
    """Reasons of stopped runs, checks without a note and a ticket closed with a failed check."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [
        _run(), _run(status="waiting_host"), _run(status="question"), _run(status="blocked", denials=1)]
    record["project"]["closing_checks"].update(
        closed_failed=["TCK-B"], unresolved=[{"id": "1", "ticket": "TCK-B", "old": False},
                                             {"id": "2", "ticket": "TCK-OLD", "old": True}])
    report = render.render(record, _usual(rules), rules)
    assert ("**3 of 4 worker runs stopped early:** 1 waited for a test, 1 had a question, 1 had a refused command"
            in report)
    assert "**2 failed closing checks have no note on what was done**: TCK-B; 1 more are older" in report
    assert "| 🔴 | **1 tickets were closed with a failed last check:** TCK-B |" in report
    assert "Serious problems: none" not in report


def test_written_text_fills_the_empty_cells_and_titles_are_escaped(rules: dict) -> None:
    """The text is used where nothing is counted; a title cannot break a table or mention anyone."""
    record = _record()
    record["hosts"][HOST]["worker_runs"] = [_run("TCK-A", ticket_runs=9)]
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
    assert daily_agent_report.main(["--day", "2026-03-10"]) == 0
    assert capsys.readouterr().out.startswith(HEADINGS[0])
