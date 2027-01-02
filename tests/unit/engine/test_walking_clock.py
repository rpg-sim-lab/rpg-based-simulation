"""Kind, ground, load and wounds give one number, the ticks for a tile (TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS)."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.items import ItemRegistry
from src.core.movement_modes import Gait, MovementMode
from src.core.state import AuthoritativeState, EquipSlot, ItemStack, StatusEffectState
from src.core.updates import StateUpdate
from src.engine import walking_clock
from src.engine.apply import ApplyPath
from src.engine.movement import MovementSystem
from src.engine.starvation import STARVATION, recovery_scale
from tests.helpers.entities import make_entity

pytestmark = pytest.mark.domain("substrate")

INJURED = StatusEffectState(kind="injured", source="health_share")


def _body(kind: str, *, strength: int = 5, effects: tuple = (), items: tuple = (), slots: dict = None):
    body = make_entity(1, kind=kind, strength=strength, items=list(items))
    body = replace(body, combat=replace(body.combat, status_effects=effects))
    if slots:
        body = replace(body, equipment=replace(body.equipment, slots=dict(slots)))
    return body


@pytest.mark.parametrize("kind, ticks", [("wolf", 1.0), ("human", 1.25), ("orc", 1.5), ("troll", 1.75), ("slime", 2.0), ("hero", 1.0)])
def test_a_plain_tile_takes_the_kinds_ticks_and_a_body_of_no_species_one(kind, ticks):
    assert walking_clock.own_pace(_body(kind)) == walking_clock.step_ticks(_body(kind), 1.0) == ticks


@pytest.mark.parametrize("kind, ticks", [("human", 1.25), ("wolf", 1.0), ("orc", 1.5)])
def test_another_body_is_seen_at_its_kinds_pace(kind, ticks):
    assert walking_clock.seen_pace(_body(kind)) == walking_clock.own_pace(_body(kind)) == ticks


def test_neither_wounds_nor_a_load_show_in_the_seen_pace(monkeypatch):
    hurt = _body("human", effects=(INJURED,))
    monkeypatch.setattr(walking_clock, "carried_weight", lambda entity: walking_clock.carry_capacity(entity))
    assert walking_clock.seen_pace(hurt) == 1.25
    assert walking_clock.own_pace(hurt) == pytest.approx(1.25 * 1.4 * 1.4)  # load, then wounds


def test_the_part_of_a_tick_a_road_saves_counts_for_a_slow_kind():
    assert walking_clock.step_ticks(_body("troll"), 0.5) == 0.875
    assert walking_clock.step_ticks(_body("hero"), 0.5) == 0.5


def test_a_hurt_body_is_slowed_after_the_one_tick_floor():
    hurt = _body("human", effects=(INJURED,))
    assert walking_clock.step_ticks(hurt, 0.5) == pytest.approx(1.4)
    assert walking_clock.step_ticks(hurt, 1.0) == pytest.approx(1.75)


@pytest.mark.parametrize("share, factor", [(0.22, 1.0), (0.25, 1.0), (0.625, 1.2), (1.0, 1.4), (1.5, 1.4)])
def test_a_load_is_free_up_to_a_quarter_then_evenly_slower(monkeypatch, share, factor):
    body = _body("human")
    monkeypatch.setattr(walking_clock, "carried_weight", lambda entity: share * walking_clock.carry_capacity(body))
    assert walking_clock.load_factor(body) == pytest.approx(factor)


@pytest.mark.parametrize("kind, strength, capacity", [("human", 5, 50.0), ("human", 15, 80.0), ("goblin", 5, 35.0), ("troll", 5, 80.0), ("human", 3, 50.0)])
def test_capacity_grows_with_strength_and_body_size(kind, strength, capacity):
    assert walking_clock.carry_capacity(_body(kind, strength=strength)) == pytest.approx(capacity)


@pytest.mark.parametrize("items", [(ItemStack("leather_armor", 1),), ()], ids=["in_the_bag", "no_bag"])
def test_a_worn_armour_weighs_once(items):
    body = _body("human", items=items, slots={EquipSlot.TORSO: "leather_armor"})
    assert walking_clock.carried_weight(body) == ItemRegistry.get("leather_armor").weight


def test_a_loaded_body_takes_longer_by_the_factor_after_the_one_tick_floor(monkeypatch):
    body = _body("human")
    monkeypatch.setattr(walking_clock, "carried_weight", lambda entity: walking_clock.carry_capacity(body))
    assert walking_clock.step_ticks(body, 1.0) == pytest.approx(1.25 * 1.4)
    assert walking_clock.step_ticks(body, 0.5) == pytest.approx(1.4)


def _steps(kind: str, count: int) -> list:
    """The ticks on which a body of ``kind`` takes its first ``count`` steps along a plain row."""
    goal = (60.0, 10.0)
    entity = (V2EntityBuilder(1).kind(kind).location(0.0, 10.0).combat(hp=100, max_hp=100, atk=10, def_stat=5, alive=True, readiness=100.0)
              .navigation(movement_mode=MovementMode.WANDER, target=goal).lifecycle(active=True).build())
    terrain = {(x, 10): "plain" for x in range(0, 70)}
    stepped: list = []
    for tick in range(60):
        state = AuthoritativeState(tick=tick, seed=1, entities={1: entity}, terrain=terrain)
        update = MovementSystem.resolve_move(state, entity, goal, MovementMode.WANDER)[1]
        if update.new_position is not None and tuple(update.new_position) != tuple(entity.navigation.position):
            stepped.append(tick)
            entity = replace(entity, navigation=replace(entity.navigation, position=tuple(update.new_position), step_ready_tick=update.navigation.step_ready_tick_set))
        if len(stepped) == count:
            break
    return stepped


@pytest.mark.parametrize("kind, ticks", [("human", 1.0), ("orc", 1.2), ("troll", 1.4), ("wolf", 1.0), ("dragonkin", 1.0)])
def test_a_running_tile_takes_a_fifth_less_and_never_under_one_tick(kind, ticks):
    assert walking_clock.step_ticks(_body(kind), 1.0, Gait.RUN) == pytest.approx(ticks)


def test_a_full_load_slows_a_running_tile_as_it_slows_a_walked_one(monkeypatch):
    body = _body("human")
    monkeypatch.setattr(walking_clock, "carried_weight", lambda entity: walking_clock.carry_capacity(body))
    assert walking_clock.step_ticks(body, 1.0, Gait.RUN) == pytest.approx(1.4)


def test_a_gait_gives_its_time_and_its_price_together_and_the_wolf_row_names_its_own_factor():
    assert walking_clock.gait_terms(_body("human"), Gait.WALK) == (1.0, 1.0)
    assert walking_clock.gait_terms(_body("human"), Gait.RUN) == (0.8, 6.0)
    assert walking_clock.gait_terms(_body("wolf"), Gait.RUN) == (1.0, 6.0)


def test_walking_never_tires_a_body_that_is_weak_from_hunger():
    """A tile every tick for 100 ticks, the slowest a weak body wins stamina back: the stamina does not fall."""
    body = V2EntityBuilder(1).kind("wolf").location(0.0, 10.0).navigation(movement_mode=MovementMode.WANDER, target=(200.0, 10.0)).lifecycle(active=True).build()
    body = replace(body, biological=replace(body.biological, hunger=STARVATION.weakened_line), stamina=replace(body.stamina, current=50.0),
                   combat=replace(body.combat, readiness=100.0))  # rested: with a bar short of full a step is paid for and nothing comes back
    assert recovery_scale(body.biological.hunger) < 1.0
    state = AuthoritativeState(tick=1, seed=1, entities={1: body}, terrain={(x, 10): "plain" for x in range(0, 210)})
    for tick in range(1, 101):
        state = replace(state, tick=tick)
        update = MovementSystem.resolve_move(state, state.entities[1], (200.0, 10.0), MovementMode.WANDER)
        state = ApplyPath.apply_generation(state, StateUpdate(entity_updates=update))
    assert state.entities[1].navigation.position[0] >= 90
    assert state.entities[1].stamina.current >= 50.0


def test_the_unused_part_of_a_tick_is_kept():
    assert _steps("human", 9)[-1] == 10
    assert _steps("wolf", 9) == list(range(9))
