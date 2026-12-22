"""PERC-02b (designer ruling on risk 1): `tactical_rest.in_danger` takes the tick, so a body hit within the window by a STATIONARY hostile is in danger.

The closing step acts only within THREAT_RANGE; a hit the subject felt is observable at any distance. A resting or eating subject struck by an archer that stands still, or by an
adjacent stationary attacker, must not carry on resting or eating (the hit half of `coming_for`, reached through `present_threat_terms(..., tick)`).
"""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.engine.starvation import STARVING_LINE
from src.engine.tactical_rest import eat_carried_update, in_danger
from src.engine.tactical_threat import ATTACKED_RECENTLY_WINDOW_TICKS
from tests.helpers.judgement import clock

TICK = 300


def _subject(hit_by=None, hit_tick=TICK - 2):
    s = V2EntityBuilder(1).kind("hero").location(0.0, 0.0).combat(hp=100, max_hp=100, alive=True).build()
    if hit_by is not None:
        s = replace(s, combat=replace(s.combat, last_hit_tick=hit_tick, last_hit_attackers=(hit_by,)))
    return s


def _stationary(at):
    return (V2EntityBuilder(2).kind("monster").location(*at).identity(faction=Faction.MONSTER_HORDE)
            .combat(hp=100, max_hp=100, alive=True, readiness=100.0).build())  # no last_position: it has not moved


def test_an_archer_that_stands_still_and_hit_the_subject_within_the_window_is_a_danger():
    archer = _stationary((3.0, 0.0))
    assert in_danger(_subject(hit_by=2), [archer], clock(tick=TICK))


def test_an_adjacent_stationary_attacker_that_hit_the_subject_is_a_danger():
    assert in_danger(_subject(hit_by=2), [_stationary((1.0, 0.0))], clock(tick=TICK))


def test_the_same_archer_without_a_felt_hit_is_not_a_danger():
    assert not in_danger(_subject(), [_stationary((3.0, 0.0))], clock(tick=TICK))


def test_a_hit_older_than_the_window_or_by_another_body_is_not_a_danger():
    archer = _stationary((6.0, 0.0))
    assert not in_danger(_subject(hit_by=2, hit_tick=TICK - ATTACKED_RECENTLY_WINDOW_TICKS - 1), [archer], clock(tick=TICK))
    assert not in_danger(_subject(hit_by=99), [archer], clock(tick=TICK))


def test_with_no_tick_only_the_closing_half_reads():
    assert not in_danger(_subject(hit_by=2), [_stationary((6.0, 0.0))], clock())


def _meal_of_a_struck_subject(hunger, hitter_at):
    """The eat-carried decision of a subject holding berries, hit 2 ticks ago by a stationary body at ``hitter_at``."""
    from src.core.state import ItemStack

    hungry = _subject(hit_by=2)
    hungry = replace(hungry, biological=replace(hungry.biological, hunger=hunger), inventory=replace(hungry.inventory, items=[ItemStack("wild_berries", 1)]))
    return eat_carried_update(hungry, [_stationary(hitter_at)], clock(tick=TICK))


def test_a_struck_subject_does_not_eat_what_it_carries_in_front_of_its_hitter():
    assert _meal_of_a_struck_subject(STARVING_LINE - 5.0, (6.0, 0.0)) is None


def test_a_starving_struck_subject_does_not_eat_while_its_hitter_can_still_reach_it():
    assert _meal_of_a_struck_subject(STARVING_LINE + 4.0, (1.0, 0.0)) is None


def test_a_starving_struck_subject_eats_once_its_hitter_is_out_of_reach():
    """Past the starving line a hit acts only while the hitter can still reach the subject (divergence 2.207), and the meal yields only to an acting hostile (#1093 7651230714)."""
    assert _meal_of_a_struck_subject(STARVING_LINE + 4.0, (6.0, 0.0)) is not None
