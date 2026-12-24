"""What left a carried stack or a body is read from the item's TOTAL before and after the tick, summed over every stack
(TCK-20261223-A-MEAL-FROM-FOOD-HELD-IN-TWO-STACKS-IS-RECORDED-WITH-NO-SOURCE).

Before, each stack before the tick was compared with the total after it, so food held in two stacks (5 + 3, then 5 + 2) returned nothing: the cause
record wrote a meal with no source and the run ledger's diet check missed a forbidden meal.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence

import pytest

from src.ai.goals.kind_group import kind_group
from src.core.state import CorpseState, ItemStack
from src.observability.run_ledger import RunLedger
from src.observability.tick_facts import items_that_left
from tests.unit.observability.test_starvation_death_record import WHO, _at_tick, _world


def _stacks(*pairs: Any) -> List[ItemStack]:
    return [ItemStack(item_id=item_id, quantity=quantity) for item_id, quantity in pairs]


def _carrier(items: List[ItemStack]) -> Any:
    return SimpleNamespace(id=WHO, inventory=SimpleNamespace(items=items))


def _carried(before: List[ItemStack], after: List[ItemStack]) -> List[str]:
    prior = SimpleNamespace(entities={WHO: _carrier(before)}, corpses={})
    return items_that_left(prior, SimpleNamespace(entities={}, corpses={}), _carrier(after), "CARRIED_FOOD", None)


def _corpse(cid: int, items: List[ItemStack]) -> CorpseState:
    return CorpseState(id=cid, original_entity_id=cid, position=(0.0, 0.0), decay_tick=10**6, items=items)


def _from_body(before: List[ItemStack], after: Optional[List[ItemStack]]) -> List[str]:
    prior = SimpleNamespace(entities={}, corpses={7: _corpse(7, before)})
    current = SimpleNamespace(entities={}, corpses={7: _corpse(7, after)} if after is not None else {})
    return items_that_left(prior, current, _carrier([]), "CORPSE_FOOD", 7)


@pytest.mark.parametrize(("before", "after", "left"), [
    (_stacks(("wild_berries", 3)), _stacks(("wild_berries", 2)), ["wild_berries"]),
    (_stacks(("wild_berries", 5), ("wild_berries", 3)), _stacks(("wild_berries", 5), ("wild_berries", 2)), ["wild_berries"]),
    (_stacks(("wild_berries", 1), ("wild_berries", 1)), _stacks(("wild_berries", 1)), ["wild_berries"]),
], ids=["one_stack", "two_stacks_one_falls", "two_stacks_one_goes"])
def test_a_carried_food_that_fell_in_total_is_returned_once(before: List[ItemStack], after: List[ItemStack], left: List[str]) -> None:
    """One stack falling, one of two stacks falling and one of two stacks going all return the food once."""
    assert _carried(before, after) == left


def test_stacks_that_only_moved_between_them_or_grew_return_nothing() -> None:
    """Stacks merged with the same total, or a total that grew, are not a meal."""
    assert _carried(_stacks(("wild_berries", 5), ("wild_berries", 3)), _stacks(("wild_berries", 8))) == []
    assert _carried(_stacks(("wild_berries", 2)), _stacks(("wild_berries", 2), ("wild_berries", 1))) == []


def test_every_item_whose_total_fell_is_returned_in_first_held_order() -> None:
    """Several items: each whose total fell is returned once, in the order first held; an item whose total held is not."""
    before = _stacks(("travel_ration", 2), ("wild_berries", 1), ("travel_ration", 1), ("bread", 4))
    after = _stacks(("bread", 4), ("travel_ration", 1))
    assert _carried(before, after) == ["travel_ration", "wild_berries"]


def test_a_body_with_two_stacks_of_meat_that_lost_meat_returns_it_once() -> None:
    """A corpse with meat in two stacks: a partly eaten stack, and a body eaten whole, both return the meat once."""
    assert _from_body(_stacks(("raw_meat", 4), ("raw_meat", 2)), _stacks(("raw_meat", 4), ("raw_meat", 1))) == ["raw_meat"]
    assert _from_body(_stacks(("raw_meat", 4), ("raw_meat", 2)), None) == ["raw_meat"]  # eaten whole: the body is gone


def _holding(state: Any, items: Sequence[ItemStack]) -> Any:
    e = state.entities[WHO]
    cur = replace(state)
    object.__setattr__(cur, "entities", {WHO: replace(e, inventory=replace(e.inventory, items=list(items)))})
    return cur


def _diet_breaches(prior: Any, current: Any) -> Dict[str, int]:
    RunLedger.reset_run_state()
    RunLedger.configure(True)
    try:
        result = SimpleNamespace(source_kind="CARRIED_FOOD", accepted=True, source_id="x")
        update = SimpleNamespace(entity_updates={WHO: SimpleNamespace(intent_results=[result], resource_transfers=[])}, entities_add=[],
                                 entity_spawn_sources={}, world_events_add=[])
        RunLedger.observe(prior, current, update)
        return RunLedger.tally_event().payload["diet_breaches"]
    finally:
        RunLedger.reset_run_state()


def test_the_diet_check_sees_a_forbidden_food_eaten_from_one_of_two_stacks() -> None:
    """A meat-only body eating plant food from one of two stacks is counted as a diet breach."""
    wolf = _at_tick(_world(species="wolf"), 10)
    prior = _holding(wolf, _stacks(("wild_berries", 5), ("wild_berries", 3)))
    current = _holding(wolf, _stacks(("wild_berries", 5), ("wild_berries", 2)))
    assert _diet_breaches(prior, current) == {f"{kind_group(wolf.entities[WHO])}|CARRIED_FOOD|wild_berries": 1}


def test_the_diet_check_ignores_an_in_diet_food_eaten_from_one_of_two_stacks() -> None:
    """The same two-stack meal of food in the diet is not a breach."""
    wolf = _at_tick(_world(species="wolf"), 10)
    assert _diet_breaches(_holding(wolf, _stacks(("raw_meat", 5), ("raw_meat", 3))), _holding(wolf, _stacks(("raw_meat", 5), ("raw_meat", 2)))) == {}
