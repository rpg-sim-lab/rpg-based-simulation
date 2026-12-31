"""TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING, through the real kernel: a shift stopped halfway pays the part done (120 of 200 ticks, 3 of 6 coins), and the control, the
same shift left alone, pays 6. A blow in the last tick stops it when it is hard (5 coins) and not when it is small (6). Two kinds that may work: a human and a goblin."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, RegionState, TaskComponent
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

INN = 10
KINDS = ["human", "goblin"]


def _state(species: str) -> AuthoritativeState:
    region = RegionState(id="town", name="Town", bounds=(0, 0, 20, 20), kind="TOWN", owner_faction_id=int(Faction.HERO_GUILD), tax_share=0.1)
    inn = BuildingState(id=INN, kind="inn", position=(5.0, 5.0), functional=True, inventory=InventoryComponent(gold=100), hires_for_pay=True)
    worker = (V2EntityBuilder(1).kind(species).properties({"species_id": species}).location(5.0, 6.0).inventory(gold=0)
              .social(public_reputation=0.0).lifecycle(active=True).combat(alive=True, readiness=100.0).build())
    worker = replace(worker, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": INN}))
    return AuthoritativeState(tick=0, seed=1, entities={1: worker}, buildings={INN: inn}, regions={"town": region}, town_tiles={(5, 5), (5, 6)})


def _kernel(state: AuthoritativeState) -> Kernel:
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(1), governor=PinnedNormalGovernor(),
                  flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor())


def _started(kernel: Kernel):
    for _ in range(5):
        kernel.tick_once()
        if kernel.state.entities[1].action is not None:
            return kernel.state.entities[1].action
    raise AssertionError("no shift began")


def _coins(species: str, stop_after: int | None) -> int:
    """The worker's coin after the shift. ``stop_after``: the building closes once that many ticks of it are done."""
    kernel = _kernel(_state(species))
    try:
        record = _started(kernel)
        assert record.action == "paid_shift" and record.until_tick - record.since_tick + 1 == 200
        for _ in range(205):
            if stop_after is not None and kernel.state.tick == record.since_tick + stop_after:
                closed = replace(kernel.state.buildings[INN], hires_for_pay=False)
                kernel._state = replace(kernel.state, buildings={INN: closed})
            kernel.tick_once()
            if kernel.state.entities[1].action is None:
                break
        return kernel.state.entities[1].inventory.gold
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", KINDS)
def test_a_shift_stopped_halfway_pays_its_part_and_left_alone_pays_the_whole(species):
    assert _coins(species, 120) == 3
    assert _coins(species, None) == 6  # control


@pytest.mark.parametrize("species", KINDS)
@pytest.mark.parametrize("damage,coins", [(50, 5), (1, 6)], ids=["hard", "small"])
def test_a_blow_in_the_last_tick_stops_the_shift_only_when_it_is_hard(species, damage, coins):
    kernel = _kernel(_state(species))
    try:
        record = _started(kernel)
        last = replace(kernel.state, tick=record.until_tick)
    finally:
        kernel.shutdown()
    hit = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(damage_taken=damage))})
    out = BodyActionPhase.run(last, hit).entity_updates[1]
    assert [t.gold_delta for t in out.resource_transfers] == [coins]
