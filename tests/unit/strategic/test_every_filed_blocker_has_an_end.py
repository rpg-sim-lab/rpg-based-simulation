"""Every subject a strategic-pass blocker writer can produce has a way to end.

TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS. The writers are `infer_blockers`, `generate_crafting_blockers` and
`service_refusal_blockers`; the ends are the pass's resolver (arrival, free bag room, the item or coin held) and the quiet spell."""
from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ItemStack
from src.core.strategic import BLOCKER_QUIET_SPELL_TICKS, CONGESTION_BLOCKER_ID, BlockerState, quiet_blockers
from src.core.service_refusals import service_blocker_id
from src.core.updates import EntityUpdate, InventoryUpdate, StateUpdate
from src.systems.strategic import StrategicIntelligenceSystem


def _body():
    return V2EntityBuilder(1).kind("human").location(10, 10).combat(hp=100, max_hp=100).lifecycle(active=True).build()


def _resolved_by_the_pass(blocker, *, gained=()):
    body = _body()
    body = replace(body, strategic=replace(body.strategic, blockers={blocker.id: blocker}))
    state = AuthoritativeState(entities={1: body}, tick=10, seed=1)
    staged = EntityUpdate(entity_id=1, inventory=InventoryUpdate(items_add=list(gained)) if gained else None)
    refined = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(entity_updates={1: staged}, force_full_scan=True))
    strategic = refined.entity_updates[1].strategic
    return blocker.id in strategic.blockers_remove or any(b.id == blocker.id and b.resolved for b in strategic.blockers_add_or_update)


def _filed_by_the_pass():
    """What the walk-failure and full-bag writers file, from the writers themselves."""
    body = _body()
    walk = StrategicIntelligenceSystem.infer_blockers(body, "ENTITY_MOVE", {"target_position": (10.0, 10.0)}, navigation_failure="STUCK")
    crafting = StrategicIntelligenceSystem.generate_crafting_blockers(body, {"iron_ore": 2}, 5)
    return {b.id: b for b in [*walk.blockers_add_or_update, *crafting.blockers_add_or_update]}


@pytest.mark.parametrize("blocker_id, gained", [
    ("blocker_access_10_10", ()),
    ("blocker_mat_iron_ore", (ItemStack("iron_ore", 2),)),
])
def test_a_filed_blocker_is_resolved_when_its_subject_is_reached_or_held(blocker_id, gained):
    assert _resolved_by_the_pass(_filed_by_the_pass()[blocker_id], gained=gained)


def test_the_coin_blocker_is_resolved_when_the_coin_is_held():
    blocker = _filed_by_the_pass()["blocker_gold"]
    body = _body()
    body = replace(body, inventory=replace(body.inventory, gold=blocker.target_quantity),
                   strategic=replace(body.strategic, blockers={blocker.id: blocker}))
    state = AuthoritativeState(entities={1: body}, tick=10, seed=1)
    refined = StrategicIntelligenceSystem.fused_strategic_pass(state, StateUpdate(entity_updates={1: EntityUpdate(entity_id=1)}, force_full_scan=True))
    strategic = refined.entity_updates[1].strategic
    assert blocker.id in strategic.blockers_remove or any(b.id == blocker.id and b.resolved for b in strategic.blockers_add_or_update)


def test_the_full_bag_blocker_is_resolved_when_there_is_room():
    assert _resolved_by_the_pass(BlockerState(id="blocker_inventory_full", kind="inventory", subject="capacity"))


@pytest.mark.parametrize("blocker_id", [CONGESTION_BLOCKER_ID, service_blocker_id("EAT", 7)])
def test_the_congestion_and_refused_service_blockers_lapse_after_the_quiet_spell(blocker_id):
    blocker = BlockerState(id=blocker_id, kind="access", subject="x", last_seen_tick=10)
    assert quiet_blockers({blocker.id: blocker}, {}, 10 + BLOCKER_QUIET_SPELL_TICKS) == [blocker.id]
