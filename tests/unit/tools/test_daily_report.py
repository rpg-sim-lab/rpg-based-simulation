"""The plain daily report (TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from tools.test_architecture import daily_report_gather as gather
from tools.test_architecture import daily_report_growth as growth_report
from tools.test_architecture import daily_report_pick as pick
from tools.test_architecture import daily_report_post as post
from tools.test_architecture import daily_report_text as text


def cell(world="w", seed=42, deaths=None, end=10, **extra):
    rows = [[cause, "human/town_council", "wolf/wild_beast_pack", n] for cause, n in (deaths or {}).items()]
    return {"world": world, "seed": seed, "deaths": rows, "townspeople": {"start": 20, "end": end}, "final_hash": "h", "hard_law": [], "hard_rules": {},
            "person_ate_person": 0, **extra}


def batch(*cells, run=1, sha="a" * 40):
    return {"run_id": run, "sha": sha, "cells": list(cells)}


def written(now, ref, records=None, merges=(), changes=()):
    items, more, notes = pick.pick(now, ref, (), records, [m["sha"] for m in merges], changes)
    return text.render(now, ref, items, more, list(merges), "2026-12-25", "o/r", notes)


def test_two_equal_batches_give_nothing():
    now = batch(cell(deaths={"COMBAT": 40}))
    assert "**Nothing needs you today.**" in written(now, batch(cell(deaths={"COMBAT": 40}), run=0))


@pytest.mark.parametrize("last, value, picked", [(40, 49, False), (40, 50, True), (4, 11, False), (4, 12, True), (40, 30, True), (40, 31, False)])
def test_a_count_stands_out_only_past_both_numbers(last, value, picked):
    items, _, _ = pick.pick(batch(cell(deaths={"COMBAT": value})), batch(cell(deaths={"COMBAT": last})))
    assert bool(items) == picked


def test_with_five_earlier_batches_the_range_decides():
    history = [batch(cell(deaths={"COMBAT": n})) for n in (20, 30, 40, 50, 60)]
    inside = pick.pick(batch(cell(deaths={"COMBAT": 60})), batch(cell(deaths={"COMBAT": 30})), history)[0]
    outside = pick.pick(batch(cell(deaths={"COMBAT": 61})), batch(cell(deaths={"COMBAT": 30})), history)[0]
    assert not inside and [i["earlier"] for i in outside] == [5]


def test_only_the_runs_both_batches_have_are_counted_and_the_text_says_how_many():
    now = batch(cell(deaths={"COMBAT": 30}), cell("x", deaths={"COMBAT": 99}))
    page = written(now, batch(cell(deaths={"COMBAT": 10}), run=0))
    assert "30 now, 10 last time, over the 1 runs both batches have" in page and "1 of 2 runs exist in both" in page


def test_six_things_give_five_items_and_a_line_for_the_rest():
    causes = ("COMBAT", "DEFEAT", "HAZARD", "STARVATION", "DISEASE", "AGE")
    page = written(batch(cell(deaths={c: 30 for c in causes})), batch(cell(deaths={c: 10 for c in causes}), run=0))
    assert page.count("`5 fine`") == 1 and "`6 fine`" not in page and "1 more in the technical report." in page


def test_a_new_world_with_an_empty_town_is_named_without_a_comparison_and_later_only_as_still_so():
    now = batch(cell(), cell("new_world", end=0))
    assert "`new_world` ends with no town left in every run (first time in the batch, no comparison)" in written(now, batch(cell(), run=0))
    later = written(now, batch(cell(), cell("new_world", end=0), run=0))
    assert "Still so: no town left in `new_world`." in later and "Nothing needs you today" in later


def test_the_killer_is_the_third_field_of_a_death_row():
    page = written(batch(cell(), cell("x", end=0, deaths={"COMBAT": 7})), batch(cell(), run=0))
    assert "most by wolf (7 of 7)" in page


def _records(places):
    food = [{"type": "food_known", "tick": 500, "eid": 7, "ways": []},
            {"type": "food_true", "tick": 500, "eid": 7, "ways": ["FORAGE"], "places": [{"kind": "inn"}] if places else []}]
    death = {"type": "death", "cause": "STARVATION", "eid": 7, "tick": 900, "species": "goblin"}
    return {("w", 42): [{"type": "header", "settings": {"food_reach_tiles": 20}}, *food, death]}


@pytest.mark.parametrize("places, said", [(True, "there was food within 20 tiles (inn)"),
                                          (False, "there was no food within 20 tiles; possible in principle: foraging")])
def test_the_starvation_text_says_what_the_record_holds_and_never_available(places, said):
    page = written(batch(cell(deaths={"STARVATION": 12})), batch(cell(deaths={"STARVATION": 1}), run=0), _records(places))
    assert f"when it began to starve at tick 500 it knew no way to eat and {said}; it died at tick 900" in page
    assert "available" not in page.lower()


def test_a_merge_title_is_made_harmless_cut_at_a_word_and_matched_by_whole_words():
    title = "@everyone <b>hazard</b> ```rm -rf $(x)``` https://evil.example WWW.evil.example " + "word " * 60
    merges = [{"sha": "b" * 40, "pr": 5, "title": title}, {"sha": "c" * 40, "pr": 6, "title": "terrain is not food for threats"}]
    page = written(batch(cell(deaths={"STARVATION": 30})), batch(cell(deaths={"STARVATION": 1}), run=0), {}, merges)
    assert "#6 terrain is not food" in page and "#5" not in page  # "threats" is not "eat"
    safe = text.harmless(title)
    assert not any(c in safe for c in "@<>`") and "://" not in safe and "www." not in safe.lower() and len(safe) <= text.TITLE_LIMIT and safe.endswith("word…")


def test_a_total_that_a_merge_counts_in_another_way_is_not_an_item():
    merges = [{"sha": "d" * 40, "pr": 9, "title": "count"}]
    page = written(batch(cell(deaths={"COMBAT": 60})), batch(cell(deaths={"COMBAT": 10}), run=0), merges=merges,
                   changes=[{"sha": "ddddddddd", "counts": ["deaths:COMBAT"], "note": "#9 counts fights another way"}])
    assert "Nothing needs you today" in page and "Counted differently, not an item: `deaths:COMBAT` went from 10 to 60; #9 counts fights another way" in page


def test_a_hard_check_is_an_item_even_without_an_earlier_batch():
    page = written(batch(cell(person_ate_person=1)), None)
    assert "a person ate from a person's body" in page and "no earlier batch" in page


def test_the_saved_batches_give_the_three_items_and_the_record_counts():
    """AC1, on the parts of runs 51674504298 and 51546643261 the report reads."""
    saved = json.loads((Path(__file__).parent / "fixtures" / "daily_report_saved_batches.json").read_text(encoding="utf-8"))
    records = {(key.split(":")[0], int(key.split(":")[1])): rows for key, rows in saved["starved"].items()}
    now, ref = saved["now"], saved["ref"]
    items, more, _ = pick.pick(now, ref, (), records)
    assert [i["id"] for i in items] == ["deaths:STARVATION:up", "town-lost:hero_guild_routing", "deaths:HAZARD:down"] and not more
    page = written(now, ref, records)
    for said in ("13 now, 4 last time, over the 22 runs", "rose in 7 of 22 runs", "121 now, 172 last time", "fell in 12 of 22 runs",
                 "22 of 24 runs exist in both", "4 knew a way to eat and 9 knew none. Of those 9: 0 had food within 20 tiles, 6 had none that near but a way "
                 "possible in principle, 3 had neither", "10 of 13 starved bodies never ate a meal", "seed 42: most by undead (15 of 16)",
                 "| ⚪ | More townspeople left; single runs swing a lot, so this may be chance | 190 → 230 of 396 | |", "none can be named, there is no earlier run",
                 "| 🔴 **1** |", "| 🟠 **2** |", "| 🟢 |", "**In short:** nothing broke."):
        assert said in page
    assert "available" not in page.lower() and "`3 fine`" not in page  # a gain asks for nothing


def test_a_record_only_merge_is_never_named_as_related():
    merges = [{"sha": "e" * 40, "pr": 7, "title": "observability: A meal is recorded with no source"}]
    page = written(batch(cell(deaths={"STARVATION": 30})), batch(cell(deaths={"STARVATION": 1}), run=0), {}, merges)
    assert "#7" not in page and "none found by title among 1" in page


def test_a_watch_line_that_was_seen_is_an_item():
    report = ("### Watch lines (listed; they never change the verdict)\n- #11 `count flees` ping @x\n  - seen and wrong (`boom` x2): w, x\n"
              "- #12 `towns hold`\n  - seen and fine: w\n- #13 `never`\n  - never happened (`q`): w\n")
    items, _, _ = pick.pick(batch(cell()), batch(cell(), run=0), watch=pick.watch_results(report))
    assert [(i["id"], i["severity"]) for i in items] == [("watch:11", pick.LOOK), ("watch:12", pick.GOOD)]


def test_the_folded_numbers_hold_every_run_and_fit_one_comment():
    worlds = [cell(f"a_rather_long_world_name_{n:03d}", seed, {"COMBAT": 999}) for n in range(100) for seed in (42, 43)]
    page = written(batch(*worlds), batch(*worlds, run=0))
    numbers = json.loads(page.split("```json\n")[1].split("\n```")[0])
    assert len(numbers["cells"]) == 200 and numbers["cells"]["a_rather_long_world_name_000:42"] == [999, 0, 0, 0, 10, 20]
    assert len(page) < text.COMMENT_LIMIT


def _comment(number, login, body):
    return {"id": number, "login": login, "body": body, "url": f"u{number}"}


def _report(number, day="2026-12-25", run=5, value=40):
    now = batch(cell(deaths={"COMBAT": value}), run=run)
    page = written(now, batch(cell(deaths={"COMBAT": 10}), run=0)).replace("2026-12-25", day)
    return _comment(number, post.BOT, post.with_run_mark(page, run))


def test_a_second_attempt_of_a_run_changes_its_comment():
    made, changed = [], []
    body = _report(1)["body"]
    assert post.post([], 5, body, made.append, None) == "created"
    assert post.post([_comment(9, post.BOT, made[0])], 5, body, made.append, lambda i, b: changed.append(i)) == "updated" and changed == [9] and len(made) == 1
    assert post.post([_comment(9, "someone", made[0])], 5, body, made.append, None) == "created"  # another login's comment is never ours


@pytest.mark.parametrize("login, said, counts", [(post.OWNER, "1 fine", True), ("someone", "1 fine", False), (post.OWNER, "1 fine please", False),
                                                 (post.OWNER, "<!-- seat -->\n1 fine", False), (post.OWNER, "2 fine", False)])
def test_only_the_owners_exact_reply_counts(login, said, counts):
    state = post.answers([_report(1), _comment(2, login, said)])
    assert state == ({"deaths:COMBAT:up": {"word": "fine", "value": 40, "url": "u2"}} if counts else {})


@pytest.mark.parametrize("value, shown", [(41, False), (49, False), (50, True)])
def test_fine_hides_an_item_until_it_is_clearly_worse(value, shown):
    comments = [_report(1), _comment(2, post.OWNER, "1 fine")]
    page = gather.build(batch(cell(deaths={"COMBAT": value})), batch(cell(deaths={"COMBAT": 10}), run=0), [], [], comments, {}, "", "2026-12-26", "o/r")
    assert ("| 🔴 **1** |" in page) == shown and ("Hidden until clearly worse" in page) == (not shown)


@pytest.mark.parametrize("name, value, hidden", [("town:left", 29, False), ("town:left", 31, True), ("town:left", 60, True), ("deaths:COMBAT", 10, True),
                                                 ("deaths:COMBAT", 50, False)])
def test_worse_means_more_deaths_or_fewer_townspeople(name, value, hidden):
    assert post.hidden({"id": "x", "kind": "count", "name": name, "now": value}, {"x": {"word": "fine", "value": 40}}) is hidden


def test_an_item_to_investigate_waits_for_its_ticket():
    comments = [_report(1), _comment(2, post.OWNER, "1 investigate")]
    assert "no ticket yet" in post.answer_lines(post.answers(comments), [], comments)[0]
    comments.append(_comment(3, post.OWNER, "<!-- seat --> ticket deaths:COMBAT:up TCK-20261226-LOOK"))
    assert "ticket TCK-20261226-LOOK." in post.answer_lines(post.answers(comments), [], comments)[0]


def test_a_day_without_a_report_is_named_and_earlier_numbers_come_from_the_comments():
    comments = [_report(1, "2026-12-22", run=1, value=20)]
    page = gather.build(batch(cell()), batch(cell(), run=0), [], [], comments, {}, "", "2026-12-25", "o/r")
    assert "No report on: 2026-12-23, 2026-12-24." in page
    assert [pick.totals(pick.cells(s), [("w", 42)])["deaths:COMBAT"] for s in gather.history_of(comments, 99)] == [20]


@pytest.mark.parametrize("kind, said", [("failed", "The run failed"), ("skipped", "No run today"), ("unwritten", "could not be written")])
def test_a_failed_or_skipped_run_gets_a_comment_that_says_so(kind, said):
    page = post.outage_text(kind, 7, "2026-12-25", "o/r")
    assert page.startswith(text.MARKER) and said in page and "actions/runs/7" in page


def test_a_missing_world_is_a_hard_item():
    gone = {"world": "w2", "seed": 42, "error": "no document"}
    assert "did not run or crashed" in written(batch(cell(), gone), batch(cell(), run=0))


def test_a_seat_explanation_refuses_an_invented_number_and_accepts_a_right_one():
    body = _report(1)["body"]
    with pytest.raises(ValueError, match="977"):
        post.explain(body, 1, "Fighting went up to 977.")
    said = post.explain(body, 1, "Fighting went from 10 to 40 (TCK-20261226-LOOK) in generated_frontier_3_42 @all")
    assert "**Explanation (by a seat):** Fighting went from 10 to 40" in said and "@" not in said.split("by a seat):**")[1].splitlines()[0]
    assert post.answers([_comment(1, post.BOT, said), _comment(2, post.OWNER, "1 watch")])["deaths:COMBAT:up"]["word"] == "watch"
    changed = []
    post.post([_comment(9, post.BOT, said)], 5, body, None, lambda i, b: changed.append(b))
    assert "Explanation (by a seat)" in changed[0] and "not explained yet" not in changed[0]
    with pytest.raises(ValueError, match="takes no explanation"):
        post.explain(body, 2, "no such item")


def test_a_strangers_line_separator_or_an_unreadable_row_does_not_stop_the_report():
    rows = [json.dumps({"id": 1, "login": "x", "body": "a\u2028b\u2029c\u0085d", "url": "u"}, ensure_ascii=False), "not json",
            json.dumps({"id": 2, "login": None, "body": None, "url": "u"}), "[3]", json.dumps({"id": 3, "login": "y", "body": "e", "url": "u"})]
    read = post.comment_rows("\n".join(rows) + "\n")
    assert [r["id"] for r in read] == [1, 2, 3] and read[0]["body"] == "a\u2028b\u2029c\u0085d" and read[1]["body"] == ""


@pytest.mark.parametrize("created, event, day", [("2026-12-25T23:50:00Z", "schedule", "2026-12-25"), ("2026-12-26T00:40:00Z", "schedule", "2026-12-25"),
                                                 ("2026-12-25T22:00:00Z", "schedule", "2026-12-25"), ("2026-12-26T00:40:00Z", "workflow_dispatch", "2026-12-26")])
def test_a_run_belongs_to_the_day_it_was_due(created, event, day):
    assert post.report_day(created, event) == day


def test_without_a_merge_list_the_report_says_so():
    page = gather.build(batch(cell(deaths={"STARVATION": 30})), batch(cell(), run=0), [], None, [], {}, "", "2026-12-25", "o/r")
    assert "exist in both. No merge list." in page and "**Related merges:** no merge list" in page


def test_an_item_that_stood_out_is_never_called_not_enough():
    now, ref = batch(cell(deaths={"COMBAT": 40})), batch(cell(deaths={"COMBAT": 10}), run=0)
    comments = [_report(1), _comment(2, post.OWNER, "1 fine")]
    page = gather.build(now, ref, [], [], comments, {}, "", "2026-12-26", "o/r")
    assert "so this may be chance" not in page and "Hidden until clearly worse" in page


def test_starvation_facts_come_from_the_runs_both_batches_have():
    records = {("new", 42): [{"type": "header", "settings": {"food_reach_tiles": 20}}, {"type": "death", "cause": "STARVATION", "eid": 1, "tick": 9, "species": "wolf"}]}
    now = batch(cell(deaths={"STARVATION": 30}), cell("new", deaths={"STARVATION": 1}))
    items, _, _ = pick.pick(now, batch(cell(), run=0), records=records)
    assert [i["starved"] for i in items if i["id"] == "deaths:STARVATION:up"] == [[]]


def test_replies_of_any_case_and_of_several_lines_count_and_survive_a_day_without_a_report():
    outage = _comment(2, post.BOT, post.with_run_mark(post.outage_text("skipped", 6, "2026-12-26", "o/r"), 6))
    comments = [_report(1), outage, _comment(3, post.OWNER, "1 Fine\r\n\r\n1 WATCH\r\n")]
    assert post.answers(comments)["deaths:COMBAT:up"]["word"] == "watch"
    assert post.answers([_report(1), _comment(2, post.OWNER, "1 fine\nthanks")]) == {}


def test_a_ticket_is_named_in_one_report():
    comments = [_report(1), _comment(2, post.OWNER, "1 investigate"), _comment(3, post.OWNER, "<!-- seat --> ticket deaths:COMBAT:up TCK-20261226-LOOK")]
    said = post.answer_lines(post.answers(comments), [], comments, 7)
    comments.append(_comment(4, post.BOT, post.with_run_mark(f"{text.MARKER}\n{said[0]}", 6)))
    assert "TCK-20261226-LOOK" in said[0] and post.answer_lines(post.answers(comments), [], comments, 7) == []
    assert post.answer_lines(post.answers(comments), [], comments, 6) == said  # a second attempt of that run names it again


def test_only_the_newest_batches_make_the_history():
    comments = [_report(n, run=n) for n in range(1, 14)]
    assert [s["run_id"] for s in gather.history_of(comments, 99)] == list(range(4, 14))


class _Batches:
    def __init__(self, *summaries):
        self.summaries = {s["run_id"]: s for s in summaries}

    def batch_run_ids(self):
        return sorted(self.summaries, reverse=True)

    def summary(self, run_id):
        return self.summaries[run_id]


def test_a_new_world_in_the_batch_does_not_stop_the_comparison():
    def earlier(run, compared=True, alarm=False, world="w"):
        return {**batch(cell(world), run=run), "compared": compared, "alarm": alarm}

    github = _Batches(earlier(1), earlier(2), earlier(3, alarm=True), earlier(4, compared=False), earlier(5, world="elsewhere"), earlier(9))
    now = batch(cell(), cell("added"), run=8)
    assert gather.reference_for(github, now) == (github.summaries[2], [])
    assert gather.reference_for(_Batches(), now) == (None, [])


class _Runs:
    """Run id -> (day, event) for the client's lookup; a run without an entry cannot be looked up."""

    def __init__(self, **runs):
        self.runs = {int(name[1:]): found for name, found in runs.items()}

    def day_and_event(self, run_id):
        return self.runs[run_id]


def _grown_batch(run):
    growth = {"pair_level_from": 2, "apart_percent": 10, "grown_level": 3, "kinds": {"wolf": [run, 10, 0, 1, 1]}}
    return batch(cell(activity={"growth": growth}), run=run)


def _daily(github, client):
    days, problems = gather.daily_runs(github, client, _grown_batch(9), "2026-12-28")
    return [(one.day, one.run, one.scheduled, None if one.growth is None else one.growth["kinds"]["wolf"][0]) for one in days], problems


def test_each_earlier_day_gets_its_newest_scheduled_batch():
    github = _Batches(*(_grown_batch(run) for run in (3, 4, 5, 6, 7, 9, 10)))
    client = _Runs(r9=("2026-12-28", "schedule"), r7=("2026-12-27", "workflow_dispatch"), r6=("2026-12-26", "schedule"),
                   r5=("2026-12-26", "schedule"), r4=("2026-12-25", "schedule"))
    days, problems = _daily(github, client)
    assert days == [("2026-12-26", 6, True, 6), ("2026-12-27", None, None, None), ("2026-12-28", 9, True, 9)] and not problems


def test_a_failed_lookup_of_a_daily_run_gives_one_line_and_the_report_is_still_written(monkeypatch, tmp_path):
    monkeypatch.setattr(growth_report, "BEFORE", tmp_path / "no_before.json")
    monkeypatch.setattr(growth_report, "AFTER", tmp_path / "no_after.json")
    github = _Batches(*(_grown_batch(run) for run in (7, 8, 9)))
    days, problems = _daily(github, _Runs(r9=("2026-12-28", "workflow_dispatch"), r8=("2026-12-27", "schedule")))
    assert days[1:] == [("2026-12-27", 8, True, 8), ("2026-12-28", 9, False, 9)] and days[0][1] is None
    assert problems == ["the daily runs before today (KeyError)"]
    days, problems = _daily(github, _Runs())
    assert [one[1] for one in days] == [None, None, 9] and days[-1][2] is None and len(problems) == 2
    grown = gather.daily_runs(github, _Runs(), _grown_batch(9), "2026-12-28")[0]
    page = gather.build(batch(cell(), run=9), None, problems, None, [], {}, "", "2026-12-28", "o/r", growth_days=grown)
    assert "in each of the three runs after the last change): not measured yet." in page and "Not read: the daily runs before today" in page


def test_without_an_earlier_batch_the_report_does_not_say_nothing_needs_you():
    page = written(batch(cell()), None)
    assert "Nothing needs you" not in page and "nothing else stands out" not in page
    assert "**In short:** nothing broke; no comparison was possible today." in page and "compared with nothing: no earlier batch" in page


def test_without_an_earlier_batch_the_empty_towns_are_still_listed():
    page = written(batch(cell("gone", end=0), cell("gone", 43, end=0), cell("kept")), None)
    assert "`gone` ends with no town left in every run (no comparison)" in page and "`kept`" not in page.split("<details")[0]
    assert "no comparison was possible today." in page and "| 🟠 **1** |" in page and "nothing was compared" in page


def test_a_report_keeps_every_cause_of_its_batch_and_reference_and_names_them():
    four = _report(1, run=1)
    page = written(batch(cell(deaths={"SLEEP_DEPRIVATION": 1}), run=2), batch(cell(deaths={"OLD_AGE": 2}), run=0))
    five = _comment(2, post.BOT, post.with_run_mark(page, 2))
    assert "deaths from fighting, defeat, hazards, starvation, old age, no sleep; townspeople left" in page
    old, new = gather.history_of([four, five], 99)
    assert "deaths:SLEEP_DEPRIVATION" not in old["cols"] and "deaths:SLEEP_DEPRIVATION" in new["cols"]
    assert pick.totals(pick.cells(new), [("w", 42)])["deaths:SLEEP_DEPRIVATION"] == 1


def test_a_cause_the_earlier_reports_did_not_store_is_unknown_there_not_zero():
    history = gather.history_of([_report(n, run=n) for n in range(1, 6)], 99)
    items, _, _ = pick.pick(batch(cell(deaths={"SLEEP_DEPRIVATION": 12})), batch(cell(deaths={"SLEEP_DEPRIVATION": 4}), run=0), history)
    item, = [i for i in items if i["id"] == "deaths:SLEEP_DEPRIVATION:up"]
    assert item["earlier"] == 0
    page = written(batch(cell(deaths={"SLEEP_DEPRIVATION": 12})), batch(cell(deaths={"SLEEP_DEPRIVATION": 4}), run=0))
    assert "More deaths from no sleep" in page and "**Confidence:** low" in page


def test_a_merge_title_loses_its_ticket_count():
    merges = [{"sha": "e" * 40, "pr": 7, "title": "world: hazard drain slower (2 tickets)"}]
    page = written(batch(cell(deaths={"HAZARD": 1})), batch(cell(deaths={"HAZARD": 30}), run=0), {}, merges)
    assert "#7 world: hazard drain slower" in page and "tickets)" not in page


def test_the_workflow_writes_no_daily_report_and_no_job_may_write_to_issues():
    path = Path(__file__).resolve().parents[3] / ".github/workflows/nightly-batch.yml"
    jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]
    assert not [name for name, job in jobs.items() if "write" in job.get("permissions", {}).values() or "issues" in job.get("permissions", {})]
    steps = yaml.safe_dump(jobs)
    assert "daily_report" not in steps and "daily-report" not in steps


def test_a_report_of_the_owners_login_is_a_report_and_never_an_answer():
    mine = {**_report(1), "login": post.OWNER}
    assert post.reports([mine, _comment(2, "someone", mine["body"])]) == [mine]
    assert post.answers([mine]) == {} and post.answers([mine, _comment(2, post.OWNER, "1 fine")])["deaths:COMBAT:up"]["word"] == "fine"


def test_a_ticket_named_in_a_report_of_the_owners_login_is_not_a_seats_record():
    comments = [_report(1), _comment(2, post.OWNER, "1 investigate"),
                _comment(3, post.OWNER, post.with_run_mark(f"{text.MARKER}\nticket deaths:COMBAT:up TCK-20261226-LOOK", 6))]
    assert "no ticket yet" in post.answer_lines(post.answers(comments), [], comments)[0]


def test_a_pull_request_number_names_its_repository_and_nothing_else_changes():
    kept = ["```json\n{\"a\": \"#12\"}\n```", "`#12`", "https://x.example/a#12", "&#35;", "x#12", "a/#12", "## 1. head"]
    assert post.full_references("#12 and (#13)\n| #14 |", "o/r") == "o/r#12 and (o/r#13)\n| o/r#14 |"
    for text_kept in kept:
        assert post.full_references(text_kept, "o/r") == text_kept


@pytest.mark.parametrize("status, expected", [("completed", 30), ("in_progress", None)])
def test_a_finished_run_gives_its_own_duration_however_late_it_is_read(status, expected, monkeypatch):
    run = {"status": status, "run_started_at": "2026-01-01T10:00:00Z", "updated_at": "2026-01-01T10:30:00Z"}
    monkeypatch.setattr(post.Gh, "_call", lambda self, args, body=None: json.dumps(run))
    minutes = post.Gh("o/r", 1).minutes(5)
    assert minutes == expected if expected else minutes > 10_000
