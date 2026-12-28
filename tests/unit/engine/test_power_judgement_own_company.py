"""The observer's own companions in the one "can I win?" judgement (``src/engine/power_judgement.py``): the whole companion test, one case per clause.

The observer stands at x 10 and the other at x 12; bodies and the settings are those of ``test_power_judgement.py``.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.species import species_of
from src.engine import power_judgement
from src.engine.power_judgement import judge_power
from tests.unit.engine.test_power_judgement import DAY, RULES, body, state_of
from tests.helpers.scenario import compile_world


@pytest.fixture(scope="module")
def world():
    return compile_world("frontier_living_world", 42)


@pytest.fixture(scope="module")
def templates(world):
    return {name: next(e for e in world.entities.values() if species_of(e) == name) for name in ("human", "wolf")}


KINDS = {"people": ("human", "town"), "a pack animal": ("wolf", "wild_beast_pack")}


def scene(templates, kind="people"):
    """A clever-or-not observer of the kind and a stranger of another people at x 12, both of band 1."""
    species, faction = KINDS[kind]
    observer = body(templates[species], 1, 10, faction=faction)
    other = body(templates["human"], 2, 12, faction="orc_clan")
    return observer, other, species, faction


def mates(templates, species, faction, *xs):
    return [body(templates[species], 3 + i, x, faction=faction) for i, x in enumerate(xs)]


def judge(world, observer, other, *company):
    state = state_of(world, observer, other, *company)
    result = judge_power(observer, other, state, settings=RULES)
    assert result.own_company_delta == (1 if result.own_company_count >= RULES.company_min_bodies else 0)
    assert result.own_band == max(0, min(3, result.own_base_band + result.own_condition_delta + result.own_company_delta))
    assert result.can_overcome == (result.own_band > result.perceived_band)
    return result


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("count, delta", [(0, 0), (1, 0), (2, 1), (3, 1)])
def test_two_companions_raise_the_own_band_by_one(world, templates, kind, count, delta):
    observer, other, species, faction = scene(templates, kind)
    result = judge(world, observer, other, *mates(templates, species, faction, *[9] * count))
    assert (result.own_company_count, result.own_company_delta) == (min(count, 2), delta)


@pytest.mark.parametrize(
    "other_x, x, counted",
    [
        (11, 17, 2),  # 7 from the observer, 6 from the other
        (11, 18, 0),  # 7 from the other
        (15, 6, 2),  # 4 from the observer, 9 from the other
        (12, 5, 0),  # 5 from the observer, 7 from the other
    ],
)
def test_a_companion_is_near_the_observer_or_near_the_other(world, templates, other_x, x, counted):
    observer, _other, species, faction = scene(templates)
    other = body(templates["human"], 2, other_x, faction="orc_clan")
    assert judge(world, observer, other, *mates(templates, species, faction, x, x)).own_company_count == counted


def test_a_third_side_beside_the_other_counts_for_neither(world, templates):
    observer, other, _species, _faction = scene(templates)
    # of neither side's faction and not of the other's species, which alone would make them its company
    result = judge(world, observer, other, *mates(templates, "wolf", "swamp_tribe", 13, 13))
    assert (result.own_company_count, result.company_count) == (0, 0)


def test_an_unseen_companion_beside_the_other_is_not_counted(world, templates, monkeypatch):
    observer, other, species, faction = scene(templates)
    pair = mates(templates, species, faction, 17, 17)
    real = power_judgement.perceives
    monkeypatch.setattr(power_judgement, "perceives", lambda x, b, **kw: b.id == other.id and real(x, b, **kw))
    assert judge(world, observer, other, *pair).own_company_count == 0


def test_a_companion_that_just_stepped_away_from_the_other_beside_it_is_not_counted(world, templates):
    observer, other, species, faction = scene(templates)
    pair = mates(templates, species, faction, 17, 17)  # 5 from the other, having come from 4
    left = [replace(m, navigation=replace(m.navigation, last_position=(16.0, 10.0), last_moved_tick=DAY)) for m in pair]
    assert judge(world, observer, other, *left).own_company_count == 0


def test_a_body_that_just_stepped_away_from_the_other_is_not_counted(world, templates):
    observer, other, species, faction = scene(templates)
    pair = mates(templates, species, faction, 9, 9)

    def stepped(mate, previous_x, moved_tick):
        return replace(mate, navigation=replace(mate.navigation, last_position=(previous_x, 10.0), last_moved_tick=moved_tick))

    assert judge(world, observer, other, *(stepped(m, 10.0, DAY) for m in pair)).own_company_count == 0, "it came from nearer: moving away"
    assert judge(world, observer, other, *(stepped(m, 8.0, DAY) for m in pair)).own_company_count == 2, "it came closer"
    assert judge(world, observer, other, *(stepped(m, 10.0, DAY - 1000) for m in pair)).own_company_count == 2, "an old step is not leaving"


def test_dead_lodged_and_mixed_kind_bodies_are_not_counted(world, templates):
    observer, other, species, faction = scene(templates)
    dead, lodged = mates(templates, species, faction, 9, 9)
    dead = replace(dead, combat=replace(dead.combat, alive=False, hp=0))
    lodged = replace(lodged, navigation=replace(lodged.navigation, lodged_in=1))
    mixed = body(templates["wolf"], 5, 9, faction="wild_beast_pack")
    assert judge(world, observer, other, dead, lodged, mixed).own_company_count == 0


def test_a_body_that_reads_the_other_differently_is_not_counted(world, templates, monkeypatch):
    observer, other, species, faction = scene(templates)
    pair = mates(templates, species, faction, 9, 9)
    monkeypatch.setattr(power_judgement, "can_eat", lambda x, _other: x.id == 3)
    assert judge(world, observer, other, *pair).own_company_count == 1, "only the one that reads it as the observer does"


@pytest.mark.parametrize("kind", KINDS)
def test_a_body_of_another_faction_is_not_counted(world, templates, kind):
    observer, other, species, _faction = scene(templates, kind)
    assert judge(world, observer, other, *mates(templates, species, "swamp_tribe", 9, 9)).own_company_count == 0


def test_an_unperceived_other_is_judged_with_no_company(world, templates):
    observer, _other, species, faction = scene(templates)
    unseen = body(templates["human"], 2, 200, faction="orc_clan")
    assert judge(world, observer, unseen, *mates(templates, species, faction, 9, 9)).own_company_count == 0


def test_a_mate_that_does_not_itself_perceive_the_other_still_counts(world, templates, monkeypatch):
    observer, other, species, faction = scene(templates)
    pair = mates(templates, species, faction, 9, 9)
    real = power_judgement.perceives
    monkeypatch.setattr(power_judgement, "perceives", lambda x, b, **kw: x.id == observer.id and real(x, b, **kw))
    assert judge(world, observer, other, *pair).own_company_count == 2, "only the observer's perception is asked"


def test_the_count_does_not_depend_on_body_order(world, templates):
    observer, other, species, faction = scene(templates)
    crowd = mates(templates, species, faction, 9, 8, 7)
    assert judge(world, observer, other, *crowd) == judge(world, observer, other, *reversed(crowd))
