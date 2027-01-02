"""TCK-20270102-WOUNDS-HEAL-IN-KINDS: a hard blow leaves a wound of a kind that fits the blow, the wound heals with time and sooner asleep, and only a deep one leaves a scar.

A compiled person and a compiled wolf are each struck by three real blows (a staff, a sword, and a harder sword blow), then left alone. The rows are the shipped ones with
small ``heal_ticks``, so the scene is short. Controls: the same wounded body asleep, and a light blow. Real kernel, default flags."""
from __future__ import annotations

from dataclasses import replace
from typing import Iterator

import pytest

import src.content.wound_kinds as wound_reader
from src.content_semantics.faction import get_faction_semantics_service
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import EquipSlot, ItemStack
from src.core.navigation_component import NavigationComponent
from src.core.state import AuthoritativeState, EntityState, RegionState, TaskComponent
from src.core.strategic import StrategicComponent
from src.engine.sleep_debt import COLLAPSE_FLAG, is_asleep
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.graze import with_graze_chance
from tests.helpers.scenario import ScenarioRun, compile_world, run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario"), pytest.mark.usefixtures("blows_land_at_once")]

HEAL_TICKS = {"bruise": 12, "cut": 24, "deep_wound": 48}
STRIKER = 9002  # above every id the world compiles
HERE, BESIDE = (20.0, 20.0), (21.0, 20.0)
BLOWS = (("wooden_staff", 0.35), ("iron_sword", 0.35), ("iron_sword", 0.65))
WHO = {"human": "goblin_warband", "wolf": "town_council"}  # the victim's kind -> the faction that strikes it


@pytest.fixture(scope="module")
def bodies() -> dict[str, EntityState]:
    """The first compiled person and wolf of the world."""
    world = sorted(compile_world("frontier_extended", 42).entities.values(), key=lambda e: e.id)
    return {kind: next(e for e in world if e.kind == kind) for kind in WHO}


@pytest.fixture(scope="module", autouse=True)
def quick_wounds() -> Iterator[None]:
    """The shipped rows with small ``heal_ticks``, given to the reader of the rows: a kernel warms its own catalog, so patching one catalog would not reach it."""
    record = wound_reader.wound_kinds()
    rows = tuple(row.model_copy(update={"heal_ticks": HEAL_TICKS[row.id]}) for row in record.kinds)
    quick = record.model_copy(update={"kinds": rows})
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(wound_reader, "wound_kinds", lambda catalog=None: quick)
        yield


def _alone(body: EntityState) -> EntityState:
    """``body`` standing idle, fed, rested and at full health: nothing else gives it a reason to rest or to move."""
    return replace(body, navigation=NavigationComponent(position=HERE), strategic=StrategicComponent(), task=TaskComponent(),
                   biological=replace(body.biological, hunger=0.0, sleep_debt=0.0), combat=replace(body.combat, hp=body.combat.max_hp, readiness=0.0))


def _world(tick: int, *entities: EntityState) -> AuthoritativeState:
    land = RegionState(id="land", name="Land", bounds=(0, 0, 40, 40))
    return AuthoritativeState(tick=tick, seed=1, entities={e.id: e for e in entities}, world_time=DAY_WORLD_TIME, regions={land.id: land})


def _blow(victim: EntityState, tick: int, weapon: str, share: float) -> AuthoritativeState:
    """A striker beside the victim with ``weapon`` in hand and the attack that takes about ``share`` of the victim's health."""
    atk = int(share * victim.combat.max_hp) + 2 * int(victim.combat.def_stat) + 2
    faction = WHO[victim.kind]
    striker = (V2EntityBuilder(STRIKER).kind("human").location(*BESIDE)
               .identity(faction=get_faction_semantics_service().get_legacy_faction_bucket(faction), properties={"species_id": "human", "faction_id": faction})
               .lifecycle(active=True).inventory(gold=0).combat(hp=500, max_hp=500, atk=atk, attack_range=1, alive=True, readiness=100.0).build())
    # The victim has just hit the striker: a wild creature is judged by what happened between the pair, not by faction (decision 47).
    struck_by_it = replace(striker.combat, last_attacker_id=victim.id, last_hit_tick=tick - 1, last_hit_damage=1, last_hit_attackers=(victim.id,), last_hit_damages=(1,))
    striker = replace(striker, combat=struck_by_it, equipment=replace(striker.equipment, slots={EquipSlot.MAIN_HAND: weapon}),
                      inventory=replace(striker.inventory, items=[ItemStack(weapon, 1)]),
                      task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": victim.id}))
    return _world(tick, with_graze_chance(_alone(victim)), striker)


def _struck(victim: EntityState, tick: int, weapon: str, share: float) -> tuple[EntityState, int]:
    before = len(victim.combat.wounds)
    staged = _blow(victim, tick, weapon, share)
    full = staged.entities[victim.id].combat.hp
    run = run_scenario(staged, ticks=5, observe=lambda s: s, until=lambda s: s.entities[victim.id].combat.hp < full)
    struck = run.observed.entities[victim.id]
    assert struck.combat.hp < full and struck.combat.alive, "setup: the blow did not land, or killed"
    assert len(struck.combat.wounds) >= before
    return struck, run.observed.tick


def _wounded(body: EntityState) -> tuple[EntityState, int]:
    """The body after the three blows."""
    victim, tick = _alone(body), 10
    for weapon, share in BLOWS:
        victim, tick = _struck(victim, tick, weapon, share)
    assert [w.kind for w in victim.combat.wounds] == ["bruise", "cut", "deep_wound"], [(w.kind, w.severity) for w in victim.combat.wounds]
    return _alone(victim), tick


def _left_alone(victim: EntityState, tick: int) -> ScenarioRun:
    return run_scenario(_world(tick, victim), ticks=80, observe=lambda s: s.entities[victim.id],
                        trace=lambda s: (tuple(w.kind for w in s.entities[victim.id].combat.wounds), is_asleep(s.entities[victim.id])),
                        until=lambda s: not s.entities[victim.id].combat.wounds)


@pytest.mark.parametrize("kind", sorted(WHO))
def test_each_wound_leaves_in_its_own_time_and_the_deep_one_leaves_a_scar(bodies: dict[str, EntityState], kind: str) -> None:
    whole = _alone(bodies[kind]).combat
    victim, tick = _wounded(bodies[kind])
    assert victim.combat.atk < whole.atk and victim.combat.max_hp < whole.max_hp

    run = _left_alone(victim, tick)
    kinds = [held for held, _ in run.trace]
    healed = run.observed.combat

    assert healed.wounds == (), "the wounds did not heal"
    assert ("cut", "deep_wound") in kinds and ("deep_wound",) in kinds, f"they did not leave one after another: {sorted(set(kinds))}"
    assert [s.wound_kind for s in healed.scars] == ["deep_wound"]
    scar = healed.scars[0]
    # The stats have a floor of 1 (a compiled person holds 0 defence until its first recompute).
    assert healed.atk == pytest.approx(max(1.0, whole.atk - scar.atk_penalty))
    assert healed.def_stat == pytest.approx(max(1.0, whole.def_stat - scar.def_penalty))
    assert healed.max_hp == whole.max_hp - int(scar.max_hp_penalty)
    assert healed.hp <= victim.combat.hp + 1, "healing a wound gives no health; only the natural heal may add a point"


def test_control_a_sleeping_body_needs_half_the_ticks(bodies: dict[str, EntityState]) -> None:
    victim, tick = _wounded(bodies["human"])
    asleep = replace(victim, biological=replace(victim.biological, sleep_debt=95.0),
                     task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP", COLLAPSE_FLAG: True}))

    awake_run, asleep_run = _left_alone(victim, tick), _left_alone(asleep, tick)

    assert not asleep_run.observed.combat.wounds and all(sleeping for _, sleeping in asleep_run.trace), "setup: the body slept all along"
    assert not any(sleeping for _, sleeping in awake_run.trace), "setup: the other body stayed awake"
    assert abs(asleep_run.ticks - awake_run.ticks / 2) <= 1, (asleep_run.ticks, awake_run.ticks)


def test_control_a_light_blow_leaves_nothing(bodies: dict[str, EntityState]) -> None:
    struck, _ = _struck(_alone(bodies["human"]), 10, "iron_sword", 0.15)
    assert struck.combat.wounds == ()
