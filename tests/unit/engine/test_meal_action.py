"""TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (B3): the edges of a meal held as an action: two bodies at one carcass, an eater and a looter, one meal per tick, two units of food, an empty bar, a lodger
and the load check. Every step runs through `BodyActionPhase.run`; what it gives is resolved by `ResourceTransactionSystem`."""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.content.action_schema import ActionContentError
from src.content.actions import action_ticks
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.busy import ENDED_ACTION_KEY
from src.core.lodging_rules import keeps_lodging
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, CorpseState
from src.core.updates import EntityUpdate, StateUpdate, TaskUpdate
from src.engine.economy import ResourceTransactionSystem
from src.engine.pipeline_phases.body_actions import BodyActionPhase

CORPSE_ID = 1000007
MEAT = "raw_meat"


def _body(eid: int, *, items=(), pos=(10.0, 10.0), readiness=100.0):
    body = (V2EntityBuilder(eid).kind("human").location(*pos).combat(hp=100, max_hp=100, alive=True, readiness=readiness).lifecycle(active=True).biological(hunger=90.0).build())
    return replace(body, inventory=replace(body.inventory, items=list(items)))


def _state(*bodies, meat: int = 0):
    corpses = {CORPSE_ID: CorpseState(id=CORPSE_ID, original_entity_id=77, position=(10.0, 11.0), items=[ItemStack(MEAT, meat)], decay_tick=10_000)} if meat else {}
    return AuthoritativeState(tick=5, seed=1, entities={b.id: b for b in bodies}, corpses=corpses)


def _asks(**by_body) -> StateUpdate:
    return StateUpdate(entity_updates={int(k[1:]): EntityUpdate(entity_id=int(k[1:]), task=TaskUpdate(work_kind_set="ENTITY_ACT", payload_set=payload)) for k, payload in by_body.items()})


def _begin(state, asks: StateUpdate):
    """``state`` with the records the asked acts began, and the update of that tick."""
    out = BodyActionPhase.run(state, asks)
    entities = dict(state.entities)
    for eid, upd in out.entity_updates.items():
        if upd.action is not None and upd.action.set_record is not None:
            entities[eid] = replace(entities[eid], action=upd.action.set_record)
    return replace(state, entities=entities), out


def _at(state, tick: int) -> StateUpdate:
    return BodyActionPhase.run(replace(state, tick=tick), StateUpdate())


def _transfers(out: StateUpdate, eid: int) -> list:
    upd = out.entity_updates.get(eid)
    return [] if upd is None else list(upd.resource_transfers)


AT_CORPSE = {"action": "EAT", "corpse_id": CORPSE_ID}


def test_two_units_feed_both_eaters_of_one_carcass():
    state, _ = _begin(_state(_body(1), _body(2), meat=2), _asks(e1=AT_CORPSE, e2=AT_CORPSE))
    out = _at(state, state.entities[1].action.until_tick)

    assert [len(_transfers(out, eid)) for eid in (1, 2)] == [1, 1]
    resolved = ResourceTransactionSystem.resolve_all(state, out)
    assert all(r.accepted for eid in (1, 2) for r in resolved.entity_updates[eid].intent_results)


def test_one_unit_feeds_the_lower_id_of_two_who_began_together_and_wakes_the_other_with_the_reason():
    state, _ = _begin(_state(_body(1), _body(2), meat=1), _asks(e1=AT_CORPSE, e2=AT_CORPSE))
    out = _at(state, state.entities[1].action.until_tick)

    assert len(_transfers(out, 1)) == 1 and not _transfers(out, 2)
    assert out.entity_updates[2].task.payload_set == {ENDED_ACTION_KEY: "target_gone"}
    assert out.entity_updates[2].navigation.failure_reason is not None


def test_one_unit_feeds_the_eater_who_began_earlier_whatever_its_id():
    first, _ = _begin(_state(_body(1), _body(2), meat=1), _asks(e2=AT_CORPSE))
    both, _ = _begin(replace(first, tick=first.tick + 3), _asks(e1=AT_CORPSE))
    out = _at(both, both.entities[2].action.until_tick)

    assert len(_transfers(out, 2)) == 1 and not _transfers(out, 1)


def test_a_looter_gets_what_the_eater_of_the_same_tick_leaves():
    first, _ = _begin(_state(_body(1), _body(2), meat=2), _asks(e1=AT_CORPSE))
    eaten_at = first.entities[1].action.until_tick
    both, _ = _begin(replace(first, tick=eaten_at - action_ticks("loot", first.entities[2].attributes) + 1), _asks(e2={"action": "INTERACT", "target_id": CORPSE_ID}))
    assert both.entities[2].action.until_tick == eaten_at
    out = _at(both, eaten_at)

    (meal,), (loot,) = _transfers(out, 1), _transfers(out, 2)
    assert sum(s.quantity for s in meal.items_remove) == 1 and sum(s.quantity for s in loot.items_add) == 1
    resolved = ResourceTransactionSystem.resolve_all(both, out)
    assert all(r.accepted for eid in (1, 2) for r in resolved.entity_updates[eid].intent_results)


def test_a_body_eats_one_meal_at_a_time_and_two_units_are_two_meals():
    body = _body(1, items=[ItemStack("wild_berries", 2)])
    state, _ = _begin(_state(body), _asks(e1={"action": "EAT"}))
    record = state.entities[1].action
    assert record.until_tick - record.since_tick + 1 == action_ticks("eat", body.attributes)
    again = BodyActionPhase.run(replace(state, tick=state.tick + 1), _asks(e1={"action": "EAT"})).entity_updates[1]
    assert (again.action is None or again.action.set_record is None) and not again.resource_transfers, "no second meal beside the first"
    (meal,) = _transfers(_at(state, record.until_tick), 1)
    assert sum(s.quantity for s in meal.items_remove) == 1


def test_an_empty_bar_does_not_keep_a_body_from_eating():
    state, _ = _begin(_state(_body(1, items=[ItemStack("wild_berries", 1)], readiness=0.0)), _asks(e1={"action": "EAT"}))

    assert state.entities[1].action is not None


def test_the_end_of_a_meal_alone_puts_no_lodger_out_of_bed():
    assert keeps_lodging("ENTITY_ACT", {ENDED_ACTION_KEY: "action_ended"})
    assert not keeps_lodging("ENTITY_ACT", {})  # control: a rest that ended leaves an empty task, and the lodger goes


@pytest.mark.parametrize("named", [None, "repair"], ids=["no_row", "a_row_of_another_sort"])
def test_a_food_item_without_a_consume_row_stops_the_load(tmp_path: Path, named: str | None) -> None:
    real, root = Path("data/content"), tmp_path / "content"
    shutil.copytree(real, root)
    items = yaml.safe_load((real / "world/items.yaml").read_text(encoding="utf-8"))
    (root / "world/items.yaml").write_text(yaml.safe_dump([{**i, "used_by_action": named} if i["id"] == "wild_berries" else i for i in items]), encoding="utf-8")

    with pytest.raises(ActionContentError, match=r"world/items\.yaml: row 'wild_berries'"):
        CatalogRepository(root).load_all()
