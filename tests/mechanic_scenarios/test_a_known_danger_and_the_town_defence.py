"""Who goes to help is the same with the price of a known danger as without it, and the guards come at least as near: against one raider, and against two, where
each is a danger beside the fight with the other. Their steps may differ.
(TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE)"""
from __future__ import annotations

import dataclasses

import pytest

from src.ai.goals import land_price
from src.ai.goals.base import GoalScore
from src.core.state import AuthoritativeState, EntityState
from src.core.strategic import GoalKind
from tests.mechanic_scenarios.test_a_known_danger_raises_the_price_of_a_way import (
    _danger_not_priced,
)
from tests.mechanic_scenarios.test_town_answers_an_attack import (
    ATTACKER,
    MID,
    NEAR,
    _body,
    _run,
    _world,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

SECOND = 6


def _two_raiders() -> AuthoritativeState:
    """The town's world with a second orc brute two tiles past the shopkeeper."""
    world = _world()
    second = dataclasses.replace(_body(ATTACKER, "orc", "orc_clan", "orc_brute", 150, 18, 5), id=SECOND)
    second = dataclasses.replace(second, navigation=dataclasses.replace(second.navigation, position=(2.0, 0.0)))
    return dataclasses.replace(world, entities={**world.entities, SECOND: second}, town_entity_ids=set(world.town_entity_ids) | {SECOND})


def _fight_bids(world: AuthoritativeState, priced: bool) -> list:
    """Every fight and agreed-task bid of the run, as it leaves the price of the way: (body, goal, target, utility)."""
    bids: list = []
    real = land_price._taken_off

    def record(entity: EntityState, score: GoalScore, land: float, danger: float) -> GoalScore:
        out = real(entity, score, land, danger)
        if score.kind in (GoalKind.COMBAT_ENGAGE, GoalKind.AGREED_TASK):
            bids.append((entity.id, score.kind.value, score.target_id, out.utility))
        return out

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(land_price, "_taken_off", record)
        if not priced:
            patch.setattr(land_price, "priced_dangers", lambda *_: ())
        _run(world)
    return bids


def test_against_two_raiders_the_fight_and_recruit_bids_are_those_without_the_price() -> None:
    """The other raider belongs to the same fight, so it takes nothing off either bid."""
    priced, unpriced = _fight_bids(_two_raiders(), True), _fight_bids(_two_raiders(), False)

    assert {goal for _body_id, goal, _target, utility in unpriced if utility > 0.0} == {"combat_engage", "agreed_task"}, "setup: both are bid"
    assert sorted(set(priced)) == sorted(set(unpriced))


@pytest.mark.parametrize("world", [_world, _two_raiders], ids=["one-raider", "two-raiders"])
def test_who_goes_to_help_is_the_same_with_and_without_the_price(world):
    *_, answered, distance = _run(world())
    with _danger_not_priced():
        *_, base_answered, base_distance = _run(world())

    assert {NEAR, MID} <= set(base_answered), "setup: without the price both guards answer"
    assert set(answered) == set(base_answered), (answered, base_answered)
    for guard in (NEAR, MID):
        assert min(distance[guard].values()) <= min(base_distance[guard].values()), f"guard {guard} comes as near as without the price"
