"""A carcass taken from on the tick it decays still leaves on that tick; what the takers did not take goes with it
(TCK-20261022-A-CARCASS-EATEN-ON-ITS-DECAY-TICK-STILL-DECAYS-ON-TIME).

A wolf eats at one corpse and a human loots another on the tick both decay. Each holds 3 raw meat, the looted one wood besides, and the looter has one free slot.
After that tick both bodies are gone, the eater has had its meal and the looter its take. The control switches the put-back guard off in the apply
step: both part-taken bodies are still there a tick later.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.state import CorpseState, InventoryComponent
from tests.helpers.act_proposal_scenes import tuples
from tests.helpers.entities import stack
from tests.helpers.meal import on_last_tick
from tests.helpers.scenario import Arm, compile_world, run_with_control

pytestmark = [pytest.mark.domain("resource"), pytest.mark.level("mechanic_scenario")]

EATEN, LOOTED = 1000998, 1000999
MEAT = 3


def _scene():
    state = compile_world("frontier_living_world")
    bodies, corpses = {}, {}
    for kind, corpse_id in (("wolf", EATEN), ("human", LOOTED)):
        body = tuples(next(e for e in state.entities.values() if e.kind == kind and e.navigation.lodged_in is None))
        tile = (float(int(body.navigation.position[0])), float(int(body.navigation.position[1])))
        body = replace(body, navigation=replace(body.navigation, position=tile, target=tile, path=[], lodged_in=None),
                       biological=replace(body.biological, hunger=90.0 if corpse_id == EATEN else 0.0))  # the looter is not hungry, so it loots rather than eats
        if corpse_id == EATEN:
            body = on_last_tick(state, body, ActionTarget(TargetSort.CORPSE, corpse_id))
            goods = [stack("raw_meat", MEAT)]
        else:
            body = replace(body, inventory=InventoryComponent(items=[stack("iron_ore", 1)], max_slots=2),
                           action=ActionRecord("loot", ActionTarget(TargetSort.CORPSE, corpse_id), since_tick=state.tick, until_tick=state.tick))
            goods = [stack("raw_meat", MEAT), stack("wood", 20)]
        bodies[body.id] = body
        corpses[corpse_id] = CorpseState(id=corpse_id, original_entity_id=corpse_id - 1000000, position=tile, items=goods, decay_tick=state.tick + 1)
    return replace(state, entities=bodies, corpses=corpses, ground_items={}, resource_nodes={})


def _check(state, arm: Arm) -> bool:
    assert sorted(e.kind for e in state.entities.values()) == ["human", "wolf"]
    assert [c.decay_tick - state.tick for c in state.corpses.values()] == [1, 1], "both reach their decay tick on the first tick"
    return True


@contextmanager
def _put_back():
    """The rule off: the apply step puts a shrunk body back whatever its tick."""
    from src.engine import apply_plan

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(apply_plan, "decays_this_tick", lambda corpse, tick: False)  # the decay step's own removal still runs
        yield


def _held(state, kind, item) -> int:
    return sum(s.quantity for e in state.entities.values() if e.kind == kind for s in e.inventory.items if s.item_id == item)


def test_a_part_taken_carcass_leaves_on_its_decay_tick():
    run = run_with_control(_scene, ticks=1, observe=lambda s: s, stage_treatment=lambda s: s, control_rule_off=_put_back, check_setup=_check)

    after = run.treatment.final_state
    assert after.corpses == {}
    assert next(e for e in after.entities.values() if e.kind == "wolf").biological.hunger < 90.0, "the wolf had its meal"
    assert (_held(after, "human", "raw_meat"), _held(after, "human", "wood")) == (MEAT, 0), "the looter's one free slot takes the food"
    assert [(g.item_id, g.quantity) for g in after.ground_items.values()] == [("wood", 20)], "the rest lies where the body was, once"
    assert set(run.control.final_state.corpses) == {EATEN, LOOTED}
