"""TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED: which lines count, the results per world, the carry over and the report that never fails."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.test_architecture import daily_report_pick as picker
from tools.test_architecture import nightly_batch_runs as runs
from tools.test_architecture import nightly_batch_watch as watch

ROOT = Path(__file__).resolve().parents[3]
LITERALS = {"ATE", "LEAK", "RARE", "death"}


def _cell(world="w", events=None, rows=None, seed=42):
    return {"world": world, "seed": seed, "events": events or {}, "rows": rows or {}}


def _unread(world="w", seed=43):
    return {"world": world, "seed": seed, "error": "no document"}


def _line(bracket="", text="bodies eat. Wrong if: a body eats nothing"):
    return f"{text} {bracket}".strip()


def test_only_plain_lines_count():
    body = """- Watch: one. Wrong if: x
2. Watch: two. Wrong if: y
<!-- Watch: hinted. Wrong if: z -->
<!--
Watch: hinted again. Wrong if: z
-->
```
Watch: fenced. Wrong if: z
```
~~~text
Watch: fenced too. Wrong if: z
~~~
We Watch: not at the start
Watch: three. Wrong if: w [count=ATE]
```
Watch: after an open fence
"""
    assert watch.watch_lines(body) == ["one. Wrong if: x", "two. Wrong if: y", "three. Wrong if: w [count=ATE]"]


@pytest.mark.parametrize("text, count, wrong", [
    (_line(), None, None), (_line("[count=ATE]"), "ATE", None), (_line("[wrong=LEAK]"), None, "LEAK"),
    (_line("[count=record:death; wrong=LEAK]."), "record:death", "LEAK"), (_line("see [note]"), None, None),
])
def test_a_line_is_read(text, count, wrong):
    assert watch.parse(text) == watch.Watch(count, wrong)


@pytest.mark.parametrize("text", [
    "bodies eat", _line("[count=]"), _line("[count=ATE; count=ATE]"), _line("[count=ATE; other=1]"), _line("[count=two words]"),
    _line("[count=ATE"), _line("count=ATE"), _line("[;] wrong=LEAK"),
])
def test_a_malformed_line_is_named_as_malformed(text):
    assert watch.parse(text).malformed


@pytest.mark.parametrize("bracket, events, result, settled", [
    ("[count=ATE; wrong=LEAK]", {"ATE": 2, "LEAK": 3}, "seen and wrong (`LEAK` x3)", True),
    ("[wrong=LEAK]", {"LEAK": 1}, "seen and wrong (`LEAK` x1)", True),
    ("[count=ATE; wrong=LEAK]", {"ATE": 2}, "seen and fine", True),
    ("[count=ATE]", {"ATE": 2}, "seen, read by hand", True),
    ("[count=ATE; wrong=LEAK]", {}, "never happened (`ATE`)", False),
    ("[wrong=LEAK]", {}, "wrong not seen (`LEAK`)", True),
])
def test_each_result(bracket, events, result, settled):
    assert watch.judge(watch.parse(_line(bracket)), [_cell(events=events)]) == ({result: ["w"]}, settled)


def test_a_row_kind_and_an_event_type_of_one_name_are_told_apart():
    cells = [_cell(events={"death": 5}, rows={"death": 1})]
    assert watch.judge(watch.parse(_line("[wrong=record:death]")), cells)[0] == {"seen and wrong (`record:death` x1)": ["w"]}
    assert watch.judge(watch.parse(_line("[wrong=death]")), cells)[0] == {"seen and wrong (`death` x5)": ["w"]}


@pytest.mark.parametrize("bracket, events, result, settled", [
    ("[count=ATE]", {}, "not read", False), ("[count=ATE]", {"ATE": 1}, "seen, read by hand", True),
    ("[count=ATE; wrong=LEAK]", {"ATE": 1}, "not read", False), ("[wrong=LEAK]", {}, "not read", False),
    ("[wrong=LEAK]", {"LEAK": 1}, "seen and wrong (`LEAK` x1)", True),
])
def test_a_cell_with_no_data_is_never_a_never_happened(bracket, events, result, settled):
    cells = [_cell(events=events), _unread()]
    assert watch.judge(watch.parse(_line(bracket)), cells) == ({result: ["w"]}, settled)


def test_fine_in_one_world_waits_for_the_cells_of_the_others():
    cells = [_cell("a", events={"ATE": 1}), _unread("b")]
    results, settled = watch.judge(watch.parse(_line("[count=ATE; wrong=LEAK]")), cells)
    assert results == {"seen and fine": ["a"], "not read": ["b"]} and not settled


def _evaluate(bodies, previous=None, cells=None, merges=None, last_good=None):
    def read(pr):
        if isinstance(bodies[pr], Exception):
            raise bodies[pr]
        return bodies[pr]

    merges = [{"sha": f"{pr:040d}", "subject": f"title of {pr} (#{pr})"} for pr in bodies] if merges is None else merges
    section, state = watch.evaluate(merges, read, previous or {}, [_cell()] if cells is None else cells,
                                    watch.Basis(LITERALS, [_cell()] if last_good is None else last_good))
    return "\n".join(section), state


def test_the_list_names_every_merge_and_what_its_body_holds():
    text, state = _evaluate({1: "Watch: a. Wrong if: b [count=ATE]", 2: "nothing", 3: runs.LookupFailed("boom")})
    assert "#1 `title of 1`: 1 watch line(s)" in text and "#2 `title of 2`: no watch line" in text
    assert "#3 `title of 3`: PR body not read (`boom`)" in text and state["unread"] == [{"pr": 3, "age": 0}]
    assert state["open"] == [{"pr": 1, "text": "a. Wrong if: b [count=ATE]", "age": 0}]


def test_an_unread_body_is_tried_again_after_its_merge_left_the_range():
    text, state = _evaluate({3: "Watch: a. Wrong if: b [count=ATE]"}, previous={"unread": [{"pr": 3, "age": 0}]}, merges=[])
    assert "#3 `a. Wrong if: b [count=ATE]`" in text and state["unread"] == [] and state["open"]


def test_a_body_that_is_never_read_is_dropped_after_seven_batches():
    failing = {3: runs.LookupFailed("boom")}
    _, state = _evaluate(failing)
    for age in range(1, watch.MAX_AGE):
        _, state = _evaluate(failing, previous=state, merges=[])
        assert state["unread"] == [{"pr": 3, "age": age}]
    text, state = _evaluate(failing, previous=state, merges=[])
    assert "dropped after 7 batches" in text and state["unread"] == []


@pytest.mark.parametrize("line, said", [
    ("Watch: a", "malformed: no 'Wrong if:'"), ("Watch: a. Wrong if: b", "read by hand"),
    ("Watch: a. Wrong if: b [count=NOWHERE]", "unknown event: `NOWHERE`"),
])
def test_a_line_no_run_can_settle_is_listed_once(line, said):
    text, state = _evaluate({1: line})
    assert said in text and state["open"] == [] and len(state["done"]) == 1
    again, _ = _evaluate({1: line}, previous=state)
    assert said not in again


@pytest.mark.parametrize("last_good, said", [
    ([_cell()], "seen and wrong (`LEAK` x2): w"),  # new with this change: red
    ([_cell(events={"LEAK": 1})], "cannot be judged by this event (`LEAK` was in the last good batch too), read by hand: w"),
    ([_unread()], "cannot be judged by this event (the last good batch's counts cannot be read), read by hand: w"),
    ([], "cannot be judged by this event (the last good batch's counts cannot be read), read by hand: w"),
    (None, "cannot be judged by this event (there is no last good batch), read by hand: w"),
])
def test_the_wrong_event_is_wrong_only_when_the_last_good_batch_did_not_have_it(last_good, said):
    section, state = watch.evaluate([{"sha": "0" * 40, "subject": "t (#1)"}], lambda _pr: "Watch: a. Wrong if: b [wrong=LEAK]", {},
                                    [_cell(events={"LEAK": 2})], watch.Basis(LITERALS, last_good))
    assert f"  - {said}" in section and state["open"] == [] and len(state["done"]) == 1
    seen = picker.watch_results("\n".join(section))
    assert [row["wrong"] for row in seen] == ([True] if said.startswith("seen and wrong") else [])  # no item and no answer asked otherwise


def test_an_event_that_should_never_happen_still_turns_a_line_red():
    section, _ = _evaluate({1: "Watch: a. Wrong if: b [wrong=InvariantViolation]"}, cells=[_cell(events={"InvariantViolation": 1})])
    assert "seen and wrong (`InvariantViolation` x1): w" in section


def test_the_saved_batches_of_12_25_do_not_make_1345_red_and_leave_the_others_as_they_read():
    saved = json.loads((ROOT / "tests/fixtures/watch_lines/batches_51674504298_51853933233.json").read_text(encoding="utf-8"))
    literals = {"combat_initiated", "combat_damage", "InvariantViolation", "death", "loot", "meal"}
    merges = [{"sha": f"{int(pr):040d}", "subject": f"title (#{pr})"} for pr in saved["lines"]]
    section, _ = watch.evaluate(merges, lambda pr: f"Watch: {saved['lines'][str(pr)]}", {}, saved["now"], watch.Basis(literals, saved["last_good"]))
    worlds = sorted({c["world"] for c in saved["now"]})
    seen = {row["pr"]: row for row in picker.watch_results("\n".join(section))}
    assert any("cannot be judged by this event (`combat_damage` was in the last good batch too)" in line for line in section)
    assert set(seen) == {1357, 1370, 1378} and not any(row["wrong"] for row in seen.values())
    assert seen[1357]["worlds"] == worlds == seen[1378]["worlds"]
    assert seen[1370]["worlds"] == [w for w in worlds if w not in ("resource_dense_basin", "urban_political")]


def test_an_unseen_line_is_carried_for_seven_batches_then_dropped():
    line = {1: "Watch: a. Wrong if: b [count=RARE]"}
    _, state = _evaluate(line)
    for age in range(1, watch.MAX_AGE):
        text, state = _evaluate({}, previous=state)
        assert f"carried (age {age})" in text and state["open"][0]["age"] == age
    text, state = _evaluate({}, previous=state)
    assert "never seen in 7 batches: dropped" in text and state["open"] == []


def test_a_carried_line_that_is_seen_is_settled_and_stays_settled():
    bodies = {1: "Watch: a. Wrong if: b [count=RARE]"}
    _, state = _evaluate(bodies)
    text, state = _evaluate(bodies, previous=state, cells=[_cell(events={"RARE": 1})])
    assert "seen, read by hand: w" in text and state["open"] == [] and state["done"]
    text, _ = _evaluate(bodies, previous=state)
    assert "Watch lines" not in text


def test_untrusted_text_is_shown_inside_one_short_code_span():
    shown = watch.safe("`@someone` <b>[x](y)\n" + "z" * 500)
    assert shown.startswith("`@someone <b>[x](y) z") and shown.endswith("...`") and shown.count("`") == 2 and len(shown) <= watch.MAX_SHOWN + 5


class _Github:
    def __init__(self, summaries=(), body="Watch: a. Wrong if: b [count=RARE]"):
        self.stored = {s["run_id"]: s for s in summaries}
        self.body = body

    def batch_run_ids(self):
        return sorted(self.stored, reverse=True)

    def summary(self, run_id):
        if self.stored[run_id].get("gone"):
            raise runs.LookupFailed(f"run {run_id}: expired")
        return self.stored[run_id]

    def pull_body(self, number):
        return self.body


def _summary(run_id, **over):
    return {"run_id": run_id, "sha": "HEAD", "cells": [_cell()]} | over


def test_the_carried_lines_come_from_the_newest_earlier_batch_and_an_old_summary_has_none():
    open_line = {"open": [{"pr": 1, "text": "a. Wrong if: b [count=RARE]", "age": 2}]}
    github = _Github([_summary(1), _summary(2, watch=open_line, alarm=True), _summary(3)])
    assert runs.previous_watch(github, 3) == (open_line, [])
    assert runs.previous_watch(_Github([_summary(1)]), 9) == ({}, []) and runs.previous_watch(_Github(), 9) == ({}, [])


def test_an_unreadable_batch_does_not_lose_the_carried_lines():
    open_line = {"open": [{"pr": 1, "text": "a. Wrong if: b [count=RARE]", "age": 2}]}
    github = _Github([_summary(1, watch=open_line), _summary(2, gone=True), _summary(3)])
    section, state = runs.watch_section(github, _summary(3), {}, ROOT)
    assert state["open"][0]["age"] == 3 and any("run 2: expired" in line for line in section)


def test_when_no_earlier_state_can_be_read_none_is_written():
    class _NoListing(_Github):
        def batch_run_ids(self):
            raise runs.LookupFailed("listing failed")

    for github in (_NoListing(), _Github([_summary(1, gone=True)])):
        section, state = runs.watch_section(github, _summary(2), {}, ROOT)
        assert state is None and any("watch lines not read" in line for line in section)


def test_every_name_in_the_runbook_examples_exists():
    text = (ROOT / "docs/testing/nightly_batch_runbook.md").read_text(encoding="utf-8")
    example = text.split("## Merged changes and watch lines")[1].split("```")[1]
    lines = [watch.parse(found) for found in watch.watch_lines(example)]
    names = [name for line in lines for name in (line.count, line.wrong) if name]
    literals = watch.string_literals(ROOT)
    assert len(lines) == 2 and names and all(name.removeprefix(watch.ROW_PREFIX) in literals for name in names)


def test_the_section_never_fails_the_report(monkeypatch):
    def broken(*_args):
        raise OSError("no history")

    monkeypatch.setattr(runs, "merge_range", broken)
    carried = {"open": [{"pr": 1, "text": "x", "age": 2}]}
    section, state = runs.watch_section(_Github([_summary(1, watch=carried)]), _summary(2), {"last good batch": [_summary(1)]})
    assert any("not read" in line and "no history" in line for line in section) and state == carried


def test_without_a_reference_the_merges_are_not_listed_but_carried_lines_are():
    carried = {"open": [{"pr": 1, "text": "a. Wrong if: b [count=RARE]", "age": 2}]}
    section, state = runs.watch_section(_Github([_summary(1, watch=carried)]), _summary(2), {}, ROOT)
    assert "- no reference batch: merges not listed" in section and state["open"][0]["age"] == 3


def test_only_the_report_job_may_read_pull_requests_and_it_has_the_history():
    text = (ROOT / ".github/workflows/nightly-batch.yml").read_text(encoding="utf-8")
    before, report = text.split("\n  report:\n")
    assert "pull-requests" not in before and "pull-requests: read" in report and "fetch-depth: 0" in report
