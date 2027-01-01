"""M1 item 8, stage 8d: a town held by its council pays its people from the council's purse, turns an orc away, and counts a lizardfolk as an enemy.

Four things the change of holder does, each seen in real kernel ticks. The town's holder is the one `crowded_frontier` compiles for its hometown,
never a name written here, so a stale committed world or the old holder fails the scenario.

- Purse: an inn with an empty purse is topped up, and its worker paid, out of the council's treasury; the hero guild's does not move.
- Service: an orc that holds the same shift at the same inn is not paid, because its people are declared hostile to the council. Control: the same
  orc in a town nobody holds is paid, so its species, its coin habits and the staging are not the reason.
- Hostility: a worker `swamp_border_world` compiles, struck by a lizardfolk, strikes back when cornered. Before the row `town_to_swamp_tribe` it
  had no enemy there. The row only makes the lizardfolk an enemy: what a given person does about the blow is the scored brain's comparison. Here the most and the
  least brave workers of the town do the same: each flees when its region gives it a way out and strikes back when cornered (a scene with no
  region), so bravery decides nothing in this scene. Never read this as "townspeople stand and fight".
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
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, RegionState, TaskComponent
from src.core.treasury import total_coin, treasury_key
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.tactical_destinations import retreat_destination
from src.engine.work_shift import WAGE_GOLD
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
CADENCE = 10  # ticks between a body's ordinary turns
GUARD_WORLD, GUARD, WORKER = "swamp_border_world", "frontier_guard", "village_worker"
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
def compiled_council_people():
    """The council's people a committed world compiles, lowest id first, each with its own stats, kit, traits and post."""
    people = [e for e in compile_world(GUARD_WORLD).entities.values() if (e.identity.properties or {}).get("faction_id") == "town_council"]
    return sorted(people, key=lambda e: e.id)


@pytest.fixture(scope="module")
def compiled_guard(compiled_council_people):
    """The first town guard of them."""
    return next(e for e in compiled_council_people if e.identity.properties.get("archetype_id") == GUARD)


@pytest.fixture(scope="module")
def compiled_workers(compiled_council_people):
    """The town's workers among them, lowest id first: ordinary townspeople of one archetype, so they differ in traits and not in stats."""
    return [e for e in compiled_council_people if e.identity.properties.get("archetype_id") == WORKER]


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
                     task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "WORK", "target_id": INN}))  # a request: the action step starts the shift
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


def _answer_to_a_lizardfolk(townsperson, *, way_out=False):
    """(struck back, fled, the posture it recorded toward the lizardfolk) for `townsperson` just struck by the lizardfolk beside it. `way_out` puts the
    two in a region, which gives a flight a destination; without one the townsperson is cornered."""
    x, y = townsperson.navigation.position
    lizardfolk = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", (x + 1.0, y))
    struck = _struck(townsperson, LIZARDFOLK_ID, FIGHT_START - 1)
    land = RegionState(id="land", name="Land", bounds=(int(x) - 50, int(y) - 50, int(x) + 50, int(y) + 50))
    state = AuthoritativeState(tick=FIGHT_START, seed=1, entities={struck.id: struck, LIZARDFOLK_ID: lizardfolk}, world_time=DAY_WORLD_TIME,
                               regions={land.id: land} if way_out else {})
    destination = retreat_destination(state, struck, [lizardfolk], purpose_of(struck, None, MovementMode.RETREAT))
    assert (destination is not None) is way_out, f"the scene must differ in the way out: {destination}"
    kernel = _kernel(state)
    fled = False
    try:
        for _ in range(FIGHT_TICKS):
            kernel.tick_once()
            fled = fled or kernel.state.entities[struck.id].navigation.movement_mode == MovementMode.RETREAT
        known = kernel.state.entities[struck.id].identity.properties
        posture = known.get("last_combat_posture") if known.get("last_combat_posture_target") == LIZARDFOLK_ID else None
        return kernel.state.entities[LIZARDFOLK_ID].combat.last_attacker_id == struck.id, fled, posture
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("way_out, struck_back_and_fled", [(True, (False, True)), (False, (True, False))], ids=["a_way_out", "cornered"])
def test_a_compiled_worker_struck_by_a_lizardfolk_strikes_back_when_cornered(compiled_workers, way_out, struck_back_and_fled):
    """The first worker, with the bravery the compiler gave it (0.767 in this one world at seed 42). Not a claim about every townsperson."""
    worker = compiled_workers[0]
    assert _answer_to_a_lizardfolk(worker, way_out=way_out)[:2] == struck_back_and_fled, f"worker {worker.id}, bravery {worker.identity.personality.bravery:.3f}"


@pytest.mark.parametrize("way_out, struck_back_and_fled", [(True, (False, True)), (False, (True, False))], ids=["a_way_out", "cornered"])
def test_the_least_brave_compiled_worker_struck_by_a_lizardfolk_flees_and_fights_only_when_cornered(compiled_workers, way_out, struck_back_and_fled):
    """Unaltered (bravery 0.102 in this one world at seed 42). TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA: its posture no
    longer withholds the blow."""
    timid = min(compiled_workers, key=lambda e: (e.identity.personality.bravery, e.id))
    assert timid.id != compiled_workers[0].id
    assert _answer_to_a_lizardfolk(timid, way_out=way_out)[:2] == struck_back_and_fled, f"worker {timid.id}, bravery {timid.identity.personality.bravery:.3f}"


@pytest.mark.parametrize("way_out, struck_back_and_fled", [(True, (False, True)), (False, (True, False))], ids=["a_way_out", "cornered"])
def test_control_with_no_bravery_the_first_worker_answers_the_same(compiled_workers, way_out, struck_back_and_fled):
    """The first worker again; only its bravery differs and it answers the same, so bravery decides nothing here."""
    worker = compiled_workers[0]
    coward = replace(worker, identity=replace(worker.identity, personality=replace(worker.identity.personality, bravery=0.0)))
    assert _answer_to_a_lizardfolk(coward, way_out=way_out)[:2] == struck_back_and_fled


@pytest.mark.parametrize("offset", range(CADENCE))
@pytest.mark.parametrize("strikes_a_townsperson", [True, False], ids=["struck_a_townsperson", "control_struck_nobody"])
def test_a_compiled_guard_takes_a_perceived_lizardfolk_as_its_target_whether_or_not_it_struck_anyone(compiled_guard, strikes_a_townsperson, offset):
    """The lizardfolk is weak so that the guard's own strength does not hold it back; that is not why it engages. On BASE the same staging, with the same
    weak lizardfolk, must leave the guard without that target, because the council had no row toward the swamp tribe there (the red proof)."""
    assert (compiled_guard.identity.role, compiled_guard.identity.properties["faction_id"]) == (EntityRole.GUARD, "town_council")
    # Offset 0 starts one tick before the guard's own turn; the offsets cover every phase of the cadence.
    start = FIGHT_START + ((-compiled_guard.id - 1) % CADENCE) + offset
    x, y = compiled_guard.navigation.position
    weak = _body(LIZARDFOLK_ID, "lizardfolk", "swamp_tribe", (x + 3.0, y))
    bodies = [compiled_guard, replace(weak, combat=replace(weak.combat, hp=30, max_hp=30, atk=2))]
    if strikes_a_townsperson:
        bodies.append(_struck(_body(TOWNSPERSON_ID, "human", "town_council", (x + 4.0, y)), LIZARDFOLK_ID, start - 1))
    # The town centre is the guard's own post, so a regroup to town leaves it standing there.
    kernel = _kernel(AuthoritativeState(tick=start, seed=1, entities={b.id: b for b in bodies}, world_time=DAY_WORLD_TIME, town_center=(x, y)))
    took_it = None
    try:
        for _ in range(CADENCE + 1):  # the next turn is at most one cadence away, and the turn itself takes a tick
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
