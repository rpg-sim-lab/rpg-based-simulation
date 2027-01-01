"""TCK-20261129-A-KILL-IS-LOST-WHEN-THE-VICTIM-ALSO-ACTS-IN-THE-SAME-TICK.

A kill resolved earlier in the actions pass must survive the victim's own queued action in the same tick.
Before the fix, the failed-legality and failed-readiness branches of `ActionsPhase` rebuilt the victim's update from
its ORIGINAL update, discarding the defender update already merged for it (hp 0, death), so a body the goblin killed
stayed alive at its old hp with a `FAILURE / TARGET_INVALID` task.

Rule stated (docs/mechanics/02_combat_laws.md, A Kill Is Final Within The Tick): a body killed earlier in the pass takes no
turn, its queued action ends and no rejection is recorded; everything already merged for it stays. A living body's rejected
action keeps every update already merged for it, changes only its task, and is recorded. Turn order: lowest id acts first.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.state import TaskComponent
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.mechanic_scenarios.test_combat_death_trace_encounterability import (
    GOBLIN_ID,
    ORC_ID,
    SEED,
    _compile_world,
    _force_lethal_attack,
)
from tests.helpers.swing import one_tick_swings


@pytest.fixture(scope="module", autouse=True)
def _swings_land_at_once():
    """The scenes ask what survives a kill inside one pass, so the kill has to fall in that pass, not at the end of a swing."""
    with one_tick_swings():
        yield


def _killer_goes_first(state):
    """The killer starts with more left over than a full bar, so its blow goes first whatever the draw for equal leftovers says."""
    goblin = state.entities[GOBLIN_ID]
    ents = {**state.entities, GOBLIN_ID: replace(goblin, combat=replace(goblin.combat, readiness=goblin.combat.readiness + 10.0))}
    object.__setattr__(state, "entities", ents)
    return state


def _attack(target_id):
    return TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": target_id})


def _tick(state):
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        kernel.tick_once()
        return kernel._state
    finally:
        kernel.shutdown()


def _with_orc(state, **changes):
    ents = dict(state.entities)
    ents[ORC_ID] = replace(ents[ORC_ID], **changes)
    object.__setattr__(state, "entities", ents)
    return state


def _rejection_count(final, reason):
    return sum(v for k, v in dict(final.rejection_registry).items() if reason in str(k))


def _assert_orc_killed(final):
    orc = final.entities[ORC_ID]
    assert orc.combat.hp == 0.0, f"the orc must end at hp 0, got {orc.combat.hp}"
    assert orc.combat.alive is False
    assert orc.lifecycle.active is False
    assert orc.lifecycle.death_reason == "COMBAT", orc.lifecycle.death_reason


def test_baseline_kill_without_a_victim_action_lands_and_grants_the_reward():
    """Negative control: the victim takes no action, the kill lands (the behaviour on main before the fix)."""
    final = _tick(_force_lethal_attack(_compile_world()))
    _assert_orc_killed(final)
    assert final.entities[GOBLIN_ID].identity.evolution_level == 1  # 18 XP does not reach level 2 (fight-XP shape values, owner #1045 7410894649)
    assert final.entities[GOBLIN_ID].identity.evolution_points == 18  # kill_xp: 8 x 1 x large/small 2.25 = 18, held at level 1 (step 2: owner #1045 7374417532 E2)


def test_kill_lands_when_the_victim_also_has_an_attack_queued_in_the_same_tick():
    """The victim would act after the killer, which has more left over; it is dead by then, so it takes no turn."""
    state = _with_orc(_killer_goes_first(_force_lethal_attack(_compile_world())), task=_attack(GOBLIN_ID))
    final = _tick(state)
    _assert_orc_killed(final)
    assert final.entities[GOBLIN_ID].identity.evolution_level == 1, "the kill reward must be granted"  # 18 XP, below level 2 (owner #1045 7410894649)
    assert final.entities[GOBLIN_ID].identity.evolution_points == 18, "the kill reward must be granted"  # 8 x 2.25 = 18, held at level 1 (step 2: owner #1045 7374417532 E2)
    assert final.entities[ORC_ID].task.payload == {}


def test_no_rejection_is_recorded_for_the_killed_bodys_queued_attack():
    state = _with_orc(_killer_goes_first(_force_lethal_attack(_compile_world())), task=_attack(GOBLIN_ID))
    final = _tick(state)
    _assert_orc_killed(final)
    assert _rejection_count(final, "TARGET_INVALID") == 0, dict(final.rejection_registry)


def test_a_hit_is_kept_when_the_victim_action_is_rejected_for_readiness():
    """Readiness branch, at the phase: actor 1 hits actor 2 (alive, not ready, with an ATTACK of its own queued).
    The hit merged for actor 2 earlier in the pass must survive the readiness rejection of its action. A lethal hit
    cannot reach this branch (a dead working body fails legality first), so the hit is non-lethal. Through the kernel
    the readiness gate filters a not-ready actor before the phase, so the phase is driven directly."""
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction, ReasonCode
    from src.core.state import AuthoritativeState
    from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
    from src.engine.pipeline_phases.actions import ActionRoutingPhase

    def body(eid, pos, faction, readiness):
        return (V2EntityBuilder(eid).kind("monster").location(*pos)
                .combat(hp=500, max_hp=500, alive=True, readiness=readiness, attack_range=1)
                .lifecycle(active=True).identity(faction=faction).build())

    def act(eid, target):
        return EntityUpdate(entity_id=eid, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": target}))

    state = AuthoritativeState(tick=1, seed=42, entities={
        1: body(1, (10.0, 10.0), Faction.HERO_GUILD, 100.0), 2: body(2, (10.0, 11.0), Faction.MONSTER_HORDE, 0.0)})
    refined = ActionRoutingPhase.route(state, StateUpdate(entity_updates={1: act(1, 2), 2: act(2, 1)}))
    victim = refined.entity_updates[2]
    assert victim.combat is not None and victim.combat.hp_delta < 0, "the hit merged for the victim must be kept"
    assert victim.task.payload_set.get("outcome") == "FAILURE"
    assert victim.task.payload_set.get("reason") == ReasonCode.INSUFFICIENT_READINESS.value
    assert refined.rejections_delta.get(ReasonCode.INSUFFICIENT_READINESS.value) == 1


def test_a_hit_is_kept_when_the_victim_action_returns_no_update_for_itself(monkeypatch):
    """No-self-update branch (the third write): actor 1's action merges a hit onto actor 2, then actor 2's own action
    returns no update for actor 2, so only its task is annotated. The merged hit must survive that write.
    Inspected: no real action was found that yields no self-update for a legal, ready actor, so the action
    dispatch is stubbed (SimulationDomainLogic.execute_action), the same seam the phase calls."""
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import AuthoritativeState
    from src.core.update_models.combat import CombatUpdate
    from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
    from src.engine.domain_logic import SimulationDomainLogic
    from src.engine.pipeline_phases.actions import ActionRoutingPhase

    def body(eid, pos, faction):
        return (V2EntityBuilder(eid).kind("monster").location(*pos)
                .combat(hp=500, max_hp=500, alive=True, readiness=100.0, attack_range=1)
                .lifecycle(active=True).identity(faction=faction).build())

    def act(eid, target):
        return EntityUpdate(entity_id=eid, task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set={"action": "ATTACK", "target_id": target}))

    hit = CombatUpdate(hp_delta=-7)

    def stub(entity, payload=None, current_tick=0, neighbor_view=None, context=None):
        if entity.id == 1:
            return {1: EntityUpdate(entity_id=1), 2: EntityUpdate(entity_id=2, combat=hit)}
        return {}

    monkeypatch.setattr(SimulationDomainLogic, "execute_action", staticmethod(stub))
    state = AuthoritativeState(tick=1, seed=42, entities={
        1: body(1, (10.0, 10.0), Faction.HERO_GUILD), 2: body(2, (10.0, 11.0), Faction.MONSTER_HORDE)})
    refined = ActionRoutingPhase.route(state, StateUpdate(entity_updates={1: act(1, 2), 2: act(2, 1)}))
    victim = refined.entity_updates[2]
    assert victim.combat is not None and victim.combat.hp_delta == -7, "the hit merged for actor 2 must be kept"
    assert victim.task is not None and victim.task.payload_set.get("outcome") == "FAILURE", "only the task is annotated"
