"""TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB: the two stop rules, both sides of each threshold, and what "not measured" does. Made-up counts."""
from __future__ import annotations

from fractions import Fraction

import pytest

from tools.test_architecture import nightly_batch_compare as compare

WORLD = "w"
TPD = 100


def _cell(seed, deaths=10, ticks=1000, alive=1, world=WORLD, **extra):
    return {"world": world, "seed": seed, "people_deaths": deaths, "person_ticks": ticks, "species": {"wolf": {"at_start": 2, "alive_end": alive, "body_ticks": 50}},
            "deaths": [["COMBAT", "human/a", "wolf/b", deaths]], "person_pairs": [], "person_ate_person": 0, "hard_law": [], "final_hash": f"h{seed}",
            "ticks_per_day": TPD, **extra}


def _side(cells, sha="s"):
    return [{"schema": compare.SCHEMA, "sha": sha, "cells": cells}]


def _values(key, values, first_seed=42):
    return [_cell(first_seed + i, **{key: value}) for i, value in enumerate(values)]


@pytest.mark.parametrize("df, critical", [(14, 2.624), (22, 2.508)])
def test_the_t_tail_matches_the_table_at_one_percent(df, critical):
    assert compare.t_upper_tail(critical + 0.002, df) < compare.LEVEL < compare.t_upper_tail(critical - 0.002, df)


@pytest.mark.parametrize("reference_seeds", [8, 16])
@pytest.mark.parametrize("key, higher_is_worse", [("deaths", True), ("ticks", False)])
def test_a_clear_shift_alarms_and_a_small_one_does_not(reference_seeds, key, higher_is_worse):
    ref = [100, 102, 98, 101, 99, 100, 103, 97] * (reference_seeds // 8)
    sign = 1 if higher_is_worse else -1
    big = [v + sign * 5 for v in ref[:8]]  # t is about 5
    small = [v + sign * 1 for v in ref[:8]]  # t is about 1
    assert compare.worse_at_level(big, ref, higher_is_worse)
    assert not compare.worse_at_level(small, ref, higher_is_worse)
    assert not compare.worse_at_level(big, ref, not higher_is_worse)  # the good direction never alarms


def test_zero_spread_alarms_on_any_worse_mean_only():
    assert compare.worse_at_level([11] * 8, [10] * 8, True)
    assert not compare.worse_at_level([10] * 8, [10] * 8, True)
    assert not compare.worse_at_level([9] * 8, [10] * 8, True)


@pytest.mark.parametrize("reference_seeds", [8, 16])
@pytest.mark.parametrize("lost, alarmed", [(4, False), (5, True)])
def test_a_species_lost_in_five_more_of_eight_seeds_alarms(reference_seeds, lost, alarmed):
    new = [_cell(42 + i, alive=0 if i < lost else 1) for i in range(8)]
    ref = [_cell(42 + i) for i in range(reference_seeds)]
    alarms, skipped = compare.judge(_side(new), _side(ref))
    assert not skipped
    assert any("died out" in line for line in alarms) is alarmed
    assert compare.lost_share(_side(new), WORLD, "wolf") == Fraction(lost, 8)


def test_two_summaries_make_one_side_of_sixteen_seeds():
    side = _side([_cell(42 + i) for i in range(8)]) + _side([_cell(50 + i, alive=0) for i in range(8)])
    assert compare.lost_share(side, WORLD, "wolf") == Fraction(1, 2)


@pytest.mark.parametrize("where", ["new", "reference"])
def test_a_cell_that_was_not_measured_is_red_and_never_a_zero_or_a_survivor(where):
    good = [_cell(42 + i) for i in range(8)]
    bad = good[:-1] + [{"world": WORLD, "seed": 49, "error": "no cause record"}]
    new, ref = (bad, good) if where == "new" else (good, bad)
    result = compare.report(_side(new), {"last good batch": _side(ref)})
    assert result["red"] and not result["alarm"]
    assert any("no cause record" in line for line in result["not_measured"])
    assert "died out" not in result["markdown"]


def test_a_missing_reference_is_red_and_no_reference_at_all_is_not():
    new = _side([_cell(42 + i) for i in range(8)])
    assert compare.report(new, {}, ["no reference (baseline): run 1: expired"])["red"]
    first_batch = compare.report(new, {})
    assert not first_batch["red"] and "nothing" in first_batch["markdown"]


def test_a_pair_is_new_only_when_no_reference_has_it():
    pair = [["human/a", "human/b", 1]]
    new = _side([_cell(42 + i, person_pairs=pair) for i in range(8)])
    with_pair = _side([_cell(42 + i, person_pairs=pair) for i in range(8)])
    without = _side([_cell(42 + i) for i in range(8)])
    assert not compare.defects(new, [without, with_pair])
    assert compare.defects(new, [without]) == ["new person-on-person pair: human/a killed human/b"]
    assert not compare.defects(new, [])


def test_eating_a_person_and_a_hard_law_error_alarm_without_a_reference_and_a_warning_does_not():
    new = _side([_cell(42, person_ate_person=2), _cell(43, hard_law=[["LAW-X", "ERROR", 3, 7, 5]]), _cell(44, hard_law=[["LAW-Y", "WARNING", 1, 1, 1]])])
    lines = compare.defects(new, [])
    assert len(lines) == 2 and "ate" in lines[0] and "LAW-X ERROR x3, first at tick 7, entity 5" in lines[1]


def test_changed_hashes_are_listed_and_not_red():
    ref = _side([_cell(42 + i) for i in range(8)])
    new = _side([_cell(42 + i, final_hash=f"other{i}") for i in range(8)])
    result = compare.report(new, {"last good batch": ref})
    assert not result["red"] and "changed final hashes (8)" in result["markdown"]


def test_a_repeat_names_each_differing_cell_with_both_hashes():
    first = {"cells": [_cell(42), _cell(43)]}
    second = {"cells": [_cell(42), _cell(43, deaths=11, final_hash="x")]}
    assert compare.repeat_differences(first, first) == []
    (line,) = compare.repeat_differences(first, second)
    assert "seed 43" in line and "h43" in line and "x" in line and "people_deaths" in line


def test_the_detectable_shift_grows_with_the_spread_and_shrinks_with_seeds():
    assert compare.t_critical(14, 0.01) == pytest.approx(2.624, abs=0.001)
    narrow, wide = [99, 101] * 4, [90, 110] * 4
    assert compare.detectable_share(wide) > compare.detectable_share(narrow) > compare.detectable_share(narrow * 2)
    assert compare.detectable_share(wide) == pytest.approx((2.624 + 0.868) * 10.690 * 0.5 / 100, rel=0.001)


def test_the_report_shows_lost_species_looted_food_and_the_trial_figures_without_a_reference():
    new = _side([_cell(42 + i, alive=0 if i < 2 else 1, person_looted_person_food=int(i == 3)) for i in range(8)])
    text = compare.report(new, {}, figures="TRIAL FIGURES")["markdown"]
    assert "wolf in 1/4" in text and "seed 45 x1" in text and "TRIAL FIGURES" in text


@pytest.mark.parametrize("lost, listed", [(3, False), (4, True), (8, True)])
def test_a_species_already_lost_in_more_than_three_eighths_is_listed_as_one_the_rule_cannot_fire_for(lost, listed):
    ref = _side([_cell(42 + i, alive=0 if i < lost else 1) for i in range(8)])
    assert bool(compare.cannot_fire(ref)) is listed
    assert f"cannot fire for (against baseline): {'w: wolf' if listed else 'no species'}" in compare.report(ref, {"baseline": ref})["markdown"]


def test_seeds_under_half_their_townspeople_are_listed_for_both_sides_and_never_alarm():
    def side(ends):
        return _side([_cell(42 + i, townspeople={"start": 20, "end": end, "day1_deaths": 3, "start_bandits_alive_day1": 1}) for i, end in enumerate(ends)])

    assert compare.townspeople_halved(side([0, 9, 10, 22]), WORLD) == "2 of 4"  # 10 of 20 is half, not below
    result = compare.report(side([1] * 8), {"baseline": side([20] * 8)})
    text = result["markdown"]
    assert not result["alarm"] and "below half their starting number: 8 of 8" in text and "under half, reference baseline: w 0 of 8" in text
    assert "seed 42: 1 of 20 left, 3 died on day 1, 1 starting bandit(s) alive after day 1" in text
    assert compare.townspeople_halved(_side([_cell(42), _cell(43)]), WORLD) == "not recorded"


def test_a_batch_with_nothing_measured_still_reports():
    nothing = _side([{"world": WORLD, "seed": 42 + i, "error": "no document"} for i in range(8)])
    result = compare.report(nothing, {"last good batch": _side([_cell(42 + i) for i in range(8)])})
    assert result["red"] and not result["alarm"] and "no document" in result["markdown"]


def test_a_ruled_pair_is_listed_and_not_an_alarm_and_its_reverse_still_alarms():
    new = _side([_cell(42 + i, person_pairs=[["human/a", "orc/b"], ["orc/b", "human/a"]]) for i in range(8)])
    ref = {"last good batch": _side([_cell(42 + i) for i in range(8)])}
    ruled = {"human/a killed orc/b": "123"}
    result = compare.report(new, ref, ruled=ruled)
    assert result["alarms"] == ["new person-on-person pair: orc/b killed human/a"]
    assert "### Ruled pairs seen\n- human/a killed orc/b (ruled in comment 123)" in result["markdown"]
    assert not compare.report(new, ref, ruled={**ruled, "orc/b killed human/a": "124"})["red"]
