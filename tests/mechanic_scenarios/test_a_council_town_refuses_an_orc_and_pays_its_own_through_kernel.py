"""M1 item 8, stage 8d: a town held by its council pays its people from the council's purse, turns an orc away, and counts a lizardfolk as an enemy.

Four things the change of holder does, each seen in real kernel ticks. The town's holder is the one `crowded_frontier` compiles for its hometown,
never a name written here, so a stale committed world or the old holder fails the scenario.

- Purse: an inn with an empty purse is topped up, and its worker paid, out of the council's treasury; the hero guild's does not move.
- Service: an orc that holds the same shift at the same inn is not paid, because its people are declared hostile to the council. Control: the same
  orc in a town nobody holds is paid, so its species, its coin habits and the staging are not the reason.
- Hostility: a townsperson struck by a lizardfolk fights back or flees. Before the row `town_to_swamp_tribe` it had no enemy there.
- Guard: the guard `swamp_border_world` compiles, itself unhurt, takes a lizardfolk three tiles away as its target. The claim is only that a guard counts
  a perceived lizardfolk as an enemy, never that a guard answers an attack: it does the same whether or not the lizardfolk has struck anyone.

Each body is alone with what the scene names, so nothing else interrupts a shift or offers another target.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, RegionState, TaskComponent
from src.core.treasury import total_coin, treasury_key
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.work_shift import SHIFT_START, WAGE_GOLD
from src.platform.rng import DeterministicRNG
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.kernel_pinning import PinnedNormalGovernor
from tests.helpers.scenario import compile_world

pytestmark = [pytest.mark.domain("world"), pytest.mark.level("scenario")]

WORLD, TOWN = "crowded_frontier", "hometown"
COUNCIL_KEY, GUILD_KEY = treasury_key(int(Faction.TOWN_COUNCIL)), treasury_key(int(Faction.HERO_GUILD))
PURSE = 1000.0
INN = 10
SHIFT_TICKS_AND_UPKEEP = 260  # one shift (200 ticks) plus the upkeep ticks before it
FIGHT_START, FIGHT_TICKS = 100, 20
GUARD_WORLD, GUARD = "swamp_border_world", "frontier_guard"
TOWNSPERSON_ID, LIZARDFOLK_ID = 9001, 9002  # above every id the world compiles


@pytest.fixture(scope="module")
def compiled_holder():
    """Who holds the hometown of a committed world."""
    return compile_world(WORLD).regions[TOWN].owner_faction_id


def _body(eid, species, faction_id, pos):
    bucket = get_faction_semantics_service().get_legacy_faction_bucket(faction_id)
    return (V2EntityBuilder(eid).kind(species).location(*pos).identity(faction=bucket, properties={"species_id": species, "faction_id": faction_id})
            .social(public_reputation=0.0).lifecycle(active=True).inventory(gold=0)
            .combat(hp=100, max_hp=100, atk=10, attack_range=1, alive=True, readiness=100.0).build())


@pytest.fixture(scope="module")
def compiled_guard():
    """The first town guard a committed world compiles, with its own stats, kit and post."""
    guards = [e for e in compile_world(GUARD_WORLD).entities.values() if (e.identity.properties or {}).get("archetype_id") == GUARD]
    return min(guards, key=lambda e: e.id)


def _struck(victim, attacker_id, tick):
    """`victim` as it stands after a blow of 8 from `attacker_id` landed on `tick` (the typed hit record)."""
    return replace(victim, combat=replace(victim.combat, hp=victim.combat.hp - 8, last_attacker_id=attacker_id, last_hit_tick=tick, last_hit_damage=8,
                                          last_hit_attackers=(attacker_id,), last_hit_damages=(8,)))


def _kernel(state):
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(1),
                  governor=PinnedNormalGovernor(), flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True},
                  executor=LocalSequentialExecutor())


def _after_a_shift(holder, species, faction_id, inn_gold):
    """The state after one worker held a whole shift beside the inn of a town `holder` holds, and the coin that appeared or vanished."""
    town = RegionState(id=TOWN, name="Hometown", bounds=(0, 0, 20, 20), kind="TOWN", owner_faction_id=holder, tax_share=0.1)
    inn = BuildingState(id=INN, kind="inn", position=(5.0, 5.0), functional=True, inventory=InventoryComponent(gold=inn_gold), hires_for_pay=True,
                        maintenance_shifts_needed=1)
    worker = replace(_body(1, species, faction_id, (5.0, 6.0)),
                     task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": INN, SHIFT_START: 1}))
    state = AuthoritativeState(tick=0, seed=1, entities={1: worker}, buildings={INN: inn}, regions={TOWN: town}, town_tiles={(5, 5), (5, 6)},
                               global_resources={COUNCIL_KEY: PURSE, GUILD_KEY: PURSE})
    kernel = _kernel(state)
    try:
        before = total_coin(kernel.state)
        for _ in range(SHIFT_TICKS_AND_UPKEEP):
            kernel.tick_once()
        return kernel.state, total_coin(kernel.state) - before
    finally:
        kernel.shutdown()


def test_the_council_purse_pays_a_townsperson_and_the_hero_guild_purse_does_not_move(compiled_holder):
    final, drift = _after_a_shift(compiled_holder, "human", "town_council", inn_gold=0)
    assert final.entities[1].inventory.gold == WAGE_GOLD
    assert final.global_resources[COUNCIL_KEY] < PURSE
    assert final.global_resources[GUILD_KEY] == PURSE
    assert drift == 0.0


def test_a_council_town_does_not_pay_an_orc_for_the_shift_it_pays_a_townsperson_for(compiled_holder):
    orc, _ = _after_a_shift(compiled_holder, "orc", "orc_clan", inn_gold=100)
    townsperson, _ = _after_a_shift(compiled_holder, "human", "town_council", inn_gold=100)
    assert (orc.entities[1].inventory.gold, orc.buildings[INN].inventory.gold) == (0, 100)
    assert townsperson.entities[1].inventory.gold == WAGE_GOLD


def test_control_the_same_orc_is_paid_in_a_town_nobody_holds():
    final, _ = _after_a_shift(None, "orc", "orc_clan", inn_gold=100)
    assert final.entities[1].inventory.gold == WAGE_GOLD


def test_a_townsperson_struck_by_a_lizardfolk_fights_back_or_flees():
    lizardfolk = _body(2, "lizardfolk", "swamp_tribe", (11.0, 10.0))
    townsperson = _body(1, "human", "town_council", (10.0, 10.0))
    struck = _struck(townsperson, 2, FIGHT_START - 1)
    kernel = _kernel(AuthoritativeState(tick=FIGHT_START, seed=1, entities={1: struck, 2: lizardfolk}, world_time=DAY_WORLD_TIME))
    answered = False
    try:
        for _ in range(FIGHT_TICKS):
            kernel.tick_once()
            person = kernel.state.entities[1]
            payload = person.task.payload if isinstance(person.task.payload, dict) else {}
            fights = payload.get("action") in ("ATTACK", "SKILL") and payload.get("target_id") == 2
            answered = answered or fights or person.navigation.movement_mode == MovementMode.RETREAT
    finally:
        kernel.shutdown()
    assert answered, "the townsperson did nothing about the lizardfolk that struck it"


@pytest.mark.parametrize("strikes_a_townsperson", [True, False], ids=["struck_a_townsperson", "control_struck_nobody"])
def test_a_compiled_guard_takes_a_perceived_lizardfolk_as_its_target_whether_or_not_it_struck_anyone(compiled_guard, strikes_a_townsperson):
    """The lizardfolk is weak so that the guard's own strength does not hold it back; that is not why it engages. On BASE the same staging, with the same
    weak lizardfolk, must leave the guard without that target, because the council had no row toward the swamp tribe there (the red proof)."""
    assert (compiled_guard.identity.role, compiled_guard.identity.properties["faction_id"]) == (EntityRole.GUARD, "town_council")
    start = FIGHT_START + (-compiled_guard.id % 10)  # the guard's own turn on the ten-tick decision cadence, so it decides before the lizardfolk can reach it
    x, y = compiled_guard.navigation.position
    weak = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", (x + 3.0, y))
    bodies = [compiled_guard, replace(weak, combat=replace(weak.combat, hp=30, max_hp=30, atk=2))]
    if strikes_a_townsperson:
        bodies.append(_struck(_body(TOWNSPERSON_ID, "human", "town_council", (x + 4.0, y)), LIZARDFOLK_ID, start - 1))
    kernel = _kernel(AuthoritativeState(tick=start, seed=1, entities={b.id: b for b in bodies}, world_time=DAY_WORLD_TIME))
    took_it = None
    try:
        for _ in range(FIGHT_TICKS):
            kernel.tick_once()
            guard = kernel.state.entities[compiled_guard.id]
            payload = guard.task.payload if isinstance(guard.task.payload, dict) else {}
            goes_for_it = payload.get("action") in ("ATTACK", "SKILL") or guard.navigation.movement_mode in (MovementMode.PURSUE, MovementMode.INTERCEPT)
            if payload.get("target_id") == LIZARDFOLK_ID and goes_for_it:
                took_it = guard
                break
    finally:
        kernel.shutdown()
    assert took_it is not None, "the guard never took the lizardfolk three tiles away as its target"
    assert took_it.combat.last_attacker_id is None, "the guard was hit first, so this shows an answer to a blow and not what it counts as an enemy"
