"""A tick's losses settle before its heals: losses that reach a body's health end it at 0 HP, whatever heals share the tick (Bible ch01, Death Attribution)."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, Tuple

import pytest

from src.core.builder import V2EntityBuilder
from src.core.health_rule import losses_of, settle_health
from src.core.state import AuthoritativeState, RegionState
from src.core.update_models.combat import CombatUpdate
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.killed_this_tick import apply_mid_tick
from src.engine.natural_healing import hp_gain
from src.engine.pipeline_phases.hardening import NearDeathHardeningPhase
from src.engine.starvation import hp_loss
from src.engine.world_dynamics import WorldDynamicsSystem
from src.systems.lifecycle_systems.lifecycle import LifecycleSystem
from src.systems.world_systems.generator import EntityGenerator

BODY, HITTER, MAX_HP = 1, 9, 100
ONE_HP_LAND = 12.0  # 1 HP of a 100-HP body on every tick
HUNGRY = 100.0
HUNGER_TICK = next(t for t in range(2, 400) if hp_loss(HUNGRY, MAX_HP, t, BODY, 1))  # the tick the apply step moves TO

# Each heal that can share a tick with a loss, as the update its writer stages. The town heal is staged before the land, the others after it.
HEALS: Dict[str, EntityUpdate] = {
    "town": EntityUpdate(BODY, combat=CombatUpdate(hp_delta=1)),
    "bed": EntityUpdate(BODY, combat=CombatUpdate(hp_delta=5)),
    "vitality": EntityUpdate(BODY, combat=CombatUpdate(max_hp_delta=10, hp_delta=10)),
    "level_up": EntityUpdate(BODY, combat=CombatUpdate(hp_delta=12), identity=IdentityUpdate(evolution_level_set=2)),
}
# cause -> (the health its losses take, hit, land level, hunger)
LOSSES: Dict[str, Tuple[int, int, float, float]] = {
    "COMBAT": (3, 3, 0.0, 0.0),
    "HAZARD": (1, 0, ONE_HP_LAND, 0.0),
    "STARVATION": (1, 0, 0.0, HUNGRY),
    "STARVATION after the land": (2, 0, ONE_HP_LAND, HUNGRY),
    "STARVATION after a hit and the land": (5, 3, ONE_HP_LAND, HUNGRY),
}


def _body(hp: int, hunger: float = 0.0, alive: bool = True):
    return (V2EntityBuilder(BODY).kind("human").location(5.0, 5.0).identity(properties={"faction_id": "town_council"})
            .combat(hp=hp, max_hp=MAX_HP, alive=alive).biological(hunger=hunger).build())


def _state(hp: int, level: float = 0.0, hunger: float = 0.0) -> AuthoritativeState:
    land = RegionState(id="deep", name="Deep", bounds=(0, 0, 10, 10), hazard_level=level, hazard_kind="NATURAL_TERRAIN")
    return AuthoritativeState(tick=HUNGER_TICK - 1, seed=42, entities={BODY: _body(hp, hunger)}, regions={land.id: land})


def _hit(hp: int, damage: int) -> CombatUpdate:
    killed = damage >= hp
    return CombatUpdate(damage_taken=damage, hp_delta=-damage, attacker_id=HITTER, hit_tick_set=HUNGER_TICK - 1, hit_damage_set=damage, alive_set=not killed,
                        outcome_kind="KILL" if killed else "SURVIVE", is_lethal=True)


def _tick(state: AuthoritativeState, hit: int, heal: str) -> AuthoritativeState:
    """The end of one tick in pipeline order: the hit, the town heal, the land, the other heals, the lifecycle, the apply step."""
    staged = EntityUpdate(BODY, combat=_hit(state.entities[BODY].combat.hp, hit)) if hit else EntityUpdate(BODY)
    if heal == "town":
        staged = staged.merge(HEALS[heal])
    refined = WorldDynamicsSystem.resolve_dynamics(state, StateUpdate(entity_updates={BODY: staged}), EntityGenerator(42))
    if heal != "town":
        updates = dict(refined.entity_updates)
        updates[BODY] = updates[BODY].merge(HEALS[heal])
        refined = refined.replace(entity_updates=updates)
    return ApplyPath.apply_generation(state, LifecycleSystem.resolve_lifecycle(state, refined), next_tick=state.tick + 1)


@pytest.mark.parametrize("heal", HEALS)
@pytest.mark.parametrize("losses", LOSSES)
def test_losses_that_take_the_last_health_kill_and_name_their_cause(losses: str, heal: str) -> None:
    taken, hit, level, hunger = LOSSES[losses]
    after = _tick(_state(taken, level, hunger), hit, heal)
    body = after.entities[BODY]
    assert (body.combat.hp, body.combat.alive) == (0, False)
    later = ApplyPath.apply_generation(after, LifecycleSystem.resolve_lifecycle(after, StateUpdate()), next_tick=after.tick + 1).entities[BODY]
    assert later.lifecycle.death_record.cause.value == losses.split()[0]
    assert (later.combat.hp, later.combat.alive, later.lifecycle.active) == (0, False, False)


@pytest.mark.parametrize("heal", HEALS)
@pytest.mark.parametrize("losses", LOSSES)
def test_control_losses_that_leave_one_health_let_the_same_heal_land(losses: str, heal: str) -> None:
    taken, hit, level, hunger = LOSSES[losses]
    body = _tick(_state(taken + 1, level, hunger), hit, heal).entities[BODY]
    assert body.combat.alive and body.lifecycle.death_record is None and body.lifecycle.passive_death_cause is None
    level_rise = body.combat.max_hp - MAX_HP if heal == "level_up" else 0  # a level adds the rise of the maximum, nothing more
    assert body.combat.hp == 1 + HEALS[heal].combat.hp_delta + level_rise


def test_natural_healing_does_not_save_a_body_a_hit_kills() -> None:
    body = _body(5)
    tick = next(t for t in range(2, 400) if hp_gain(body.combat, body.biological, False, t, BODY))
    for damage, expected in ((5, (0, False)), (4, (2, True))):  # the control: 1 HP left, and the natural heal lands
        state = AuthoritativeState(tick=tick - 1, seed=42, entities={BODY: body})
        after = ApplyPath.apply_generation(state, StateUpdate(entity_updates={BODY: EntityUpdate(BODY, combat=_hit(5, damage))}), next_tick=tick).entities[BODY]
        assert (after.combat.hp, after.combat.alive) == expected


def test_a_life_ended_with_health_left_ends_at_zero() -> None:
    state = _state(50)
    body = ApplyPath.apply_generation(state, StateUpdate(entity_updates={BODY: EntityUpdate(BODY, combat=CombatUpdate(alive_set=False))}), next_tick=state.tick + 1).entities[BODY]
    assert (body.combat.hp, body.combat.alive) == (0, False)


def test_a_later_step_of_the_tick_judges_the_health_the_losses_leave() -> None:
    """A vitality point spent earlier in the actions pass must not hide that the next hit is fatal, or the death would have no cause and no reward."""
    healed = apply_mid_tick(_body(5), HEALS["vitality"])
    assert (healed.combat.hp, healed.combat.max_hp) == (5, MAX_HP + 10)
    struck = apply_mid_tick(healed, EntityUpdate(BODY, combat=_hit(5, 2)))
    assert (struck.combat.hp, struck.combat.alive) == (3, True)


@pytest.mark.parametrize("damage, hardened", [(5, False), (4, True)])
def test_no_near_death_hardening_for_a_body_the_losses_kill(damage: int, hardened: bool) -> None:
    state = _state(5)
    staged = _hit(5, damage).merge(CombatUpdate(hp_delta=3))
    staged = CombatUpdate(**{**{f: getattr(staged, f) for f in staged.__dataclass_fields__}, "alive_set": None})  # only the health may answer
    refined = NearDeathHardeningPhase.apply(state, StateUpdate(entity_updates={BODY: EntityUpdate(BODY, combat=staged)}))
    assert (refined.entity_updates[BODY].combat.max_hp_delta > 0) is hardened


def test_the_rule_in_numbers() -> None:
    both = CombatUpdate(damage_taken=3, hazard_damage=1, hp_delta=-4 + 10)
    assert losses_of(both) == 4 and losses_of(None) == 0
    assert [settle_health(hp, both, MAX_HP) for hp in (3, 4, 5, 99)] == [0, 0, 11, 100]
    assert losses_of(CombatUpdate(hp_delta=-7)) == 7, "a net loss nobody named is still a loss"


# Every write of a CombatUpdate's hp_delta in src, so a loss can never be read as a negative heal. A heal is listed here; a loss must name itself.
HEAL_WRITERS = {
    ("src/engine/lodging.py", "_bed"),
    ("src/engine/town_resolution.py", "_town_heal_update"),
    ("src/engine/domain/core_actions.py", "execute_allocate_ap"),
}
NOT_A_BODY = {"src/engine/sabotage.py", "src/core/update_models/buildings.py"}  # a building's hp_delta


def _unnamed_health_writes(source: str, path: str) -> List[Tuple[str, str]]:
    """(file, function) of each call that sets hp_delta without setting damage_taken or hazard_damage beside it."""
    found: List[Tuple[str, str]] = []

    def visit(node: ast.AST, function: str) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = node.name
        if isinstance(node, ast.Call):
            names = {k.arg for k in node.keywords}
            if "hp_delta" in names and not names & {"damage_taken", "hazard_damage"}:
                found.append((path, function))
        for child in ast.iter_child_nodes(node):
            visit(child, function)

    visit(ast.parse(source), "")
    return found


def test_every_writer_that_lowers_health_names_its_loss() -> None:
    root = Path(__file__).resolve().parents[3]
    files = [p for p in sorted((root / "src").rglob("*.py")) if "hp_delta" in p.read_text(encoding="utf-8")]
    found = {w for p in files if (rel := p.relative_to(root).as_posix()) not in NOT_A_BODY for w in _unnamed_health_writes(p.read_text(encoding="utf-8"), rel)}
    assert found == HEAL_WRITERS, "a new hp_delta writer: a loss must set damage_taken or hazard_damage; a heal is added to HEAL_WRITERS"


def test_the_writer_check_sees_an_unnamed_loss() -> None:
    assert _unnamed_health_writes("def bite():\n    return CombatUpdate(hp_delta=-3)\n", "x.py") == [("x.py", "bite")]
    assert _unnamed_health_writes("def bite():\n    return CombatUpdate(hp_delta=-3, damage_taken=3)\n", "x.py") == []
