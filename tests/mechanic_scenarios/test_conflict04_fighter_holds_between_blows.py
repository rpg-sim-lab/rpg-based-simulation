"""CONFLICT-04 kernel scenarios CP-S18 and CP-S19 (docs/world_rules/scenarios/capability-progression-batch-07.md).

CP-S18: a non-cautious fighter beside an engaged hostile, readiness under 100, holds its tile (a queued ATTACK, reason
HOLD_BETWEEN_BLOWS), and strikes at readiness 100. Control: a cautious fighter struck by a stronger
hostile leaves, and the step costs it no health.
CP-S19: an adjacent pair starting past the stall threshold is never sent to a STALEMATE_BREAK wander. Control: the same pair two
tiles apart is.

World: the compiled `mechanic_scenario_combat_judgement_withdrawal` arena (a real hostile pair). The two arms differ only in the
precondition under test. CP-S18's flight arms run with the arena's region enlarged, so there is room to leave (a way out leads out of the
attacker's reach); one more row keeps the small arena. Per-tick facts are read from the real kernel.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List

import pytest

from src.config.profiles import PROD_SMALL
from src.content.decision_settings import decision_settings
from src.core.approach_memory import ApproachMemory
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, TaskComponent
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.schema import OpponentModel
from src.engine.decision.danger_reading import within_engaged_reach
from src.engine.domain.combat_actions import CombatActions
from src.engine.domain.skill_actions import SkillActions
from src.engine.power_judgement import judge_power
from src.engine.tactical import TacticalDecisionSystem
from src.engine.tactical_destinations import retreat_destination
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.scenario import DEFAULT_FLAGS, DEFAULT_SEED, compile_world, empty_inventories
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.chosen_fight import struck_by

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
F, H = 2, 1  # F is the strong orc_warchief: the arena's posture gate would withhold the weak goblin's attack
ORC_STRIKE = "HEAVY_STRIKE"  # the skill F's kind offers it (species.yaml natural_skills)
F_POS = (1.0, 1.0)  # the arena is the region (0, 0, 3, 3)
ADJ, APART = (1.0, 2.0), (1.0, 3.0)
NON_CAUTIOUS, CAUTIOUS = "undead_purpose", "humanoid_survival"  # safety low / high (need_profiles.yaml)
ROOMY_BOUNDS = (0, -12, 3, 3)  # 13 free tiles straight behind a body on y=1 that flees an attacker at a greater y


def with_room_to_leave(state: AuthoritativeState) -> AuthoritativeState:
    """The same world with only its one region larger, so a full flight step fits behind the body."""
    (region_id, region), = state.regions.items()
    return replace(state, regions={region_id: replace(region, bounds=ROOMY_BOUNDS)}, _regions_global_bounds=None)


def assert_room_to_leave(state: AuthoritativeState, body_id: int, attacker_id: int) -> None:
    """Setup check: the straight flight point exists and the attacker's blow could not keep the body engaged there."""
    body, attacker = state.entities[body_id], state.entities[attacker_id]
    point = retreat_destination(state, body, [attacker], purpose_of(body, None, MovementMode.RETREAT))
    assert point is not None and not within_engaged_reach(point, attacker, decision_settings()), f"setup: no way out ({point})"


def _stage(state: AuthoritativeState, *, h_pos, need_profile: str, readiness: float, stale: int = 0, hp: int = 5000,
           roomy: bool = False) -> AuthoritativeState:
    if roomy:
        state = with_room_to_leave(state)
    entities = dict(state.entities)
    for eid, pos in ((F, F_POS), (H, h_pos)):
        e = entities[eid]
        props = dict(e.identity.properties)
        props["need_profile_id"] = need_profile if eid == F else NON_CAUTIOUS  # only F's disposition varies
        props.pop("drive_profile_id", None)
        # Engaged: each names the other as its target (the combat-engaged state); the stall counter is staged when given.
        other, here, there = (H, F_POS, h_pos) if eid == F else (F, h_pos, F_POS)
        memory = ApproachMemory(other, 2, there, here, nearest=1, no_gain=stale) if stale else None
        task = TaskComponent(work_kind="ENTITY_BRAIN", payload={"target_id": other}, approach=memory)
        entities[eid] = replace(
            e,
            navigation=replace(e.navigation, position=pos, target=None),
            combat=replace(e.combat, hp=hp, max_hp=hp, readiness=readiness if eid == F else 100.0, atk=60, readiness_speed=2.0),
            identity=replace(e.identity, properties=props),
            task=task,
        )
    object.__setattr__(state, "entities", entities)
    # The arena's authored mismatch makes combat_engagement record an 'avoid' posture that withholds the attack (a different
    # mechanic); switch that system off so the scenario isolates CONFLICT-04.
    object.__setattr__(state, "feature_flags", {**(state.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": "OFF"})
    return state


def _trace(state: AuthoritativeState, ticks: int) -> Dict[str, Any]:
    """Tick the real kernel; record F's position and task each tick, and the swings on H."""
    orig_decide = TacticalDecisionSystem.evaluate_entity_intent
    orig_attack = CombatActions.execute_attack
    orig_skill = SkillActions.execute_skill
    decisions: List[Dict[str, Any]] = []
    swings: List[Dict[str, Any]] = []

    def decide(st, entity, *a, **kw):
        r = orig_decide(st, entity, *a, **kw)
        if entity.id in (F, H) and r is not None and r.task is not None and r.task.payload_set:
            decisions.append(dict(eid=entity.id, tick=st.tick, **{k: r.task.payload_set.get(k) for k in ("action", "skill_id", "target_id", "reason")}))
        return r

    def watched(execute):
        """``execute`` (a plain blow or a skill), each call recorded as a swing."""
        def run(entity, payload=None, current_tick=0, neighbor_view=None, context=None):
            r = execute(entity, payload, current_tick, neighbor_view, context)
            nav = getattr(r.get(entity.id), "navigation", None)
            swings.append(dict(eid=entity.id, tick=current_tick, failure=getattr(nav, "failure_reason", None)))
            return r

        return staticmethod(run)

    TacticalDecisionSystem.evaluate_entity_intent = staticmethod(decide)
    CombatActions.execute_attack = watched(orig_attack)
    SkillActions.execute_skill = watched(orig_skill)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(DEFAULT_SEED),
                    flags={**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    rows = []
    try:
        for _ in range(ticks):
            kernel.tick_once()
            st = kernel._state
            f, h = st.entities[F], st.entities[H]
            rows.append(dict(f_pos=tuple(f.navigation.position), f_pos_h=tuple(h.navigation.position), f_hp=f.combat.hp, h_hp=h.combat.hp,
                             f_payload=dict(f.task.payload), h_payload=dict(h.task.payload), f_ready=f.combat.readiness))
        return dict(rows=rows, decisions=decisions, swings=swings, final=kernel._state)
    finally:
        kernel.shutdown()
        TacticalDecisionSystem.evaluate_entity_intent = staticmethod(orig_decide)
        CombatActions.execute_attack = staticmethod(orig_attack)
        SkillActions.execute_skill = staticmethod(orig_skill)


def test_cp_s18_main_non_cautious_fighter_holds_between_blows():
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, need_profile=NON_CAUTIOUS, readiness=0.0, roomy=True)
    assert_room_to_leave(state, F, H)
    out = _trace(state, 100)  # readiness refills at 2 per tick from 0: 100 at tick 50, and the swing then lands about half a blow's time later
    rows = out["rows"]
    assert {r["f_pos"] for r in rows} == {F_POS}, "the fighter stepped between blows"
    held = [d for d in out["decisions"] if d["eid"] == F and d["reason"] == "HOLD_BETWEEN_BLOWS"]
    own_blows = {("ATTACK", None), ("SKILL", ORC_STRIKE)}  # an ordinary blow, or the orc kind's own strike
    assert held and all((d["action"], d["skill_id"]) in own_blows and d["target_id"] == H for d in held), held
    assert not any(d["eid"] == F and d["action"] is None for d in out["decisions"]), "the fighter decided a step"
    ok_swings = [s for s in out["swings"] if s["eid"] == F and s["failure"] is None]
    assert ok_swings, "the held swing never resolved"
    assert min(r["h_hp"] for r in rows) < 5000, "the swing did not lower the hostile's HP"


def _cautious_hit_by_a_stronger_one(*, roomy: bool) -> AuthoritativeState:
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, need_profile=CAUTIOUS, readiness=0.0, roomy=roomy)
    f = state.entities[F]
    f = replace(f, combat=replace(f.combat, max_hp=12000))  # under half its hp, so it counts one band under the hostile
    met = OpponentModel(subject_key=opponent_subject_key(H), estimated_power=1.0, uncertainty=0.5, confidence=0.5, outcomes=())  # it reads H's real strength
    memory = f.cognition.memory
    f = replace(f, cognition=replace(f.cognition, memory=replace(memory, combat=replace(memory.combat, opponent_stats={met.subject_key: met}))))
    f = struck_by(f, H, tick=state.tick)
    object.__setattr__(state, "entities", {**state.entities, F: f})
    judged = judge_power(f, state.entities[H], state)
    assert judged.perceived_band > judged.own_band, "setup: the hitter is the stronger of the two"
    return state


def test_cp_s18_control_cautious_fighter_leaves_and_the_step_costs_no_health():
    state = _cautious_hit_by_a_stronger_one(roomy=True)
    assert_room_to_leave(state, F, H)
    h = state.entities[H]  # H's bar is empty and never fills: any health F loses could only come from the step itself
    object.__setattr__(state, "entities", {**state.entities, H: replace(h, combat=replace(h.combat, readiness=0.0, readiness_speed=0.0))})
    out = _trace(state, 40)
    assert {r["f_pos"] for r in out["rows"]} != {F_POS}, "the cautious fighter did not leave"
    assert min(r["f_hp"] for r in out["rows"]) >= 5000, "leaving the engagement cost health"  # it may heal by itself


def test_with_no_room_to_leave_the_cautious_fighter_turns_and_fights():
    out = _trace(_cautious_hit_by_a_stronger_one(roomy=False), 100)  # readiness refills from 0: 100 at tick 50, and the swing lands later still
    assert {r["f_pos"] for r in out["rows"]} == {F_POS}, "the fighter stepped with no way out"
    assert any(d["eid"] == F and (d["action"], d["skill_id"]) in {("ATTACK", None), ("SKILL", ORC_STRIKE)} and d["target_id"] == H
               for d in out["decisions"]), "the fighter never turned on the hitter"
    assert any(s["eid"] == F and s["failure"] is None for s in out["swings"]), "its swing never resolved"
    assert min(r["h_hp"] for r in out["rows"]) < 5000, "the swing did not lower the hitter's HP"


def test_cp_s19_main_adjacent_pair_past_the_stall_threshold_never_breaks():
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=ADJ, need_profile=NON_CAUTIOUS, readiness=100.0, stale=11)
    out = _trace(state, 60)
    assert all(r["f_payload"].get("reason") != "STALEMATE_BREAK" and r["h_payload"].get("reason") != "STALEMATE_BREAK" for r in out["rows"])
    assert {r["f_pos"] for r in out["rows"]} == {F_POS}
    assert {r["f_pos_h"] for r in out["rows"]} == {ADJ}
    assert out["rows"][-1]["f_hp"] > 0 and out["rows"][-1]["h_hp"] > 0


def test_cp_s19_control_pair_two_tiles_apart_gets_the_stalemate_break():
    state = _stage(empty_inventories(compile_world(WORLD_ID)), h_pos=APART, need_profile=NON_CAUTIOUS, readiness=100.0, stale=11)
    out = _trace(state, 12)
    assert any(r["f_payload"].get("reason") == "STALEMATE_BREAK" or r["h_payload"].get("reason") == "STALEMATE_BREAK" for r in out["rows"])
