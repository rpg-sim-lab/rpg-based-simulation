"""A step the occupancy phase refuses costs no time and no stamina (real movement and occupancy phases, two kinds)."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate, NavigationUpdate, StaminaUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline_phases.movement import MovementPhase
from src.engine.pipeline_phases.occupancy import OccupancyPhase

TICK = 10


def _body(entity_id: int, pos: tuple, species: str, **navigation) -> EntityState:
    entity = (V2EntityBuilder(entity_id).kind(species).location(float(pos[0]), float(pos[1]))
              .combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())
    return replace(entity, navigation=replace(entity.navigation, **navigation))


def _state(*bodies: EntityState) -> AuthoritativeState:
    return AuthoritativeState(tick=TICK, seed=1, entities={b.id: b for b in bodies})


def _walk(state: AuthoritativeState, target: tuple, *ids: int) -> StateUpdate:
    updates = {e_id: EntityUpdate(entity_id=e_id, navigation=NavigationUpdate(target_set=(float(target[0]), float(target[1])))) for e_id in ids}
    return MovementPhase.route_movement_intent(state, StateUpdate(entity_updates=updates))


def _refused_walk(stepper: EntityState, extra: StaminaUpdate | None = None):
    """Route one body's step east, then put a body that stays on that tile before the occupancy phase, so the step is refused."""
    holder = _body(99, (2, 1), "wolf")
    routed = _walk(_state(stepper), (4, 0), stepper.id)
    update = routed.entity_updates[stepper.id]
    assert update.new_position is not None
    if extra is not None:
        update = update.merge(EntityUpdate(entity_id=stepper.id, stamina_update=extra))
    tile = update.new_position
    holder = replace(holder, navigation=replace(holder.navigation, position=tile))
    state = _state(stepper, holder)
    refined = OccupancyPhase.resolve(state, replace(routed, entity_updates={stepper.id: update}))
    return state, refined.entity_updates[stepper.id]


@pytest.mark.parametrize("species", ["human", "troll"])
def test_a_refused_step_leaves_the_body_as_it_was_and_one_wait_longer(species):
    stepper = _body(1, (0, 0), species, wait_count=3, oscillation_count=2, last_position=(0.0, 5.0), step_ready_tick=TICK - 0.5)
    state, refused = _refused_walk(stepper)

    after = ApplyPath._apply_entity_update(state.entities[1], refused)

    assert refused.navigation.failure_reason == ReasonCode.OCCUPANCY_CONFLICT.value
    assert after.stamina.current == state.entities[1].stamina.current
    assert after.navigation.position == (0.0, 0.0)
    assert after.navigation.step_ready_tick == TICK - 0.5
    assert after.navigation.last_moved_tick is None
    assert after.navigation.moved_recently is False
    assert after.navigation.region_id == state.entities[1].navigation.region_id
    assert after.navigation.last_position == (0.0, 5.0)
    assert after.navigation.oscillation_count == 2
    assert after.navigation.wait_count == 4


def test_a_blows_stamina_on_the_same_update_stays_paid():
    stepper = _body(1, (0, 0), "human")
    state, refused = _refused_walk(stepper, extra=StaminaUpdate(current_delta=-12.0))

    assert refused.stamina_update.current_delta == -12.0


def test_two_updates_of_one_body_in_a_tick_keep_the_steps_charge():
    step = EntityUpdate(entity_id=1, navigation=NavigationUpdate(step_stamina_paid=3.0), stamina_update=StaminaUpdate(current_delta=-3.0))
    later = EntityUpdate(entity_id=1, navigation=NavigationUpdate(failure_reason_clear=True), stamina_update=StaminaUpdate(current_delta=-12.0))

    for merged in (step.merge(later), later.merge(step)):
        assert merged.navigation.step_stamina_paid == 3.0
        assert merged.stamina_update.current_delta == -15.0


def test_a_refused_push_aside_gives_no_stamina_back():
    pushed = _body(2, (1, 0), "troll", wait_count=2)
    holder = _body(99, (1, 1), "wolf")
    state = _state(pushed, holder)
    push = EntityUpdate(entity_id=2, new_position=(1.0, 1.0), moved_this_tick=True,
                        navigation=NavigationUpdate(moved_recently_set=True, last_moved_tick_set=TICK, failure_reason_clear=True, step_ready_tick_set=TICK + 1.75))

    refused = OccupancyPhase.resolve(state, StateUpdate(entity_updates={2: push})).entity_updates[2]
    after = ApplyPath._apply_entity_update(pushed, refused)

    assert refused.stamina_update is None
    assert after.navigation.step_ready_tick == 0.0
    assert after.navigation.last_moved_tick is None
    assert after.navigation.wait_count == 2
