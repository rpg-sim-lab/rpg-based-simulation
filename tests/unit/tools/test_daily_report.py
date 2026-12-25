"""The plain daily report (TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.test_architecture import daily_report_pick as pick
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
    title = "@everyone <b>hazard</b> ```rm -rf $(x)``` https://evil.example " + "word " * 60
    merges = [{"sha": "b" * 40, "pr": 5, "title": title}, {"sha": "c" * 40, "pr": 6, "title": "terrain is not food for threats"}]
    page = written(batch(cell(deaths={"STARVATION": 30})), batch(cell(deaths={"STARVATION": 1}), run=0), {}, merges)
    assert "#6 terrain is not food" in page and "#5" not in page  # "threats" is not "eat"
    safe = text.harmless(title)
    assert not any(c in safe for c in "@<>`") and "://" not in safe and len(safe) <= text.TITLE_LIMIT and safe.endswith("word…")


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
                 "Moved, but not enough to count: townspeople left 190 to 230 of 396.", "none can be named, there is no earlier run",
                 "**In short:** the hard checks passed; 1 to look at, 1 worth knowing, 1 gain(s)."):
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
