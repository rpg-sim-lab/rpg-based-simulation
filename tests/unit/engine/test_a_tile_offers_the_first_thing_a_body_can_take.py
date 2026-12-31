"""A tile offers a body the first thing on it that the body can take (TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE):
the node, then the ground items newest drop first (within one tick the purse before the items, then the higher id), then the corpses."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.action_record import ActionClearReason, ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import InventoryComponent
from src.core.state import AuthoritativeState, CorpseState, GroundItemState, ItemStack, ResourceNodeState
from src.core.updates import StateUpdate
from src.config.profiles import HardwareClass, RuntimeProfile
from src.engine.checkpoint import CanonicalStateHasher
from src.engine.executor import LocalSequentialExecutor
from src.engine.interaction import UNKNOWN_ITEM_REJECTION_KEY, InteractionSystem
from src.engine.kernel import Kernel
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.spatial_query import SpatialQueryService
from src.engine.tile_offer import first_takeable
from src.platform.rng import DeterministicRNG

TILE = (3.0, 3.0)
CORPSE = 1000999


def _body(room: bool = False):
    """Without room the one slot is full of iron ore, so only coin and more iron ore fit."""
    body = V2EntityBuilder(1).kind("human").location(*TILE).build()
    bag = InventoryComponent(items=[ItemStack("iron_ore", 1)]) if room else InventoryComponent(items=[ItemStack("iron_ore", 1)], max_slots=1)
    return replace(body, inventory=bag)


def _with(state, *, asks: int | None = None, works: ActionRecord | None = None):
    """``state`` with the body asking for ``asks``, or already running ``works``."""
    body = state.entities[1]
    payload = {} if asks is None else {"action": "INTERACT", "target_id": asks}
    body = replace(body, action=works, task=replace(body.task, work_kind="ENTITY_ACT", payload=payload))
    return replace(state, entities={1: body})


def _picking_up(target: int, until: int = 20) -> ActionRecord:
    return ActionRecord("pick_up", ActionTarget(TargetSort.GROUND_ITEM, target), since_tick=0, until_tick=until)


def _item(item_id: int, kind: str, tick: int, gold: int = 0, quantity: int = 1) -> GroundItemState:
    return GroundItemState(id=item_id, item_id=kind, quantity=quantity, position=TILE, gold=gold, dropped_tick=tick)


def _purse(item_id: int, tick: int) -> GroundItemState:
    return _item(item_id, "", tick, gold=7, quantity=0)


def _state(body, items=(), corpses=(), nodes=()) -> AuthoritativeState:
    return AuthoritativeState(tick=5, seed=42, entities={1: body}, ground_items={g.id: g for g in items},
                              corpses={c.id: c for c in corpses}, resource_nodes={n.id: n for n in nodes})


def _corpse(items=(), gold: int = 3, corpse_id: int = CORPSE) -> CorpseState:
    return CorpseState(id=corpse_id, original_entity_id=999, position=TILE, items=list(items), decay_tick=1000, gold=gold)


def _node(yields: str = "wood", charges: int = 3) -> ResourceNodeState:
    return ResourceNodeState(id=50, position=TILE, kind="tree", yields_item=yields, remaining_charges=charges, max_charges=3, respawn_cooldown=0, required_ticks=10)


def _offered(state) -> int | None:
    return first_takeable(state, state.entities[1], TILE)


@pytest.mark.parametrize(("state", "takeable"), [
    (_state(_body(), items=[_item(1, "wood", 1)]), False),
    (_state(_body(), items=[_item(1, "iron_ore", 1)]), True),
    (_state(_body(), items=[_item(1, "no_such_item", 1)]), False),
    (_state(_body(), nodes=[_node()]), False),
    (_state(_body(room=True), nodes=[_node(charges=0)]), False),
    (_state(_body(), corpses=[_corpse()]), True),
    (_state(_body(), corpses=[_corpse(items=[ItemStack("wood", 1)], gold=0)]), False),
    (_state(_body(), corpses=[_corpse(items=[ItemStack("wood", 1)])]), True),  # the wood stays; the coin can be taken
])
def test_can_take_agrees_with_the_action_step_and_writes_nothing(state, takeable) -> None:
    target = next(iter([*state.ground_items, *state.resource_nodes, *state.corpses]))

    assert InteractionSystem.can_take(state, state.entities[1], target) is takeable
    after = BodyActionPhase.run(_with(state, asks=target), StateUpdate())
    staged = after.entity_updates[1]
    assert (staged.action is not None and staged.action.set_record is not None) is takeable
    assert staged.task.payload_set == {}, "a request is taken up either way, so it is not asked again by itself"
    assert (UNKNOWN_ITEM_REJECTION_KEY in after.rejections_delta) is (state.ground_items.get(1) is not None and state.ground_items[1].item_id == "no_such_item")


def test_a_node_whose_yield_does_not_fit_is_skipped() -> None:
    assert _offered(_state(_body(), nodes=[_node()], items=[_item(1, "iron_ore", 1)])) == 1
    assert _offered(_state(_body(room=True), nodes=[_node()], items=[_item(1, "iron_ore", 1)])) == 50


def test_items_are_offered_newest_drop_first_then_the_purse_then_the_higher_id_whatever_the_insertion_order() -> None:
    goods = [_item(1, "iron_ore", 4), _item(9, "iron_ore", 2), _item(3, "iron_ore", 4), _purse(2, 4), _purse(8, 2)]
    for order in (goods, list(reversed(goods))):
        assert [g.id for g in SpatialQueryService.get_ground_items_at(_state(_body(), items=order), TILE)] == [2, 3, 1, 8, 9]


def test_an_item_that_does_not_fit_hides_neither_older_items_nor_the_corpse() -> None:
    newest = _item(2, "wood", 9)
    assert _offered(_state(_body(), items=[_item(1, "iron_ore", 1), newest], corpses=[_corpse()])) == 1
    assert _offered(_state(_body(), items=[newest], corpses=[_corpse()])) == CORPSE


def test_a_corpse_that_does_not_fit_does_not_hide_another() -> None:
    full, coin = _corpse(items=[ItemStack("wood", 1)], gold=0, corpse_id=1000002), _corpse(corpse_id=1000001)
    assert _offered(_state(_body(), corpses=[coin, full])) == 1000001


def test_a_running_take_keeps_its_thing_when_a_newer_item_lands() -> None:
    old, new = _item(1, "iron_ore", 1), _item(2, "iron_ore", 9)
    assert _offered(_state(_body(), items=[old, new])) == 2

    after = BodyActionPhase.run(_with(_state(_body(), items=[old, new]), works=_picking_up(1)), StateUpdate())

    assert 1 not in after.entity_updates


def test_a_running_take_whose_thing_no_longer_fits_stops() -> None:
    state = _with(_state(_body(), items=[_item(1, "wood", 1)]), works=_picking_up(1))

    assert BodyActionPhase.run(state, StateUpdate()).entity_updates[1].action.clear_reason is ActionClearReason.BAG_FULL


def test_nothing_takeable_is_offered() -> None:
    state = _state(_body(), items=[_item(1, "wood", 1)], corpses=[_corpse(items=[ItemStack("wood", 1)], gold=0)])

    assert _offered(state) is None


def test_the_offer_is_the_same_after_the_items_are_rebuilt_from_the_canonical_record() -> None:
    """An older purse and a newer item: the order reads `dropped_tick`, so the canonical record has to carry it for items too."""
    state = _state(_body(), items=[replace(_item(1, "iron_ore", 9), source_entity_id=4), _purse(1000005, 2)])
    saved = CanonicalStateHasher.to_canonical_data(state)["ground_items"]
    restored = replace(state, ground_items={int(k): GroundItemState(**{**v, "position": tuple(v["position"])}) for k, v in saved.items()})

    assert restored.ground_items == state.ground_items
    assert _offered(restored) == _offered(state) == 1


def test_sequential_and_concurrent_runs_hash_the_same_with_two_items_on_one_tile() -> None:
    body = _body()
    body = replace(body, combat=replace(body.combat, readiness=100.0))
    state = _state(body, items=[_item(1, "iron_ore", 1), _item(2, "wood", 9)])
    state = _with(state, works=_picking_up(_offered(state), until=state.tick))
    profile = RuntimeProfile(name="TILE_OFFER", hardware_class=HardwareClass.CLASS_B, max_ram_mb=1024, max_cpu_percent=100.0, max_worker_count=0,
                             max_queue_depth=100, max_replay_buffer_kb=1024, max_observability_budget_percent=10.0, max_tick_budget_ms=1000.0)

    finals = []
    for kernel in (Kernel(profile, state, DeterministicRNG(42), executor=LocalSequentialExecutor()),
                   Kernel(profile.model_copy(update={"max_worker_count": 4}), state, DeterministicRNG(42))):
        try:
            kernel.tick_once()
            finals.append((set(kernel.state.ground_items), CanonicalStateHasher.get_hash(kernel.state)))
        finally:
            kernel.shutdown()

    assert finals[0] == finals[1]
    assert finals[0][0] == {2}, "the older item was taken, so the offer really ran"
