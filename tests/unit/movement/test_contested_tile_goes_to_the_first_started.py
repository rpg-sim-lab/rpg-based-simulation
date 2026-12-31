"""A tile wanted by two goes to the one who started towards it first, then to the lower id (real movement and occupancy phases, two kinds, ids both ways round)."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate, NavigationUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases.movement import MovementPhase
from src.engine.pipeline_phases.occupancy import OccupancyPhase

TICK = 10
BOTH_WAYS = pytest.mark.parametrize(("first_id", "second_id"), [(1, 2), (2, 1)])


def _body(entity_id: int, x: int, species: str, **navigation: object) -> EntityState:
    entity = (V2EntityBuilder(entity_id).kind(species).location(float(x), 0.0)
              .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    return replace(entity, navigation=replace(entity.navigation, **navigation))


def _state(tick: int, *bodies: EntityState) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=1, entities={b.id: b for b in sorted(bodies, key=lambda b: b.id)})


def _walk(state: AuthoritativeState, target: int) -> StateUpdate:
    updates = {e_id: EntityUpdate(entity_id=e_id, navigation=NavigationUpdate(target_set=(float(target), 0.0))) for e_id in state.entities}
    return MovementPhase.route_movement_intent(state, StateUpdate(entity_updates=updates))


def _routed_winner(first: EntityState, second: EntityState) -> int:
    """Both walk at tile 1 from either side; the id of the one that gets it. The update keeps the key order it came with."""
    state = _state(TICK, first, second)
    routed = _walk(state, 1)
    assert list(routed.entity_updates) == list(state.entities)
    winners = [e_id for e_id, u in routed.entity_updates.items() if u.new_position == (1.0, 0.0)]
    assert len(winners) == 1
    return winners[0]


def _claim_winner(tick: int, first: EntityState, second: EntityState) -> int:
    """Both claims reach the occupancy phase; the id of the one that keeps tile 1."""
    claims = {b.id: EntityUpdate(entity_id=b.id, new_position=(1.0, 0.0), moved_this_tick=True) for b in (first, second)}
    refined = OccupancyPhase.resolve(_state(tick, first, second), StateUpdate(entity_updates=claims))
    winners = [e_id for e_id, u in refined.entity_updates.items() if u.new_position is not None]
    assert len(winners) == 1
    return winners[0]


@BOTH_WAYS
def test_the_earlier_carried_clock_wins_the_leftover_claim(first_id: int, second_id: int) -> None:
    first = _body(first_id, 0, "human", step_ready_tick=4.25)
    second = _body(second_id, 2, "wolf", step_ready_tick=4.75)
    assert _claim_winner(5, first, second) == first_id


@BOTH_WAYS
def test_one_that_has_waited_beats_a_newcomer(first_id: int, second_id: int) -> None:
    waited = _body(first_id, 0, "troll", wait_count=3)
    newcomer = _body(second_id, 2, "wolf")
    assert _routed_winner(waited, newcomer) == first_id
    assert _claim_winner(TICK, waited, newcomer) == first_id


@BOTH_WAYS
def test_an_old_count_is_worth_no_more_than_the_cap_and_the_clock_decides(first_id: int, second_id: int) -> None:
    waited_six = _body(first_id, 0, "human", wait_count=6, step_ready_tick=TICK - 0.75)
    old_count = _body(second_id, 2, "wolf", wait_count=500, step_ready_tick=TICK - 0.25)
    assert _routed_winner(waited_six, old_count) == first_id
    assert _claim_winner(TICK, waited_six, old_count) == first_id


@pytest.mark.parametrize(("first_id", "second_id"), [(1, 2), (2, 1)])
def test_an_equal_start_goes_to_the_lower_id(first_id: int, second_id: int) -> None:
    first = _body(first_id, 0, "human")
    second = _body(second_id, 2, "wolf")
    assert _routed_winner(first, second) == 1
    assert _claim_winner(TICK, first, second) == 1


@BOTH_WAYS
def test_a_column_of_two_moves_on_when_the_follower_started_first(first_id: int, second_id: int) -> None:
    follower = _body(first_id, 0, "wolf", step_ready_tick=TICK - 0.75)
    leader = _body(second_id, 1, "wolf", step_ready_tick=TICK - 0.25)
    bodies = {b.id: b for b in (follower, leader)}

    for tick in range(TICK, TICK + 4):
        routed = _walk(_state(tick, *bodies.values()), 8)
        refined = OccupancyPhase.resolve(_state(tick, *bodies.values()), routed)
        assert all(refined.entity_updates[e_id].new_position is not None for e_id in bodies)
        bodies = {e_id: ApplyPath._apply_entity_update(b, refined.entity_updates[e_id]) for e_id, b in bodies.items()}

    assert bodies[second_id].navigation.position == (5.0, 0.0)
    behind = bodies[first_id].navigation.position
    assert max(abs(5.0 - behind[0]), abs(behind[1])) <= 2.0, behind  # it kept up with the leader
