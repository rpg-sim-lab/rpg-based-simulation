"""Landings of one tick go by what was left over when each swing started, with bars taken from really applied ticks (TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING)."""
from __future__ import annotations

import pytest

from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.apply import ApplyPath
from src.engine.domain.combat_actions import CombatActions
from src.engine.pipeline_phases.actions import blows_by_readiness
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

FIRST, SECOND = 1, 2
TICK = 7
SEEDS = range(40)  # enough that a tie left to the draw shows both orders


def _fighter(entity_id: int, readiness: float):
    kind, faction, archetype = (("human", "town_council", "adventurer_hero") if entity_id == FIRST else ("goblin", "goblin_warband", "goblin_raider"))
    return make_entity(entity_id, kind=kind, pos=(float(entity_id - 1), 0.0), atk=5, attack_range=1, hp=500, max_hp=500, readiness=readiness,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _run_to_the_landing(bars: dict, starters: tuple) -> AuthoritativeState:
    """The state at the last tick of the swings that ``starters`` began at ``TICK``, every tick applied."""
    state = make_state(entities=[_fighter(i, bar) for i, bar in bars.items()], tick=TICK, world_time=1200)
    started = {i: CombatActions.execute_attack(state.entities[i], {"target_id": FIRST + SECOND - i}, TICK, None, state)[i] for i in starters}
    until = min(update.action.set_record.until_tick for update in started.values())
    state = ApplyPath.apply_generation(state, StateUpdate(entity_updates=started))
    while state.tick < until:
        state = ApplyPath.apply_generation(state, StateUpdate())
    return state


def _orders(state: AuthoritativeState, actors: list) -> set:
    return {tuple(eid for eid, _ in blows_by_readiness(actors, state.entities, 100.0, state.tick, seed)) for seed in SEEDS}


@pytest.mark.parametrize("bars, order", [({FIRST: 104.0, SECOND: 101.0}, (FIRST, SECOND)), ({FIRST: 101.0, SECOND: 104.0}, (SECOND, FIRST))])
def test_of_two_landings_the_one_with_more_left_over_goes_first(bars: dict, order: tuple) -> None:
    state = _run_to_the_landing(bars, (FIRST, SECOND))
    assert _orders(state, [(FIRST, None), (SECOND, None)]) == {order}


@pytest.mark.parametrize("starter_bar, order", [(104.0, (SECOND, FIRST)), (100.5, (FIRST, SECOND))])
def test_a_landing_and_a_start_go_by_what_is_left_over(starter_bar: float, order: tuple) -> None:
    state = _run_to_the_landing({FIRST: 102.0, SECOND: starter_bar}, (FIRST,))
    start = EntityUpdate(entity_id=SECOND, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": FIRST}))
    assert _orders(state, [(FIRST, None), (SECOND, start)]) == {order}
