"""Real-kernel scenes: a body that goes to recover rests awake when it arrives (a paid bed, or its own tile) and its recover project ends at the injured state's ``leave`` line."""
from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any, Optional

import pytest

from src.content.body_states import with_body_states
from src.core.enums import Faction
from src.core.lodging_rules import is_resting_awake
from src.core.models.inventory import ItemStack
from src.core.state import EntityState
from src.core.strategic import GoalKind, ProjectStatus
from src.core.updates import EntityUpdate
from src.engine.sleep_debt import is_asleep
from tests.unit.engine.lodging_kernel import INN_ID, REACH, hero, kernel, run

FAR = (20.0, 20.0)
NEAR_INN = (8.0, 10.0)


@pytest.fixture(autouse=True)
def _quiet_logs():
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _hurt(eid: int = 1, pos: tuple = NEAR_INN, hp_share: float = 0.65, stamina_share: float = 1.0, gold: int = 50,
          kind: str = "human", debt: float = 0.0, hunger: float = 0.0) -> EntityState:
    subject = hero(eid, pos, debt=debt, action=None, project=False)
    identity = replace(subject.identity, properties={"species_id": kind})
    combat = replace(subject.combat, hp=round(subject.combat.max_hp * hp_share))
    stamina = replace(subject.stamina, current=subject.stamina.max_stamina * stamina_share)
    return with_body_states(replace(subject, kind=kind, identity=identity, combat=combat, stamina=stamina,
                                    biological=replace(subject.biological, hunger=hunger), inventory=replace(subject.inventory, gold=gold)))


def _project(body: EntityState) -> Optional[Any]:
    return next((p for p in body.strategic.projects.values() if p.kind == GoalKind.RECOVER), None)


def _share(body: EntityState) -> float:
    return body.combat.hp / body.combat.max_hp


def _until(k: Any, ticks: int, done: Any) -> bool:
    for _ in range(ticks):
        run(k, 1)
        if done(k._state.entities[1]):
            return True
    return False


def _gain_over(body: EntityState, ticks: int) -> int:
    k = kernel([body])
    try:
        run(k, 40)
        start = k._state.entities[1].combat.hp
        run(k, ticks)
        return k._state.entities[1].combat.hp - start
    finally:
        k.shutdown()


def _withhold_the_act(monkeypatch: pytest.MonkeyPatch) -> None:
    """The control: a body that arrives stands idle (no bed act, no rest on its tile)."""
    monkeypatch.setattr("src.engine.tactical_objective.building_arrival_update", lambda state, entity, project, building_id: EntityUpdate(entity_id=entity.id))
    monkeypatch.setattr("src.engine.tactical_objective.recover_rest_update", lambda state, entity, project, obj, hostiles: None)


@pytest.mark.parametrize(("kind", "pos", "gold"), [("human", NEAR_INN, 50), ("wolf", FAR, 0)])
def test_a_resting_body_heals_faster_than_one_that_stands_idle(monkeypatch: pytest.MonkeyPatch, kind: str, pos: tuple, gold: int) -> None:
    body = _hurt(pos=pos, hp_share=0.40, gold=gold, kind=kind)
    resting = _gain_over(body, 300)
    _withhold_the_act(monkeypatch)
    assert resting > _gain_over(body, 300)


def test_a_hurt_person_with_coin_pays_one_bed() -> None:
    k = kernel([_hurt(hp_share=0.40)])
    try:
        assert _until(k, 60, lambda b: b.navigation.lodged_in == INN_ID and is_resting_awake(b.task)), "it took the bed and rests awake"
        arrived = k._state.entities[1]
        assert arrived.inventory.gold == 40 and not is_asleep(arrived)
        run(k, 300)
        rested = k._state.entities[1]
        assert rested.inventory.gold == 40 and is_resting_awake(rested.task) and rested.navigation.lodged_in == INN_ID
    finally:
        k.shutdown()


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_body_with_no_bed_rests_on_its_tile_and_recovers(kind: str) -> None:
    k = kernel([_hurt(pos=FAR, hp_share=0.65, gold=0, kind=kind)])
    try:
        assert _until(k, 60, lambda b: is_resting_awake(b.task)), "it rests where it stands"
        body = k._state.entities[1]
        assert body.navigation.lodged_in is None and body.navigation.position == FAR and body.inventory.gold == 0
        start = body.combat.hp
        run(k, 200)
        assert k._state.entities[1].combat.hp > start
    finally:
        k.shutdown()


def test_a_body_that_starts_at_sixty_five_ends_at_eighty_and_does_not_start_again() -> None:
    k = kernel([_hurt(pos=FAR, hp_share=0.65, gold=0)])
    try:
        assert _until(k, 60, lambda b: _project(b) is not None and is_resting_awake(b.task))
        def completed(b: EntityState) -> bool:
            # Hunger and sleep debt are held at zero: this scene is about the end line, and either need would take the body off the rest before it.
            object.__setattr__(k._state, "entities", {1: replace(b, biological=replace(b.biological, hunger=0.0, sleep_debt=0.0))})
            return _project(b).status == ProjectStatus.COMPLETED

        assert _until(k, 3000, completed), "the project completes"
        done = k._state.entities[1]
        assert _share(done) >= 0.80 and _share(done) < 0.83 and not is_resting_awake(done.task)
        run(k, 60)
        after = k._state.entities[1]
        assert not is_resting_awake(after.task) and after.strategic.current_project_id != _project(done).id
    finally:
        k.shutdown()


@pytest.mark.parametrize("stamina_share", [1.0, 0.1])
def test_three_quarters_health_never_pays_for_a_bed(stamina_share: float) -> None:
    k = kernel([_hurt(hp_share=0.75, stamina_share=stamina_share)])
    try:
        recovering = _until(k, 60, lambda b: _project(b) is not None)
        run(k, 20)
        body = k._state.entities[1]
        assert recovering is (stamina_share < 0.5)
        assert body.inventory.gold == 50 and body.navigation.lodged_in is None
    finally:
        k.shutdown()


def test_a_foe_that_comes_near_ends_the_rest() -> None:
    k = kernel([_hurt(pos=FAR, hp_share=0.40, gold=0)])
    try:
        assert _until(k, 60, lambda b: is_resting_awake(b.task))
        foe = hero(2, (FAR[0] + 1.0, FAR[1]), debt=0.0, project=False)
        foe = replace(foe, kind="wolf", identity=replace(foe.identity, faction=Faction.MONSTER_HORDE, properties={"species_id": "wolf"}))
        object.__setattr__(k._state, "entities", {**k._state.entities, 2: foe})
        assert _until(k, 60, lambda b: not is_resting_awake(b.task))
    finally:
        k.shutdown()


@pytest.mark.parametrize("gold", [50, 10])
def test_a_long_recovery_turns_into_sleep_in_the_same_bed_with_one_charge(gold: int) -> None:
    k = kernel([_hurt(pos=REACH[0], hp_share=0.40, gold=gold, debt=10.0)], beds=1)
    try:
        assert _until(k, 60, lambda b: b.navigation.lodged_in == INN_ID and is_resting_awake(b.task))
        assert _until(k, 3000, is_asleep), "sleep follows"
        after = k._state.entities[1]
        assert after.navigation.lodged_in == INN_ID and after.inventory.gold == gold - 10
    finally:
        k.shutdown()


@pytest.mark.parametrize("gold", [50, 10])
def test_a_woken_sleeper_that_recovers_keeps_its_bed_with_one_charge(gold: int) -> None:
    """A rested sleep ends and the body steps out before it chooses again, so the reverse happens on a wake: here a blow with no foe in sight."""
    asleep = hero(1, REACH[0], debt=40.0)
    body = replace(_hurt(pos=REACH[0], hp_share=0.20, gold=gold, debt=40.0), task=asleep.task, strategic=asleep.strategic)
    k = kernel([body], beds=1)
    try:
        assert _until(k, 20, lambda b: b.navigation.lodged_in == INN_ID and is_asleep(b))
        sleeper = k._state.entities[1]
        object.__setattr__(k._state, "entities", {1: replace(sleeper, combat=replace(sleeper.combat, last_hit_tick=k._state.tick))})
        assert _until(k, 40, lambda b: is_resting_awake(b.task)), "it rests awake after the wake"
        after = k._state.entities[1]
        assert after.navigation.lodged_in == INN_ID and after.inventory.gold == gold - 10
    finally:
        k.shutdown()


def test_a_recovery_interrupted_by_hunger_goes_on_in_the_same_project() -> None:
    body = _hurt(pos=FAR, hp_share=0.65, gold=0)
    body = replace(body, inventory=replace(body.inventory, items=[ItemStack(item_id="travel_ration", quantity=1)]))
    k = kernel([body])
    try:
        assert _until(k, 60, lambda b: _project(b) is not None and is_resting_awake(b.task))
        resting = k._state.entities[1]
        object.__setattr__(k._state, "entities", {1: replace(resting, biological=replace(resting.biological, hunger=95.0, sleep_debt=0.0))})
        assert _until(k, 120, lambda b: b.biological.hunger < 80.0), "it eats"

        def completed(b: EntityState) -> bool:
            object.__setattr__(k._state, "entities", {1: replace(b, biological=replace(b.biological, hunger=0.0, sleep_debt=0.0))})
            return _project(b).status == ProjectStatus.COMPLETED

        assert _until(k, 3000, completed), "the interrupted project completes"
        done = k._state.entities[1]
        assert _share(done) >= 0.80
        assert len([p for p in done.strategic.projects.values() if p.kind == GoalKind.RECOVER]) == 1
    finally:
        k.shutdown()


def test_a_starving_body_gets_up_to_eat() -> None:
    k = kernel([_hurt(pos=REACH[0], hp_share=0.40)])
    try:
        assert _until(k, 60, lambda b: is_resting_awake(b.task))
        lodger = k._state.entities[1]
        object.__setattr__(k._state, "entities", {1: replace(lodger, biological=replace(lodger.biological, hunger=95.0))})
        assert _until(k, 120, lambda b: b.task.payload.get("action") == "EAT" or b.biological.hunger < 50.0), "hunger beats the rest"
    finally:
        k.shutdown()
