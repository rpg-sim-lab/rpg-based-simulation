"""A looter with a nearly full bag takes what fits and the rest stays on the body; nobody then channels on a rest it cannot carry
(TCK-20261225-A-LOOTER-TAKES-WHAT-FITS-FROM-A-CORPSE-AND-THE-REST-STAYS).

A human and a wolf each have one free slot and stand on a corpse of their own holding wood 7, 8 and 13 (28; a stack holds 20) and 5 coin, the loot channel one tick from done.
Each takes 20 wood and the coin, 8 stay, and for the 50 ticks after it no body channels on either corpse. The control switches the fitted take back to all-or-nothing:
both get no wood.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.core.state import CorpseState, InteractionComponent, InventoryComponent
from tests.helpers.act_proposal_scenes import tuples, with_task
from tests.helpers.entities import stack
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

CORPSES = {"human": 1000998, "wolf": 1000999}
GOODS = [stack("wood", 7), stack("wood", 8), stack("wood", 13)]
COIN = 5


def _scene():
    state = compile_world("frontier_living_world")
    bodies, corpses = {}, {}
    for kind, corpse_id in CORPSES.items():
        body = tuples(next(e for e in state.entities.values() if e.kind == kind and e.navigation.lodged_in is None))
        tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
        body = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[], lodged_in=None),
                       inventory=InventoryComponent(items=[stack("iron_ore", 1)], max_slots=2),
                       interaction=InteractionComponent(target_node_id=corpse_id, progress=9, start_tick=0, kind="corpse"))
        bodies[body.id] = with_task(body, {"action": "EAT", "reason": "EAT_AT_CORPSE", "corpse_id": corpse_id})
        corpses[corpse_id] = CorpseState(id=corpse_id, original_entity_id=corpse_id - 1000000, position=tile, items=list(GOODS), decay_tick=10_000, gold=COIN)
    return replace(state, entities=bodies, corpses=corpses, ground_items={}, resource_nodes={})


def _check(state, arm: Arm) -> bool:
    assert sorted(e.kind for e in state.entities.values()) == ["human", "wolf"]
    for body in state.entities.values():
        corpse = state.corpses[body.interaction.target_node_id]
        assert body.navigation.position == corpse.position and body.interaction.progress == 9, "one tick from done, on the corpse"
        assert body.inventory.max_slots - len(body.inventory.items) == 1, "one free slot"
    assert all(sum(s.quantity for s in c.items) == 28 and c.gold == COIN for c in state.corpses.values())
    return True


@contextmanager
def _all_or_nothing():
    """The rule off: a bag that cannot take everything takes nothing."""
    from src.core import conservation
    from src.core.inventory import what_fits
    from src.engine import carcass

    def whole_or_none(bag, stacks):
        fitted = what_fits(bag, stacks)
        return fitted if sum(s.quantity for s in fitted) == sum(s.quantity for s in stacks) else []

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(conservation, "what_fits", whole_or_none)
        patch.setattr(carcass, "what_fits", whole_or_none)
        yield


def _channelling(state):
    return sorted(e.id for e in state.entities.values() if e.interaction.target_node_id in CORPSES.values())


def _wood(holder) -> int:
    return sum(s.quantity for s in holder.items if s.item_id == "wood")


def test_each_looter_takes_the_units_that_fit_and_nobody_channels_on_the_rest():
    run = run_with_control(_scene, ticks=51, observe=lambda s: s, stage_treatment=lambda s: s, control_rule_off=_all_or_nothing,
                           check_setup=_check, trace=_channelling)

    took = run.treatment.final_state
    for body in took.entities.values():
        assert (_wood(body.inventory), body.inventory.gold) == (20, COIN), body.kind
    assert [(_wood(c), c.gold, c.decay_tick) for c in took.corpses.values()] == [(8, 0, 10_000)] * 2
    assert run.treatment.trace[1:] == ([],) * 50, "no body channels on a rest it cannot carry"

    refused = run.control.final_state
    assert [_wood(e.inventory) for e in refused.entities.values()] == [0, 0]
    assert [_wood(c) for c in refused.corpses.values()] == [28, 28]
