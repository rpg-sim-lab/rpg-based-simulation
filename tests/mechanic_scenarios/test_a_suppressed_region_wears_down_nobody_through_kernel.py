"""A suppressed region changes no body's attack, defence, speed or readiness (TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT).

Every region of one world is given an owner and switched to suppressed; the control is the same world, owner and all, with suppression off.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.kind_group import is_person
from src.core.enums import Faction
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("world"), pytest.mark.level("mechanic_scenario")]

OWNER = Faction(1)  # its people and beasts are the defenders; factions 2 and 3 are strangers
TICKS = 25  # past two town passes and, at tick 0, the readiness drain's first chance


def _owned(suppressed: bool):
    def stage(state):
        return replace(state, regions={r_id: replace(r, owner_faction_id=OWNER, suppression_active=suppressed) for r_id, r in state.regions.items()})
    return stage


def _switched(state, suppressed: bool) -> bool:
    return all(r.suppression_active is suppressed for r in state.regions.values())


def _check(state, arm: Arm) -> bool:
    kinds = {(e.identity.faction != OWNER, is_person(e)) for e in state.entities.values()}
    assert kinds == {(True, True), (True, False), (False, True), (False, False)}, "stranger and defender, person and not"
    return _switched(state, arm == "treatment") and all(r.owner_faction_id == OWNER for r in state.regions.values())


def _stats(state):
    return {e.id: (e.combat.atk, e.combat.def_stat, e.combat.speed, e.combat.readiness) for e in state.entities.values()}


def test_attack_defence_speed_and_readiness_are_as_outside_for_every_body():
    run = run_with_control(lambda: compile_world("frontier_living_world"), ticks=TICKS, observe=_stats, trace=_stats,
                           stage_treatment=_owned(True), stage_control=_owned(False), check_setup=_check)
    assert _switched(run.treatment.final_state, True) and _switched(run.control.final_state, False), "suppression stayed as staged"
    assert run.treatment.trace == run.control.trace
