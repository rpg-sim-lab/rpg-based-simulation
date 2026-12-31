"""TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB: what alarms, what is only listed, and what "not run" does (owner #1093 8024911069). Made-up counts."""
from __future__ import annotations

from tools.test_architecture import nightly_batch_compare as compare

WORLD = "w"
TPD = 100


def _cell(seed, deaths=10, ticks=1000, alive=1, world=WORLD, **extra):
    checks = {"hard_rules": {rule: {"count": 0, "examples": []} for rule in ("V1", "V2", "V6", "V8")}, "repeated_moves": {"count": 0, "examples": []},
              "quests": {"created": 0, "taken": 0, "finished": 0},
              "state_digests": {"terrain": "t"}, "hash_seed": "0", "wall_seconds": 30.0, "compute_seconds": 10.0, "ticks": 100}
    return {**checks, "world": world, "seed": seed, "people_deaths": deaths, "person_ticks": ticks, "species": {"wolf": {"at_start": 2, "alive_end": alive, "body_ticks": 50}},
            "deaths": [["COMBAT", "human/a", "wolf/b", deaths]], "person_pairs": [], "person_ate_person": 0, "hard_law": [], "final_hash": f"h{seed}",
            "ticks_per_day": TPD, **extra}


def _side(cells, sha="s"):
    pair = {**cells[0], "hash_seed": "1"}
    return [{"schema": compare.SCHEMA, "sha": sha, "cells": cells, "hash_pair": pair}]


def _values(key, values, first_seed=42):
    return [_cell(first_seed + i, **{key: value}) for i, value in enumerate(values)]


def test_a_large_death_rise_and_an_extinction_are_listed_and_raise_no_alarm_while_an_eaten_person_does():
    ref = _side([_cell(42), _cell(43)])
    worse = _side([_cell(42, deaths=200, ticks=10, alive=0), _cell(43, deaths=200, ticks=10, alive=0)])
    result = compare.report(worse, {"last good batch": ref})
    assert not result["red"] and not result["alarm"] and not result["alarms"]
    assert "| w | 42 | 200 | 200 | 0.1 | wolf | 30 |" in result["markdown"]
    eaten = compare.report(_side([_cell(42, person_ate_person=2), _cell(43)]), {"last good batch": ref})
    assert eaten["alarm"] and eaten["red"] and "w seed 42: a person ate from a person's body 2 time(s)" in eaten["alarms"]


def test_a_crashed_cell_alarms_and_names_its_reason():
    crashed = {"world": WORLD, "seed": 43, "crashed": "run_error", "error": "ZeroDivisionError", "wall_seconds": 12.4}
    result = compare.report(_side([_cell(42), crashed]), {})
    assert result["alarm"] and result["red"] and not result["not_run"]
    assert result["alarms"] == ["w seed 43: the run failed (run_error): ZeroDivisionError"]
    assert "| w | 43 | failed | failed | failed | failed | 12 |" in result["markdown"]


def test_a_cell_that_did_not_run_reads_not_run_never_zero_and_is_red_without_an_alarm():
    result = compare.report(_side([_cell(42), {"world": WORLD, "seed": 43, "error": "no document"}]), {"last good batch": _side([_cell(42), _cell(43)])})
    assert result["red"] and not result["alarm"]
    assert result["not_run"] == ["w seed 43: not run (no document)"]
    assert "| w | 43 | not run | not run | not run | not run | not run |" in result["markdown"]


def test_a_missing_reference_is_red_and_a_first_batch_has_nothing_to_compare_with_and_is_green():
    new = _side([_cell(42), _cell(43)])
    assert compare.report(new, {}, ["no reference (last good batch): run 1: expired"])["red"]
    first_batch = compare.report(new, {})
    assert not first_batch["red"] and "Compared against: nothing to compare with yet" in first_batch["markdown"]


def test_known_losses_are_listed_with_their_tickets_and_change_nothing():
    known = {"w": {"tickets": ["TCK-A", "TCK-B"]}, "x": {"note": "real hazards"}}
    result = compare.report(_side([_cell(42, alive=0)]), {}, known=known)
    assert not result["red"]
    assert "### Known losses\n- w: TCK-A, TCK-B\n- x: real hazards" in result["markdown"]


def test_a_new_pair_is_listed_with_its_fields_and_the_report_stays_green():
    pair = [["human/a", "orc/b", 2, "COMBAT", 310]]
    new = _side([_cell(42, person_pairs=pair)] + [_cell(43 + i) for i in range(7)])
    without = _side([_cell(42 + i) for i in range(8)])
    result = compare.report(new, {"last good batch": without})
    assert not result["red"] and not result["alarm"]
    assert f"### New person pairs (read by hand)\n- {WORLD} seed 42: first tick 310, human/a killed orc/b, cause COMBAT, count 2" in result["markdown"]
    # known by killer and victim alone, so a three-item row of an older document still loads and counts
    assert not compare.new_pair_lines(new, [_side([_cell(42, person_pairs=[["human/a", "orc/b", 1]])])])
    assert "cause not recorded, count 1" in compare.new_pair_lines(_side([_cell(42, person_pairs=[["human/a", "orc/b", 1]])]), [without])[0]
    assert not compare.new_pair_lines(new, [])


def test_eating_a_person_and_a_hard_law_error_alarm_without_a_reference_and_a_warning_does_not():
    new = _side([_cell(42, person_ate_person=2), _cell(43, hard_law=[["LAW-X", "ERROR", 3, 7, 5]]), _cell(44, hard_law=[["LAW-Y", "WARNING", 1, 1, 1]])])
    lines = compare.defects(new)
    assert len(lines) == 2 and "ate" in lines[0] and "LAW-X ERROR x3, first at tick 7, entity 5" in lines[1]


def test_changed_hashes_are_listed_and_not_red():
    ref = _side([_cell(42), _cell(43)])
    new = _side([_cell(42, final_hash="other0"), _cell(43, final_hash="other1")])
    result = compare.report(new, {"last good batch": ref})
    assert not result["red"] and "changed final hashes (2)" in result["markdown"]


def test_a_repeat_names_each_differing_cell_with_both_hashes_and_ignores_the_wall_time():
    first = {"cells": [_cell(42, wall_seconds=300.0), _cell(43)]}
    second = {"cells": [_cell(42, wall_seconds=410.0), _cell(43, deaths=11, final_hash="x")]}
    assert compare.repeat_differences(first, first) == []
    (line,) = compare.repeat_differences(first, second)
    assert "seed 43" in line and "h43" in line and "x" in line and "people_deaths" in line


def test_looted_food_is_listed_without_a_reference():
    text = compare.report(_side([_cell(42), _cell(45, person_looted_person_food=1)]), {})["markdown"]
    assert "seed 45 x1" in text


def test_seeds_under_half_their_townspeople_are_listed_for_both_sides_and_never_alarm():
    def side(ends):
        return _side([_cell(42 + i, townspeople={"start": 20, "end": end, "day1_deaths": 3, "start_bandits_alive_day1": 1}) for i, end in enumerate(ends)])

    assert compare.townspeople_halved(side([0, 9, 10, 22]), WORLD) == "2 of 4"  # 10 of 20 is half, not below
    result = compare.report(side([1] * 8), {"the given runs": side([20] * 8)})
    text = result["markdown"]
    assert not result["alarm"] and "below half their starting number: 8 of 8" in text and "under half, reference the given runs: w 0 of 8" in text
    assert "seed 42: 1 of 20 left, 3 died on day 1, 1 starting bandit(s) alive after day 1" in text
    assert compare.townspeople_halved(_side([_cell(42), _cell(43)]), WORLD) == "not recorded"


def test_a_batch_with_nothing_run_still_reports():
    nothing = _side([{"world": WORLD, "seed": seed, "error": "no document"} for seed in (42, 43)])
    result = compare.report(nothing, {"last good batch": _side([_cell(42), _cell(43)])})
    assert result["red"] and not result["alarm"] and "no document" in result["markdown"]
