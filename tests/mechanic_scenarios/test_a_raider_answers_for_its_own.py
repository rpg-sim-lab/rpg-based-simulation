"""Kinds with a shipped `defend_weight` set out to help their own, through the real kernel
(TCK-20261222-EVERY-ARCHETYPE-DECLARES-HOW-STRONGLY-IT-ANSWERS-A-REPORTED-ATTACK).

A guard is hitting a goblin raider, or a wolf. A second body of the same archetype stands beyond sight and inside hearing. It runs at the shipped weight;
the control differs only in that weight being 0.

The fight is already on: the guard hit the victim the tick before and holds an attack task on it."""
import contextlib
import dataclasses

import pytest

from src.content.warmup import ContentWarmupService
from src.engine.behavior_consumers import get_catalog
from tests.helpers.entities import make_state
from tests.helpers.scenario import run_with_control
from tests.mechanic_scenarios.test_a_newborn_answers_for_its_own import (
    _compiled,
    _with_hit_record,
)
from tests.mechanic_scenarios.test_town_answers_an_attack import _answering_target

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, VICTIM, HOLDER = 1, 2, 3
VICTIM_AT = (1.0, 0.0)
TICKS = 25  # the holder reaches the victim within them; from tick 27 on the attacker is the holder's own foe, in both arms
HOLDER_AT = (13.0, 0.0)  # 12 tiles from the victim: beyond sight, inside hearing
KINDS = ("goblin_raider", "hungry_wolf")


def _weight_zero(archetype):
    """A rule-off for one arm. A kernel loads and installs its own catalog when it is built, so the weight is set right after that."""
    @contextlib.contextmanager
    def off():
        warmup = ContentWarmupService.warmup
        with pytest.MonkeyPatch.context() as patch:
            def warmup_then_zero(repo=None):
                warmup(repo)
                archetypes = get_catalog().entity_archetypes
                patch.setitem(archetypes, archetype, archetypes[archetype].model_copy(update={"defend_weight": 0.0}))

            patch.setattr(ContentWarmupService, "warmup", staticmethod(warmup_then_zero))
            yield

    return off


def _scene(archetype):
    attacker = _compiled(ATTACKER, "frontier_guard", (0.0, 0.0))
    victim = _compiled(VICTIM, archetype, VICTIM_AT)
    holder = _compiled(HOLDER, archetype, HOLDER_AT)
    # Pinned so the motive does not rest on the compiled draw.
    personality = dataclasses.replace(holder.identity.personality, bravery=0.5)
    holder = dataclasses.replace(holder, identity=dataclasses.replace(holder.identity, personality=personality))
    struck = dataclasses.replace(attacker.combat, last_attacker_id=VICTIM, last_hit_tick=0, last_hit_damage=1, last_hit_attackers=(VICTIM,), last_hit_damages=(1,))
    attacker = dataclasses.replace(attacker, combat=struck, task=dataclasses.replace(attacker.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": VICTIM}))
    attacker, victim = _with_hit_record(attacker, victim, taken=1), _with_hit_record(victim, attacker, dealt=1)
    return make_state(entities=[attacker, victim, holder], tick=1, seed=SEED, world_time=1200)


def _seen(state):
    """(heard of the attack on the victim, working on an answer, tiles from where the victim started)."""
    body = state.entities[HOLDER]
    x, y = body.navigation.position
    return (any(d.affected_id == VICTIM for d in body.cognition.memory.dangers), _answering_target(body) is not None,
            abs(x - VICTIM_AT[0]) + abs(y - VICTIM_AT[1]))


@pytest.mark.parametrize("archetype", KINDS)
def test_it_sets_out_for_its_own_and_at_weight_zero_it_hears_and_does_not(archetype):
    run = run_with_control(
        lambda: _scene(archetype), ticks=TICKS, observe=_seen, trace=_seen, seed=SEED, flags=FLAGS,
        stage_treatment=lambda state: state,
        check_setup=lambda state, arm: state.entities[HOLDER].identity.properties["archetype_id"] == archetype,
        control_rule_off=_weight_zero(archetype),
    )

    for arm in (run.treatment, run.control):
        assert any(heard for heard, _, _ in arm.trace), "the holder must hear of the attack, or this scenario shows nothing"
    assert any(answering for _, answering, _ in run.treatment.trace)
    assert not any(answering for _, answering, _ in run.control.trace)
    assert min(away for _, _, away in run.treatment.trace) < min(away for _, _, away in run.control.trace)
