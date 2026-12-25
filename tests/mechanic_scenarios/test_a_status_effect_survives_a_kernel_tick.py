"""The kernel keeps the read-only view of each body, so a status effect the view drops is gone from the world.

One body with a status effect stands in a small built world, with the real kernel and default flags. The view rebuilds the combat part when wounds or scars is still a list; the control holds both as tuples, which the view has always carried.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.state import AuthoritativeState, StatusEffectState
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import Arm, run_with_control

pytestmark = [pytest.mark.domain("substrate"), pytest.mark.level("mechanic_scenario")]

BODY = 1
EFFECT = StatusEffectState(kind="stunned", source="test", expires_tick=1000)


def _world(**still_a_list: list) -> AuthoritativeState:
    body = make_entity(BODY, kind="goblin", pos=(5.0, 0.0))
    body = replace(body, combat=replace(body.combat, **{"wounds": (), "scars": (), **still_a_list}, status_effects=[EFFECT]))
    return make_state(entities=(body,), tick=1, seed=42, world_time=DAY_WORLD_TIME)


def _both_already_tuples(state: AuthoritativeState) -> AuthoritativeState:
    body = state.entities[BODY]
    return replace(state, entities={BODY: replace(body, combat=replace(body.combat, wounds=(), scars=()))})


def _effects(state: AuthoritativeState) -> tuple:
    return tuple(state.entities[BODY].combat.status_effects)


@pytest.mark.parametrize("still_a_list", ["wounds", "scars"])
def test_a_status_effect_outlives_the_read_only_view_the_kernel_keeps(still_a_list):
    def check_setup(state: AuthoritativeState, arm: Arm) -> bool:
        assert isinstance(getattr(state.entities[BODY].combat, still_a_list), list) is (arm == "treatment"), "the view rebuilds the body in the treatment only"
        assert _effects(state) == (EFFECT,)
        return True

    result = run_with_control(lambda: _world(**{still_a_list: []}), ticks=3, observe=_effects, trace=_effects, stage_treatment=lambda state: state, stage_control=_both_already_tuples, check_setup=check_setup)

    assert result.treatment.trace == result.control.trace == ((EFFECT,),) * 3
