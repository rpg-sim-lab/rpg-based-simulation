"""Arithmetic of the goal-baseline report (TCK-20261225-COUNT-THE-WINNING-GOAL-AND-TIME-SAVED-MOMENTS-BEFORE-AMBITIONS). SYNTHETIC rows; nothing from ``src``."""

from __future__ import annotations

from collections import Counter

from tools.rpg_measure import goal_baseline_report as report

BODIES = {
    "1": {"id": 1, "kind": "wolf", "occupation": "hungry_wolf", "archetype_id": None, "first_tick": 0, "removed_tick": None, "alive_ticks": 200},
    "2": {"id": 2, "kind": "human", "occupation": "guard", "archetype_id": None, "first_tick": 0, "removed_tick": None, "alive_ticks": 100},
    "3": {"id": 3, "kind": "human", "occupation": "guard", "archetype_id": None, "first_tick": 0, "removed_tick": None, "alive_ticks": 100},
}


def _row(entity_id, *scores, winner=None):
    candidates = [{"kind": f"k{i}", "utility": s} for i, s in enumerate(scores)]
    return {"entity_id": entity_id, "candidates": candidates, "winner": None if winner is None else candidates[winner]}


def test_shares_count_passes_and_bodies_three_ways():
    goals = report.collect_goals([_row(2, 10.0), _row(2, 60.0, 40.0, winner=0), _row(2, 70.0, winner=0), _row(3, 30.0, 30.0)], BODIES)["human/guard"]
    under = goals.under(25.0)
    assert under["passes"] == "25.0% (1/4)"
    assert under["bodies_ever"] == "50.0% (1/2)"
    assert under["bodies_median"] == "0.0% (0/2)"
    assert goals.under(50.0)["bodies_always"] == "50.0% (1/2)"
    assert goals.gaps == [20.0, 0.0]
    assert goals.single == 2
    assert goals.winners == {"k0": [60.0, 70.0]}
    assert goals.no_winner == 2


def test_a_pass_with_no_candidate_is_its_own_row_and_not_under_a_threshold():
    goals = report.collect_goals([_row(1), _row(1, 80.0, winner=0)], BODIES)["wolf/hungry_wolf"]
    assert goals.no_candidate == 1
    assert goals.under(25.0)["passes"] == "0.0% (0/1)"


def test_think_rates_separate_calls_from_trace_rows():
    passes = {"2": {"5": [1, 2, 0], "25": [1, 1, 3]}, "3": {"5": [1, 1, 0]}}
    row = report.think_rates(passes, BODIES, {"2": 1})["human/guard"]
    assert (row["bodies"], row["alive_ticks"], row["expiry_passes"], row["evaluate_calls"], row["decide_calls"], row["trace_rows"]) == (2, 200, 3, 4, 3, 1)


def test_bodies_are_chosen_by_category_and_most_competitions():
    bodies = {**BODIES, "4": {**BODIES["1"], "id": 4, "kind": "deer", "occupation": "wild_small_plant_eater"}}
    assert report.choose_bodies(bodies, {"3": 9, "2": 2, "1": 1}) == {"fighter": "3", "wolf": "1", "grazer": "4"}


def test_life_story_merges_hurt_spells_and_names_the_death():
    events = [
        {"tick": 0, "type": "place", "pos": [1, 1], "region": "town"},
        {"tick": 0, "type": "goal", "goal": None},
        {"tick": 10, "type": "hurt", "damage": 3, "hp": 7, "by": 1},
        {"tick": 20, "type": "hurt", "damage": 4, "hp": 3, "by": 1},
        {"tick": 30, "type": "died", "cause": "combat", "by": 1, "pos": [2, 2]},
    ]
    story = report.life_story("fighter", BODIES["2"], events, Counter({"danger": 2}), {"danger": [40.0, 60.0]})
    assert "danger: won 2 times, mean score 50.0" in story
    assert "tick 10-20: lost 7 hp (down to 3), last attacker 1" in story
    assert "died (combat, last attacker 1)" in story
