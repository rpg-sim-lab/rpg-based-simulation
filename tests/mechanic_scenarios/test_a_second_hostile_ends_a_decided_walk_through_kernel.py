"""Kernel scenario (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA, steps 2.4 and 2.6): a body on a decided walk weighed one
hostile. A second one, not weighed, engages it mid-walk; the blow hands the body back to its brain, whose decision names the newcomer.

The control has the same body and tick without the newcomer: the walk goes on, so the change in the treatment is the second hostile's. The tick is not the
body's ordinary brain turn, and neither hostile is ready to act.
"""
from __future__ import annotations

from dataclasses import replace

from src.core.builder import V2EntityBuilder
from src.core.calendar import is_night
from src.core.enums import Faction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import TargetPurpose
from src.core.state import AuthoritativeState, RegionState, TaskComponent
from src.engine.body_verdicts import perceives
from src.engine.candidate_selector import CARRY_ON_DECIDED
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.scenario import run_with_control
from tests.unit.engine.lodging_kernel import hero, profile

WALKER, WEIGHED, NEWCOMER = 1, 2, 3
AT, GOAL = (15.0, 15.0), (15.0, 25.0)


def _walker(struck):
    body = hero(WALKER, AT, debt=0.0, action=None, project=False)
    payload = {"reason": CARRY_ON_DECIDED, "target_position": GOAL, "weighed_ids": [WEIGHED]}
    body = replace(body, task=TaskComponent(work_kind="ENTITY_MOVE", payload=payload),
                   navigation=replace(body.navigation, target=GOAL, movement_mode=MovementMode.WANDER, target_purpose=TargetPurpose("none", "PURSUE")))
    if struck:
        body = replace(body, combat=replace(body.combat, last_hit_tick=0, last_attacker_id=NEWCOMER, last_hit_damage=1,
                                            last_hit_attackers=(NEWCOMER,), last_hit_damages=(1,)))
    return body


def _hostile(eid, pos):
    return V2EntityBuilder(eid).kind("monster").location(*pos).identity(faction=Faction.MONSTER_HORDE).combat(hp=100, max_hp=100, alive=True, readiness=0.0).lifecycle(active=True).build()


def _scene():
    """The control scene, on open ground by day: the walker and the hostile it has weighed."""
    bodies = [_walker(struck=False), _hostile(WEIGHED, (18.0, 15.0))]
    return AuthoritativeState(tick=1, seed=1, world_time=DAY_WORLD_TIME, entities={b.id: b for b in bodies},
                              regions={"r1": RegionState(id="r1", name="R", kind="FOREST", bounds=(0, 0, 100, 100), hazard_level=0.0)},
                              next_entity_id=NEWCOMER + 1, next_node_id=1000, terrain={(x, y): "plain" for x in range(30) for y in range(30)})


def _newcomer_engages(state):
    return replace(state, entities={**state.entities, WALKER: _walker(struck=True), NEWCOMER: _hostile(NEWCOMER, (14.0, 15.0))})


def _scene_is_there(state, arm):
    me = state.entities[WALKER]
    others = [e for e in state.entities.values() if e.id != WALKER]
    assert (state.tick + WALKER) % 10 != 0, "the body's ordinary turn would decide without any event"
    assert all(perceives(me, o, night=is_night(state.world_time), tick=state.tick) for o in others)
    assert {o.id for o in others} == ({WEIGHED, NEWCOMER} if arm == "treatment" else {WEIGHED})
    return True


def test_a_second_hostile_engaging_mid_walk_is_decided_on():
    runs = run_with_control(_scene, ticks=1, seed=1, profile=profile(), flags={"no_frame_pacing": True},
                            observe=lambda state: state.entities[WALKER], stage_treatment=_newcomer_engages, check_setup=_scene_is_there)
    me = runs.treatment.observed
    assert me.task.payload.get("reason") != CARRY_ON_DECIDED
    assert me.task.held_intent is not None and NEWCOMER in me.task.held_intent.subject.ids
    walking = runs.control.observed
    assert (walking.task.payload.get("reason"), walking.task.held_intent) == (CARRY_ON_DECIDED, None)
