"""Does the dispatch gate (``src/engine/domain/action_router.py``) withhold a real, held ATTACK that the
attacker's held intent does not permit? The gate read the combat posture until the scored brain replaced it;
combat_engagement still records the posture, which no longer withholds anything.

World: data/worlds/mechanic_scenario_combat_judgement_withdrawal/ -- real, compiled, catalog-driven content
(goblin_scout vs orc_warchief), not a synthetic fixture.

Differential design: the same forced ATTACK dispatch runs with only the precondition the gate reads changed --
a held FLEE from the orc (withheld), and no held intent at all (dispatched).
"""
import os
from dataclasses import replace

import pytest

from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from src.engine.kernel import Kernel
from src.config.profiles import PROD_SMALL
from src.platform.rng import DeterministicRNG
from src.engine.domain.combat_actions import CombatActions
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.state import TaskComponent
from tests.helpers.kernel_pinning import PinnedNormalGovernor

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN_ID = 1
ORC_ID = 2
SEED = 42


def _compile_world():
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def _stage_forced_attack(state, *, held: HeldAction | None):
    """Forces the goblin's task to a pending ATTACK against the orc, at melee range, bypassing the tactical
    decision entirely, which isolates the router's per-attack checkpoint. ``held=None`` stages no held intent."""
    goblin = state.entities[GOBLIN_ID]
    orc = state.entities[ORC_ID]
    intent = None if held is None else HeldIntent(held, IntentSubject(SubjectKind.BODY, (ORC_ID,)), 0)

    goblin = replace(
        goblin,
        navigation=replace(goblin.navigation, position=(0.0, 0.0)),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": ORC_ID}, held_intent=intent),
    )
    orc = replace(orc, navigation=replace(orc.navigation, position=(1.0, 0.0)))

    new_entities = dict(state.entities)
    new_entities[GOBLIN_ID] = goblin
    new_entities[ORC_ID] = orc
    object.__setattr__(state, "entities", new_entities)
    return state


def _run_one_tick_and_count_goblin_attacks(state) -> int:
    orig_attack = CombatActions.execute_attack
    calls = []

    def wrapped(entity, payload, current_tick, neighbor_view, context_arg):
        calls.append(entity.id)
        return orig_attack(entity, payload, current_tick, neighbor_view, context_arg)

    CombatActions.execute_attack = staticmethod(wrapped)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True}, governor=PinnedNormalGovernor())
    try:
        kernel.tick_once()
    finally:
        kernel.shutdown()
        CombatActions.execute_attack = staticmethod(orig_attack)

    return sum(1 for eid in calls if eid == GOBLIN_ID)


def test_the_gate_withholds_a_real_attack_while_the_body_holds_flight():
    state = _stage_forced_attack(_compile_world(), held=HeldAction.FLEE)

    goblin_attacks = _run_one_tick_and_count_goblin_attacks(state)

    assert goblin_attacks == 0, f"the router let a fleeing goblin swing {goblin_attacks} time(s)"


def test_the_gate_does_not_withhold_when_no_intent_is_held():
    """The differential half: without this the first test could pass because legality or readiness blocked the attack."""
    state = _stage_forced_attack(_compile_world(), held=None)

    goblin_attacks = _run_one_tick_and_count_goblin_attacks(state)

    assert goblin_attacks > 0, "the staged attack did not run with no held intent: the staging blocks it, not the gate"
