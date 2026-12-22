"""TCK-20261222-TWO-RUNS-OF-ONE-SEED-CAN-END-IN-DIFFERENT-STATES-WITH-EQUAL-SCORES: merged id lists keep first-seen order.

A set of strings iterates in an order that follows PYTHONHASHSEED. Each case asserts the exact order of 24 ids, which a set reproduces under no seed in practice.
"""
import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, ResourceTransferIntent, StateUpdate
from src.engine.economy import ResourceTransactionSystem

pytestmark = [pytest.mark.domain("economy"), pytest.mark.level("unit")]

FIRST = [f"wage:{n}:20000:608" for n in range(12)]
SECOND = [f"wage:{n}:20001:608" for n in range(12)]


def test_merge_many_keeps_transaction_ids_in_first_seen_order_without_duplicates() -> None:
    """The update merge: earlier ids first, then new ones, each once."""
    merged = StateUpdate(processed_transaction_ids=FIRST).merge_many([StateUpdate(processed_transaction_ids=[FIRST[3], *SECOND, SECOND[0]])])
    assert merged.processed_transaction_ids == FIRST + SECOND


def test_merge_many_keeps_scar_removals_in_first_seen_order() -> None:
    """Scar ids are strings too."""
    merged = StateUpdate(scars_remove=FIRST).merge_many([StateUpdate(scars_remove=SECOND)])
    assert merged.scars_remove == FIRST + SECOND


def test_resolving_transfers_lists_earlier_ids_then_this_tick_ids_in_resolution_order() -> None:
    """The resolver: ids already on the update, then this tick's accepted ids."""
    actor = V2EntityBuilder(1).location(5, 5).combat(readiness=100.0).build()
    state = AuthoritativeState(tick=100, seed=42, entities={1: actor})
    intents = [ResourceTransferIntent(transaction_id=txn, source_id="TOWN_HALL", source_kind="QUEST", gold_delta=1, transfer_kind="LOOT") for txn in SECOND]
    update = StateUpdate(processed_transaction_ids=list(FIRST), entity_updates={1: EntityUpdate(entity_id=1, resource_transfers=intents)})

    resolved = ResourceTransactionSystem.resolve_all(state, update)

    assert resolved.processed_transaction_ids == FIRST + SECOND
