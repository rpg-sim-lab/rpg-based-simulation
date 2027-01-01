"""A wounded body that levels gains only what its maximum health rose by, a person and an undead alike (Bible ch01, Level Up Rewards; divergence 2.323).

A compiled person and a compiled undead stand side by side with nothing else in the world. One of them, at half health and one point short of level 2, kills the other, which has 1 health left.
Real kernel, default flags, seed 42, one tick. The control runs the same staged state with one rule put back: the old refill to full on a level.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterator, Tuple

import pytest

import src.engine.apply as apply_module
from src.core.state import AuthoritativeState
from src.progression.leveling import LevelingService
from tests.helpers.scenario import Arm, ControlledRun, compile_world, run_with_control

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

PERSON, UNDEAD = 12, 44  # compiled bodies of frontier_extended s42: a human of the merchant_league and an undead of undead_remnants


def _a_wounded_body_about_to_kill(killer_id: int, foe_id: int) -> AuthoritativeState:
    world = compile_world("frontier_extended", 42)
    killer, foe = world.entities[killer_id], world.entities[foe_id]
    x, y = float(killer.navigation.position[0]), float(killer.navigation.position[1])
    killer = replace(killer, combat=replace(killer.combat, hp=killer.combat.max_hp // 2, readiness=100.0),
                     identity=replace(killer.identity, evolution_level=1, evolution_points=LevelingService.get_xp_required(1) - 1),
                     navigation=replace(killer.navigation, target=None, path=[], lodged_in=None),
                     task=replace(killer.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": foe_id}))
    foe = replace(foe, combat=replace(foe.combat, hp=1), navigation=replace(foe.navigation, position=(x + 1.0, y), target=None, path=[], lodged_in=None),
                  task=replace(foe.task, work_kind="IDLE", payload={}))
    return replace(world, tick=5, entities={killer_id: killer, foe_id: foe})


@contextmanager
def _the_old_refill() -> Iterator[None]:
    """A level puts current health back to the maximum, as before divergence 2.323."""
    with pytest.MonkeyPatch.context() as patch:
        settle = apply_module._health_after_recompute
        patch.setattr(apply_module, "_health_after_recompute",
                      lambda comb, rise: replace(comb, hp=comb.max_hp) if rise > 0 and comb.alive else settle(comb, rise))
        yield


@pytest.fixture(scope="module", params=[(PERSON, UNDEAD), (UNDEAD, PERSON)], ids=["the_person_levels", "the_undead_levels"])
def scene(request: pytest.FixtureRequest) -> Tuple[int, ControlledRun]:
    """(the levelling body's id, the two arms) for one choice of killer."""
    killer_id, foe_id = request.param

    def observe(state: AuthoritativeState) -> Tuple[int, int, int]:
        body = state.entities[killer_id]
        return body.identity.evolution_level, body.combat.hp, body.combat.max_hp

    def wounded(state: AuthoritativeState, arm: Arm) -> bool:
        body = state.entities[killer_id]
        assert body.combat.alive and 0 < body.combat.hp < body.combat.max_hp and body.identity.evolution_level == 1
        return True

    return killer_id, run_with_control(lambda: _a_wounded_body_about_to_kill(killer_id, foe_id), ticks=1, observe=observe,
                                       stage_treatment=lambda s: s, control_rule_off=_the_old_refill, check_setup=wounded)


def test_the_level_adds_only_the_rise_of_the_maximum(scene: Tuple[int, ControlledRun]) -> None:
    """The wound is as large after the level as before it."""
    killer_id, runs = scene
    before = runs.treatment.initial_state.entities[killer_id].combat
    level, hp, max_hp = runs.treatment.observed
    assert level == 2, "the row needs a level"
    assert max_hp > before.max_hp, "the row needs a level that adds health"
    assert hp == before.hp + (max_hp - before.max_hp)


def test_control_the_old_refill_takes_the_wound_away(scene: Tuple[int, ControlledRun]) -> None:
    """With the old rule put back the same scene ends at full health."""
    _, runs = scene
    level, hp, max_hp = runs.control.observed
    assert (level, hp) == (2, max_hp)
