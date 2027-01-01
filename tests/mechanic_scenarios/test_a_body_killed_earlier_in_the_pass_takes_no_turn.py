"""A body killed earlier in the actions pass takes no turn, and its queued swing is not counted as a refused action (Bible ch02, A Kill Is Final Within The Tick).

Three bodies in a row each hold a swing: the first kills the middle one, the middle one swings back, the last swings at the middle one too. Bodies act in id order.
The fight is already on: the middle body hit both attackers the tick before, which is what lets a guard and a wolf strike each other at all.
Two kinds of victim, a human worker and a wolf. Real kernel, default flags, seed 42, one tick. The control differs in one number, the victim's health: it survives the hit.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Dict, Tuple

import pytest

from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState, EntityState, TaskComponent
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, ControlledRun, run_with_control
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]


@pytest.fixture(scope="module", autouse=True)
def _swings_land_at_once():
    """The scene asks who takes a turn after a kill inside one pass, so the kill has to fall in that pass, not at the end of a swing."""
    with one_tick_swings():
        yield


KILLER, VICTIM, LATE_ATTACKER = 1, 2, 3
START = 10
VICTIMS = {"human": ("town_council", "village_worker"), "wolf": ("wild_beast_pack", "hungry_wolf")}
ATTACKER_HP = 100
MAX_HP = 500
VICTIM_HP = {"treatment": 5, "control": MAX_HP}


def _swinging(i: int, kind: str, faction: str, archetype: str, x: int, hp: int, atk: int, target: int) -> EntityState:
    body = make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=MAX_HP, atk=atk, def_stat=0, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})
    return dataclasses.replace(body, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": target}))


def _attacker(i: int, x: int, faction: str, archetype: str) -> EntityState:
    body = _swinging(i, "human", faction, archetype, x, ATTACKER_HP, 30, VICTIM)
    hit = dataclasses.replace(body.combat, last_attacker_id=VICTIM, last_hit_tick=START - 1, last_hit_damage=1, last_hit_attackers=(VICTIM,), last_hit_damages=(1,))
    return dataclasses.replace(body, combat=hit)


def _row(kind: str) -> AuthoritativeState:
    attackers = ("bandit_company", "bandit_cutpurse") if kind == "human" else ("town_council", "frontier_guard")
    victim = _swinging(VICTIM, kind, *VICTIMS[kind], 1, VICTIM_HP["treatment"], 10, KILLER)
    return make_state(entities=[_attacker(KILLER, 0, *attackers), victim, _attacker(LATE_ATTACKER, 2, *attackers)], tick=START, seed=42, world_time=1200)


def _survives_the_hit(state: AuthoritativeState) -> AuthoritativeState:
    victim = state.entities[VICTIM]
    healthy = dataclasses.replace(victim, combat=dataclasses.replace(victim.combat, hp=VICTIM_HP["control"]))
    return dataclasses.replace(state, entities={**state.entities, VICTIM: healthy})


def _three_ready_bodies_hold_a_swing(state: AuthoritativeState, arm: Arm) -> bool:
    bodies = [state.entities[i] for i in (KILLER, VICTIM, LATE_ATTACKER)]
    return (all(b.combat.alive and b.combat.readiness == 100 and b.task.payload["action"] == "ATTACK" for b in bodies)
            and [b.task.payload["target_id"] for b in bodies] == [VICTIM, KILLER, VICTIM]
            and [b.navigation.position for b in bodies] == [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]
            and [b.combat.hp for b in bodies] == [ATTACKER_HP, VICTIM_HP[arm], ATTACKER_HP])


def _end(state: AuthoritativeState) -> Tuple[bool, Dict[str, Any], float, Dict[str, int]]:
    """(the victim is alive, what its task says, the killer's health, the refused actions by reason)."""
    victim = state.entities[VICTIM]
    return victim.combat.alive, dict(victim.task.payload), state.entities[KILLER].combat.hp, dict(state.rejection_registry)


@pytest.fixture(scope="module", params=VICTIMS)
def runs(request: pytest.FixtureRequest) -> ControlledRun:
    return run_with_control(lambda: _row(request.param), ticks=1, observe=lambda s: None, trace=_end, stage_treatment=lambda s: s, stage_control=_survives_the_hit,
                            check_setup=_three_ready_bodies_hold_a_swing)


def test_the_killed_body_takes_no_turn_and_only_the_living_attacker_is_refused(runs: ControlledRun) -> None:
    alive, task, killer_hp, refused = runs.treatment.trace[-1]
    assert not alive
    assert task == {}
    assert killer_hp == ATTACKER_HP
    assert refused == {ReasonCode.TARGET_INCAPACITATED.value: 1}  # the late attacker's swing at the dead body, still counted


def test_control_the_surviving_body_takes_its_turn_and_nobody_is_refused(runs: ControlledRun) -> None:
    alive, task, killer_hp, refused = runs.control.trace[-1]
    assert alive
    assert task["outcome"] == "SUCCESS"
    assert killer_hp < ATTACKER_HP
    assert refused == {}
