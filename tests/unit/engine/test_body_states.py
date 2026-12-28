"""A badly hurt body holds the state "injured": entered and left where health is committed, paid for in step time, shown and reported
(TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS)."""
from __future__ import annotations

import ast
import pickle
from dataclasses import replace
from pathlib import Path

import pytest

from src.api.presenters.state_presenter import StatePresenter
from src.content.body_states import BodyStateRow, body_state_rows, settled_effects, with_body_states
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, StatusEffectState, TaskComponent
from src.core.updates import AttributeUpdate, CombatUpdate, EntityUpdate, IdentityUpdate, StateUpdate
from src.engine import body_states as engine_body_states
from src.engine.apply import ApplyPath
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.movement import MovementSystem
from src.engine.starvation import hp_loss_period
from src.observability.event_extractor import EventExtractor
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import compile_world, run_scenario
from tests.named_run_dirs import remove_restored_run_dirs  # noqa: F401
from tests.unit.engine.checkpoint_helpers import current_schema, write_checkpoint

pytestmark = [pytest.mark.domain("substrate"), pytest.mark.usefixtures("remove_restored_run_dirs")]

BODY, OTHER = 1, 2
INJURED = StatusEffectState(kind="injured", source="health_share")
FROZEN = StatusEffectState(kind="frozen", source="test")
ROW = 10
GOAL = (60.0, float(ROW))


def _body(hp: int, max_hp: int = 100, *, effects: tuple = (), body_id: int = BODY, hunger: float = 0.0):
    body = make_entity(body_id, kind="goblin", pos=(float(body_id), 0.0), hp=hp, max_hp=max_hp, hunger=hunger)
    return replace(body, combat=replace(body.combat, status_effects=effects))


def _kinds(body) -> list:
    return [effect.kind for effect in body.combat.status_effects]


def _events(before, after, update=None) -> list:
    events = EventExtractor.extract(before, after, update or StateUpdate())
    return [(e.event_type, e.entity_id, e.payload["state"]) for e in events if e.event_type.startswith("body_state_")]


def _hit(hp_delta: int) -> StateUpdate:
    return StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, combat=CombatUpdate(hp_delta=hp_delta))})


@pytest.mark.parametrize("hp, held, expected", [(70, False, False), (69, False, True), (75, False, False), (75, True, True),
                                                (79, True, True), (80, True, False), (100, True, False), (1, True, True)])
def test_the_rule_enters_below_70_and_leaves_at_80(hp, held, expected):
    effects = (INJURED,) if held else ()
    body = _body(hp, effects=effects)
    after = settled_effects(True, effects, lambda name: getattr(body, name), body_state_rows())
    assert [e.kind for e in after] == (["injured"] if expected else [])


def test_the_state_is_held_once_and_a_dead_body_holds_none():
    body = _body(30, effects=(FROZEN,))
    once = with_body_states(body)
    assert _kinds(once) == ["frozen", "injured"] and with_body_states(once) is once
    assert settled_effects(False, once.combat.status_effects, lambda name: getattr(once, name), body_state_rows()) == (FROZEN,)
    assert _kinds(with_body_states(_body(0))) == ["injured"]  # alive is the body's own word, not its hp
    dead = _body(30)
    dead = replace(dead, combat=replace(dead.combat, alive=False))
    assert with_body_states(dead) is dead


def test_a_body_that_starts_the_world_hurt_holds_the_state_and_an_unhurt_one_does_not():
    assert _kinds(with_body_states(_body(69))) == ["injured"]
    unhurt = _body(100)
    assert with_body_states(unhurt) is unhurt


def test_a_blow_enters_once_and_death_leaves():
    before = make_state(entities=(_body(100),))
    hurt = ApplyPath.apply_generation(before, _hit(-35))
    assert _kinds(hurt.entities[BODY]) == ["injured"] and type(hurt.entities[BODY].combat.status_effects) is tuple
    assert _events(before, hurt, _hit(-35)) == [("body_state_entered", BODY, "injured")]

    again = ApplyPath.apply_generation(hurt, _hit(-1))
    assert _kinds(again.entities[BODY]) == ["injured"] and _events(hurt, again, _hit(-1)) == []

    dead = ApplyPath.apply_generation(again, _hit(-100))
    assert not dead.entities[BODY].combat.alive and _kinds(dead.entities[BODY]) == []
    assert _events(again, dead, _hit(-100)) == [("body_state_left", BODY, "injured")]


def test_a_passive_heal_leaves_on_a_tick_where_only_another_body_has_an_update():
    # max_hp 9600 heals 1 hp a tick (natural_healing: 9600 ticks to whole)
    before = make_state(entities=(_body(7679, 9600, effects=(INJURED,)), _body(100, body_id=OTHER)))
    update = StateUpdate(entity_updates={OTHER: EntityUpdate(entity_id=OTHER, combat=CombatUpdate(hp_delta=-1))})

    after = ApplyPath.apply_generation(before, update)

    assert after.entities[BODY].combat.hp == 7680 and _kinds(after.entities[BODY]) == []
    assert _events(before, after, update) == [("body_state_left", BODY, "injured")]


def test_the_starving_drain_enters():
    before = make_state(entities=(_body(70, hunger=100.0),), tick=hp_loss_period(100) - BODY - 1)

    after = ApplyPath.apply_passive(before)

    assert after.entities[BODY].combat.hp == 69 and _kinds(after.entities[BODY]) == ["injured"]
    assert _events(before, after) == [("body_state_entered", BODY, "injured")]


def test_a_max_health_change_enters():
    before = make_state(entities=(_body(60, 60),))
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, attributes=AttributeUpdate(vitality_delta=1))})

    after = ApplyPath.apply_generation(before, update)

    assert after.entities[BODY].combat.max_hp > 86, "the scene needs the recompute to raise max_hp"
    assert _kinds(after.entities[BODY]) == ["injured"]


@pytest.mark.parametrize("percent, leaves", [(79, True), (30, False)], ids=["rise_carries_over", "rise_falls_short"])
def test_a_level_up_adds_only_its_rise_and_the_state_follows_the_new_share(percent, leaves):
    derived = ApplyPath._apply_entity_update(_body(100), EntityUpdate(entity_id=BODY, attributes=AttributeUpdate())).combat.max_hp
    before = make_state(entities=(_body(derived * percent // 100, derived, effects=(INJURED,)),))
    level = before.entities[BODY].identity.evolution_level + 1
    update = StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, identity=IdentityUpdate(evolution_level_set=level),
                                                            attributes=AttributeUpdate(vitality_delta=20))})

    after = ApplyPath.apply_generation(before, update)

    rise = after.entities[BODY].combat.max_hp - derived
    control = ApplyPath.apply_generation(before, StateUpdate(entity_updates={BODY: EntityUpdate(entity_id=BODY, attributes=AttributeUpdate(vitality_delta=20))}))
    assert rise > 0 and after.entities[BODY].combat.hp == control.entities[BODY].combat.hp + rise
    assert _kinds(after.entities[BODY]) == ([] if leaves else ["injured"])
    assert _events(before, after, update) == ([("body_state_left", BODY, "injured")] if leaves else [])


def test_step_cost_names_no_state_and_takes_the_slowest_pace(monkeypatch):
    assert engine_body_states.step_cost(_body(30), 0.5) == 0.5
    assert engine_body_states.step_cost(_body(30, effects=(FROZEN,)), 0.5) == 0.5
    injured = _body(30, effects=(INJURED,))
    assert engine_body_states.step_cost(injured, 0.5) == engine_body_states.step_cost(injured, 1.0) == 1.4
    assert engine_body_states.step_cost(injured, 4.0) == pytest.approx(5.6)
    rows = (*body_state_rows(), BodyStateRow("slower", "health_share", "below", 0.5, 0.5, 2.0))
    monkeypatch.setattr(engine_body_states, "body_state_rows", lambda: rows)
    both = _body(30, effects=(INJURED, StatusEffectState(kind="slower")))
    assert engine_body_states.step_cost(both, 1.0) == 2.0


def _step_ticks(terrain_id: str, effects: tuple, steps: int = 10) -> list:
    """The ticks on which a walker along a row of ``terrain_id`` takes its first ``steps`` steps."""
    entity = (V2EntityBuilder(BODY).kind("HERO").location(0.0, float(ROW)).identity(faction=Faction.HERO_GUILD)
              .combat(hp=100, max_hp=100, atk=10, def_stat=5, alive=True, readiness=100.0)
              .navigation(movement_mode=MovementMode.WANDER, target=GOAL).lifecycle(active=True).build())
    entity = replace(entity, combat=replace(entity.combat, status_effects=effects))
    terrain = {(x, ROW): terrain_id for x in range(0, 70)}
    stepped: list = []
    for tick in range(100):
        state = AuthoritativeState(tick=tick, seed=1, entities={BODY: entity}, terrain=terrain)
        update = MovementSystem.resolve_move(state, entity, GOAL, MovementMode.WANDER)[BODY]
        if update.new_position is not None and tuple(update.new_position) != tuple(entity.navigation.position):
            stepped.append(tick)
            nav = replace(entity.navigation, position=tuple(update.new_position), step_ready_tick=update.navigation.step_ready_tick_set)
            entity = replace(entity, navigation=nav)
        if len(stepped) == steps:
            break
    return stepped


@pytest.mark.parametrize("terrain_id", ["plain", "road"])
def test_ten_tiles_take_ten_ticks_healthy_and_fourteen_injured(terrain_id):
    assert _step_ticks(terrain_id, ()) == list(range(10))
    injured = _step_ticks(terrain_id, (INJURED,))
    assert len(injured) == 10 and injured[-1] + 1 == 14


def test_the_entity_views_show_the_condition():
    body = _body(30, effects=(INJURED,))
    for shape in (StatePresenter.present_entity, StatePresenter.present_entity_summary, StatePresenter.present_entity_slim):
        assert shape(body)["conditions"] == ["injured"]
        assert shape(_body(100))["conditions"] == []


def test_only_the_rule_builds_a_status_effect():
    builders = set()
    for path in Path("src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", getattr(node.func, "attr", None))
                if name in {"StatusEffectState", "StatusEffectUpdate"}:
                    builders.add(path.as_posix())
    assert builders == {"src/content/body_states.py"}


def test_a_checkpoint_saved_before_body_states_existed_loads_unchanged(tmp_path):
    """The change adds no field to a record, so an old save has today's schema. Its hurt body holds nothing until its health next moves."""
    from src.engine.scenario_checkpoint import ScenarioCheckpointer
    from src.scenarios.schema import SimulationScenarioDefinition

    spec = SimulationScenarioDefinition(id="restore_body_states", world_composition="frontier_living_world", perspective="hero_guild_perspective")
    saved = make_state(entities=(_body(30),), tick=7, seed=7)
    path = write_checkpoint(tmp_path / "ckpt.bin", pickle.dumps(saved), spec.id, current_schema(saved))

    restored = ScenarioCheckpointer.restore(path, spec)
    try:
        assert _kinds(restored._kernel.state.entities[BODY]) == []
        assert CanonicalStateHasher.get_hash(restored._kernel.state) == CanonicalStateHasher.get_hash(saved)
    finally:
        restored.abort()


def test_an_unhurt_world_hashes_the_same_with_and_without_the_state_rows(monkeypatch):
    compiled = compile_world("frontier_living_world")
    assert all(with_body_states(entity) is entity for entity in compiled.entities.values())

    walker = replace(_body(100), navigation=replace(_body(100).navigation, target=GOAL, movement_mode=MovementMode.WANDER),
                     task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": GOAL}))

    def final_hash() -> str:
        return run_scenario(make_state(entities=(walker,), tick=1, seed=42), ticks=10, observe=lambda state: None).final_hash

    with_rows = final_hash()
    monkeypatch.setattr(engine_body_states, "body_state_rows", lambda: ())
    assert final_hash() == with_rows
