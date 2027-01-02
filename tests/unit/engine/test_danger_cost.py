"""What a known danger adds to the price of a way (Bible ch04): which ways and places count, whose goal is left out, how a report fades."""
from __future__ import annotations

from dataclasses import replace

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.danger_settings import danger_settings
from src.core.builder import V2EntityBuilder
from src.core.cognition import DangerKind, DangerReport, DangerSense
from src.core.strategic import GoalKind
from src.engine.danger_cost import PricedDanger, danger_on_way, dangers_to_a_goal
from src.engine.danger_reports import remembered_foes

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("unit")]

BODY = V2EntityBuilder(7).kind("human").location(20.0, 20.0).build()


def _at(x: float, y: float, price: float = 40.0, source: int | None = 9, targets: tuple = ()) -> PricedDanger:
    return PricedDanger((x, y), source, targets, price, True)


@pytest.mark.parametrize("danger, target, price", [
    (_at(28, 23), (36.0, 20.0), 40.0),   # the way passes 3 tiles off
    (_at(28, 25), (36.0, 20.0), 40.0),   # exactly 5
    (_at(28, 26), (36.0, 20.0), 0.0),    # 6
    (_at(17, 20), (36.0, 20.0), 0.0),    # the way leads off
    (_at(17, 20), (20.0, 20.0), 40.0),   # a place this near and no farther than the body stands now
    (_at(23, 20), (20.0, 23.0), 0.0),    # a place farther off than now, by a way that never comes nearer
    (_at(40, 20), (36.0, 20.0), 40.0),   # the place itself is near it
])
def test_which_ways_and_places_a_danger_counts_for(danger, target, price):
    assert danger_on_way(BODY, None, (danger,), target) == price


def test_only_the_worst_danger_counts():
    dangers = (_at(28, 20, price=8.0), _at(30, 20, price=80.0), _at(10, 20, price=80.0))

    assert danger_on_way(BODY, None, dangers, (36.0, 20.0)) == 80.0


def test_a_goal_is_not_priced_by_the_enemy_it_is_aimed_at():
    hunted, other = _at(28, 20, source=3), _at(30, 20, source=4)
    named = _at(30, 20, source=5, targets=("danger:a",))

    assert dangers_to_a_goal((hunted, other), "3", 3, (28.0, 20.0)) == (other,)
    assert dangers_to_a_goal((hunted, other), "body:4", None, (30.0, 20.0)) == (hunted,)
    assert dangers_to_a_goal((named, other), "danger:a", None, (30.0, 20.0)) == (other,)


def test_a_walk_to_a_fight_is_not_priced_by_the_enemies_around_it_but_is_by_one_on_the_way():
    heard = _at(40, 20, source=None, targets=("danger:a",))
    there, elsewhere = _at(45, 20, source=3), _at(28, 20, source=4)

    assert dangers_to_a_goal((heard, there, elsewhere), "danger:a", None, (40.0, 20.0), True) == (elsewhere,)
    assert dangers_to_a_goal((there, elsewhere), "9", 9, (40.0, 20.0), True) == (elsewhere,)
    assert dangers_to_a_goal((there, elsewhere), "9", 9, (40.0, 20.0)) == (there, elsewhere), "a hunt is priced by what stands near its prey"


def test_a_report_fades_evenly_to_nothing_over_its_life():
    life = danger_settings().danger_report_forget_ticks
    report = DangerReport(DangerKind.ATTACK, 99, (30.0, 20.0), 0, 100, DangerSense.HEARD)
    body = replace(BODY, cognition=replace(BODY.cognition, memory=replace(BODY.cognition.memory, dangers=(report,))))

    assert [remembered_foes(body, 100 + share)[0].freshness for share in (0, life // 2, life, life + 50)] == [1.0, 0.5, 0.0, 0.0]


def test_every_goal_that_meets_a_need_is_a_goal_kind():
    assert set(danger_settings().critical_need_goals) <= {kind.value for kind in GoalKind}
