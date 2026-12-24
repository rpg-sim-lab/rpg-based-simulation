"""Health lost to several causes on ONE tick: the body that reaches 0 is dead on that tick, once, by the loss that took its last health (ch01 section 4; divergence 2.291).

The land (or a hit) leaves the body 1 HP and says "alive"; hunger then takes that last point in the same generation. The body used to stand at 0 HP, alive, with no cause recorded."""
from __future__ import annotations

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, RegionState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.pipeline import AuthoritativeApplyPipeline
from src.engine.starvation import hp_loss
from src.engine.world_dynamics import WorldDynamicsSystem
from src.observability.hard_law_monitor import HardLawMonitor
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from src.systems.world_systems.generator import EntityGenerator

BODY, HITTER, MAX_HP = 1, 9, 100
LEVEL = 12.0  # 1 HP of a 100-HP body on every tick
HUNGER_TICK = next(t for t in range(2, 400) if hp_loss(100.0, MAX_HP, t, BODY, 1))  # the tick the apply step moves TO


def _world(hp: int, level: float, hunger: float, sleep_debt: float) -> AuthoritativeState:
    body = (V2EntityBuilder(BODY).kind("human").location(5.0, 5.0).identity(properties={"faction_id": "town_council"})
            .combat(hp=hp, max_hp=MAX_HP).biological(hunger=hunger, sleep_debt=sleep_debt).build())
    region = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=level, hazard_kind="NATURAL_TERRAIN")
    return AuthoritativeState(tick=HUNGER_TICK - 1, seed=42, entities={BODY: body}, regions={"deep": region})


def _step(state: AuthoritativeState, hit: int = 0) -> AuthoritativeState:
    """One generation. A hit exists only as the result of the combat phases, so a step that carries one starts after them (world dynamics, lifecycle, apply)."""
    if not hit:
        refined = AuthoritativeApplyPipeline.refine(state, StateUpdate())
    else:
        blow = CombatUpdate(hp_delta=-hit, alive_set=True, outcome_kind="SURVIVE", attacker_id=HITTER, damage_taken=hit)
        raw = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, combat=blow)})
        refined = LifecycleSystem.resolve_lifecycle(state, WorldDynamicsSystem.resolve_dynamics(state, raw, EntityGenerator(42)))
    return ApplyPath.apply_generation(state, refined, next_tick=state.tick + 1)


def _zero_hp_alive(state: AuthoritativeState) -> list:
    monitor_dirty = type("Dirty", (), {"all_dirty_entities": {BODY}})()
    return [v for v in HardLawMonitor.check_entities(state, monitor_dirty) if v.law_id == "LAW-ZERO-HP-NOT-ALIVE"]


# hp, land level, hit, sleep debt -> every case loses its last point to hunger
@pytest.mark.parametrize("hp, level, hit, sleep_debt", [
    pytest.param(1, 0.0, 0, 0.0, id="hunger-alone-control"),
    pytest.param(2, LEVEL, 0, 0.0, id="land-then-hunger"),
    pytest.param(4, 0.0, 3, 0.0, id="survived-hit-then-hunger"),
    pytest.param(5, LEVEL, 3, 0.0, id="survived-hit-then-land-then-hunger"),
    pytest.param(2, LEVEL, 0, 100.0, id="land-then-hunger-while-sleepless"),
])
def test_the_last_point_lost_to_hunger_is_one_starvation_death(hp, level, hit, sleep_debt):
    state = _step(_world(hp, level, 100.0, sleep_debt), hit)
    body = state.entities[BODY]
    assert (body.combat.hp, body.combat.alive) == (0, False)
    assert _zero_hp_alive(state) == []
    records = []
    for _ in range(5):
        state = _step(state)
        records.append(state.entities[BODY].lifecycle.death_record)
    assert records[0].cause.value == "STARVATION"
    assert records == [records[0]] * 5, "one death, never rewritten"
    assert not state.entities[BODY].lifecycle.active


def test_sleeplessness_takes_no_health_so_the_land_leaves_the_body_alive():
    body = _step(_world(2, LEVEL, 0.0, 100.0)).entities[BODY]
    assert (body.combat.hp, body.combat.alive, body.lifecycle.passive_death_cause) == (1, True, None)


def test_the_land_that_takes_the_last_point_itself_stays_the_cause():
    state = _step(_step(_world(1, LEVEL, 100.0, 0.0)))
    assert state.entities[BODY].lifecycle.death_record.cause.value == "HAZARD"


def test_one_point_more_and_the_body_lives():
    body = _step(_world(3, LEVEL, 100.0, 0.0)).entities[BODY]
    assert (body.combat.hp, body.combat.alive, body.lifecycle.passive_death_cause) == (1, True, None)
