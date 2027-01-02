"""TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS: a hunter that walks no faster than its quarry runs it down only when the quarry is hurt; a faster one does it sooner then.

frontier_living_world bodies, a lone hunter (a wolf, a person) and a small plant eater on open flat ground, the real kernel and default flags.
Three chases: a blow on an awake quarry and the flight that follows, by the health share it leaves; a hurt hunter after a healthy quarry; ten tiles of road run after a blow.
Each control is the same scene with the state's movement effect switched off (pace 1.0). Positions, health and blows are read from authoritative state."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
from typing import Iterator, NamedTuple, Optional, Tuple
from unittest import mock

import pytest

from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import (
    AuthoritativeState,
    InventoryComponent,
    StatusEffectState,
    TaskComponent,
)
from src.engine import body_states as engine_body_states
from tests.helpers.chase import nobody_runs
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.no_born_traits import no_born_traits
from tests.helpers.scenario import (
    Arm,
    Stage,
    compile_world,
    run_scenario,
    run_with_control,
)
from tests.helpers.staging import at, at_time, pick_body, stage, with_needs

pytestmark = [pytest.mark.domain("movement"), pytest.mark.level("mechanic_scenario")]

HUNTERS = ("wolf", "human")
QUARRY = "small_plant_eater"
SPOT = (60.0, 60.0)  # far from every edge of the built world
HUNGRY = 70.0  # hunger presses, and is under the line at 85 where a blow weakens (decision 36): a weakened person's blow leaves this quarry at 75 %, not injured
FAR_EAST = (SPOT[0] + 40.0, SPOT[1])
FASTER = {"wolf": True, "human": False}  # whether the hunter's kind walks faster than the quarry's
RUNNING = 3  # tiles from where it was struck: the quarry is running, not shoved


class Row(NamedTuple):
    tick: int
    quarry: Tuple[float, float]
    hunter: Tuple[float, float]
    alive: bool
    hp: int
    max_hp: int
    last_hit_tick: int
    injured: bool
    retreating: bool
    hunter_injured: bool


@lru_cache(maxsize=1)
def _compiled() -> AuthoritativeState:
    with no_born_traits():  # the blows are sized for the kinds' own stats
        return compile_world("frontier_living_world")


def _injured(body) -> bool:
    return any(effect.kind == "injured" for effect in body.combat.status_effects)


def _hurt(share: float):
    def change(body):
        return replace(body, combat=replace(body.combat, hp=int(body.combat.max_hp * share),
                                            status_effects=(StatusEffectState(kind="injured", source="health_share"),)))
    return change


def _walking(body, to: Tuple[float, float], mode: MovementMode, payload: dict):
    """``body`` holding a move to ``to`` as a decision leaves it: without the stored purpose the executor ends a held move on its first tick."""
    navigation = replace(body.navigation, target=to, movement_mode=mode, target_purpose=purpose_of(body, None, mode), target_gated=True)
    return replace(body, navigation=navigation, task=TaskComponent(work_kind="ENTITY_MOVE", payload={"target_position": to, **payload}))


def _pursuing(quarry_id: int, to: Tuple[float, float]):
    def change(body):
        return _walking(body, to, MovementMode.PURSUE, {"target_id": quarry_id})
    return change


def _fleeing(body):
    return _walking(body, FAR_EAST, MovementMode.RETREAT, {"reason": "FLEE_THREAT"})


def _striking(quarry_id: int):
    def change(body):
        return replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": quarry_id}))
    return change


def _changed(body_id: int, *changes) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        body = state.entities[body_id]
        for change in changes:
            body = change(body)
        return replace(state, entities={**state.entities, body_id: body})
    return apply


def _homeless(body):
    """No home range and no carried food: nothing but the chase decides where the body goes."""
    return replace(body, inventory=InventoryComponent(), navigation=replace(body.navigation, home_position=None, leash_radius=0.0),
                   strategic=replace(body.strategic, home_region_id=None),
                   combat=replace(body.combat, readiness=100.0))


def _open_ground(hunter_id: int, quarry_id: int, terrain_id: str) -> Stage:
    def apply(state: AuthoritativeState) -> AuthoritativeState:
        x, y = int(SPOT[0]), int(SPOT[1])
        ground = {(x + dx, y + dy): terrain_id for dx in range(-20, 61) for dy in range(-20, 21)}
        calm = {region_id: replace(region, hazard_level=0.0) for region_id, region in state.regions.items()}
        return replace(state, entities={hunter_id: state.entities[hunter_id], quarry_id: state.entities[quarry_id]}, buildings={}, building_tiles={},
                       resource_nodes={}, ground_items={}, corpses={}, regions=calm, terrain={**state.terrain, **ground})
    return apply


def _scene(species: str, gap: int, terrain_id: str = "plain") -> Tuple[int, int, Stage]:
    """The quarry on the spot and the hunter ``gap`` tiles west of it."""
    hunter_id, quarry_id = pick_body(_compiled(), species=species), pick_body(_compiled(), species=QUARRY)
    return hunter_id, quarry_id, stage(
        _open_ground(hunter_id, quarry_id, terrain_id), at(hunter_id, (SPOT[0] - gap, SPOT[1])), at(quarry_id, SPOT),
        _changed(hunter_id, _homeless), _changed(quarry_id, _homeless),
        with_needs(hunter_id, hunger=HUNGRY, sleep_debt=0.0), with_needs(quarry_id, hunger=0.0, sleep_debt=0.0), at_time(DAY_WORLD_TIME))


def _reader(hunter_id: int, quarry_id: int):
    def read(state: AuthoritativeState) -> Row:
        hunter, quarry = state.entities[hunter_id], state.entities.get(quarry_id)
        if quarry is None:
            return Row(state.tick, (0.0, 0.0), hunter.navigation.position, False, 0, 0, state.tick, False, False, _injured(hunter))
        return Row(state.tick, quarry.navigation.position, hunter.navigation.position, quarry.combat.alive, quarry.combat.hp, quarry.combat.max_hp,
                   quarry.combat.last_hit_tick, _injured(quarry), quarry.navigation.movement_mode == MovementMode.RETREAT, _injured(hunter))
    return read


@contextmanager
def _no_movement_effect() -> Iterator[None]:
    real = engine_body_states.body_state_rows
    with mock.patch.object(engine_body_states, "body_state_rows", lambda: tuple(replace(row, pace=1.0) for row in real())):
        yield


def _apart(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _first(rows, start: int, holds) -> Optional[int]:
    return next((i for i in range(start, len(rows)) if holds(rows[i])), None)


def _run(scene: Stage, hunter_id: int, quarry_id: int, ticks: int, check_setup):
    read = _reader(hunter_id, quarry_id)
    with nobody_runs():  # the scene is about the injury: a hunter that runs a healthy quarry out of breath is another scene's subject
        result = run_with_control(_compiled, ticks=ticks, observe=read, trace=read, stage_treatment=scene,
                                  control_rule_off=_no_movement_effect, check_setup=check_setup)
    return result.treatment.trace, result.control.trace


def _strike_scene(species: str) -> Tuple[int, int, Stage]:
    hunter_id, quarry_id, ground = _scene(species, gap=1)
    # the blow is under way: an awake quarry left to itself moves off before a hunter's first turn
    return hunter_id, quarry_id, stage(ground, _changed(hunter_id, _striking(quarry_id)))


@lru_cache(maxsize=None)
def _struck_once(species: str):
    """The quarry's combat component (hp, max_hp, wounds, state) as one real blow from ``species`` leaves it."""
    _, quarry_id, scene = _strike_scene(species)
    full = _compiled().entities[quarry_id].combat.max_hp
    run = run_scenario(_compiled(), stage=scene, ticks=10, observe=lambda state: state.entities[quarry_id].combat,
                       until=lambda state: state.entities[quarry_id].combat.hp < full)
    assert run.first_tick is not None, "the first blow never landed"
    return run.observed


def _already_struck(species: str):
    def change(body):
        return replace(body, combat=replace(_struck_once(species), last_hit_tick=body.combat.last_hit_tick))
    return change


@pytest.mark.parametrize("species, earlier_blows, left, injured", [
    pytest.param("wolf", 0, (11, 16), True, id="one_blow_under_the_share"),
    pytest.param("human", 0, (13, 17), False, id="one_blow_over_the_share"),
    pytest.param("human", 1, (6, 13), True, id="second_blow_under_the_share"),
])
def test_a_blow_gets_the_quarry_run_down_only_when_it_leaves_it_injured(species, earlier_blows, left, injured):
    """The share left is read against today's max_hp, which a heavy wound has lowered."""
    hunter_id, quarry_id, scene = _strike_scene(species)
    if earlier_blows:
        scene = stage(_changed(quarry_id, _already_struck(species)), scene)
    before = _struck_once(species) if earlier_blows else _compiled().entities[quarry_id].combat

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        quarry = state.entities[quarry_id]
        assert list(sorted(state.entities)) == sorted((hunter_id, quarry_id))
        assert (quarry.combat.hp, quarry.combat.max_hp) == (before.hp, before.max_hp)
        assert not _injured(quarry) and quarry.biological.sleep_debt == 0.0, "not injured and awake"
        assert _apart(state.entities[hunter_id].navigation.position, quarry.navigation.position) == 1
        return True

    def chase(rows) -> Optional[int]:
        """How many ticks after it has run from this scene's blow the quarry is struck again; None when it gets away."""
        blow = _first(rows, 0, lambda row: row.hp < before.hp)
        assert blow is not None and rows[blow].alive, f"no blow: {rows[:20]}"
        row = rows[blow]
        assert (row.hp, row.max_hp) == left and (row.hp / row.max_hp < 0.7) is injured and row.injured is injured, f"the blow left: {row}"
        ran = _first(rows, blow, lambda row: row.alive and _apart(row.quarry, rows[blow].quarry) >= RUNNING)
        assert ran is not None, f"it never ran: {rows[blow:blow + 30]}"
        assert any(row.retreating for row in rows[blow:ran + 1]), "it ran as a flight"
        again = _first(rows, ran + 1, lambda row: not row.alive or row.last_hit_tick > rows[ran].last_hit_tick)
        return None if again is None else again - ran

    hurt, free = _run(scene, hunter_id, quarry_id, 100, check_setup)

    if injured:
        sooner, later = chase(hurt), chase(free)
        assert sooner is not None, f"an injured quarry is run down: {hurt[-10:]}"
        if FASTER[species]:  # it closes on a healthy quarry too, later
            assert later is None or later >= sooner + 5, f"control: a healthy quarry holds out longer: {later} against {sooner}"
        else:
            assert later is None, f"control: at the same pace it gets away: {free[-10:]}"
    else:
        assert chase(hurt) is None and not any(row.injured for row in hurt), f"an uninjured quarry gets away: {hurt[-10:]}"
        assert hurt == free, "control: with no injured state the movement effect changes nothing"


@pytest.mark.parametrize("species", HUNTERS)
def test_an_injured_hunter_falls_behind_a_healthy_quarry(species):
    gap = 6  # wide enough that the healthy hunter, whose kind may walk faster than the quarry's, is still behind it when the window ends
    hunter_id, quarry_id, ground = _scene(species, gap=gap)
    scene = stage(ground, _changed(hunter_id, _hurt(0.6), _pursuing(quarry_id, SPOT)), _changed(quarry_id, _fleeing))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        hunter, quarry = state.entities[hunter_id], state.entities[quarry_id]
        assert _injured(hunter) and quarry.combat.hp == quarry.combat.max_hp and not _injured(quarry)
        assert _apart(hunter.navigation.position, quarry.navigation.position) == gap
        return True

    hurt, free = _run(scene, hunter_id, quarry_id, 20, check_setup)

    assert all(row.hunter_injured for row in hurt) and all(row.alive and not row.injured for row in hurt)
    behind, level = _apart(hurt[-1].hunter, hurt[-1].quarry), _apart(free[-1].hunter, free[-1].quarry)
    assert behind > gap and behind >= level + 4, f"gap injured {behind}, control {level}: {hurt} / {free}"


@pytest.mark.parametrize("species", HUNTERS)
def test_ten_tiles_of_road_after_a_blow_take_about_fourteen_ticks_injured_and_ten_healthy(species):
    hunter_id, quarry_id, ground = _scene(species, gap=6, terrain_id="road")
    scene = stage(ground, _changed(hunter_id, _pursuing(quarry_id, SPOT)), _changed(quarry_id, _hurt(0.55), _fleeing))

    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert _injured(state.entities[quarry_id]) and state.terrain[(int(SPOT[0]) + 10, int(SPOT[1]))] == "road"
        return True

    def ten_tiles(rows) -> int:
        there = _first(rows, 0, lambda row: _apart(row.quarry, SPOT) >= 10)
        assert there is not None and rows[there].alive, f"ten tiles not run: {rows}"
        return there + 1

    hurt, free = _run(scene, hunter_id, quarry_id, 30, check_setup)

    injured, healthy = ten_tiles(hurt), ten_tiles(free)
    assert 13 <= injured <= 16 and 10 <= healthy <= 12, f"injured {injured} ticks, healthy {healthy} ticks"
