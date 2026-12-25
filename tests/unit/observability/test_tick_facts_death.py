"""The death and removal facts the run records share (TCK-20261224-A-RUN-RECORDS-WHERE-EVERY-BODY-IS-EACH-TICK-IN-ONE-SMALL-FILE)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from typing import Iterator, List, Optional

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.content.repository import CatalogRepository
from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState, EntityState
from src.engine import behavior_consumers
from src.observability.tick_facts import REMOVED, DeathFact, death_fact, removal_fact


@pytest.fixture(scope="module", autouse=True)
def _consumers() -> Iterator[None]:
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str = "human", faction_id: str = "town_council", last_attacker: Optional[int] = None) -> EntityState:
    body = (V2EntityBuilder(eid).kind(species).location(10.0, 10.0)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": species, "faction_id": faction_id})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())
    return replace(body, combat=replace(body.combat, last_attacker_id=last_attacker))


def _dead(body: EntityState, cause: DeathCause = DeathCause.COMBAT, attacker: Optional[int] = None, hazard_kind: Optional[str] = None) -> EntityState:
    record = DeathRecord(cause=cause, tick=11, last_attacker_id=attacker, hazard_kind=hazard_kind)
    return replace(body, combat=replace(body.combat, alive=False, hp=0), lifecycle=replace(body.lifecycle, death_record=record))


def _unrecorded_dead(body: EntityState) -> EntityState:
    return replace(body, combat=replace(body.combat, alive=False, hp=0))


def _state(tick: int, bodies: List[EntityState]) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in bodies})


def test_a_kill_names_the_attacker_as_it_was_in_the_prior_state():
    victim, killer = _body(1, "goblin", "goblin_warband"), _body(2, "human", "bandit_company")
    fact = death_fact(_state(10, [victim, killer]), _state(11, [_dead(victim, attacker=2), killer]), 1)
    assert fact == DeathFact(body_id=1, tick=11, cause="COMBAT", hazard_kind=None, last_attacker_id=2,
                             killer={"eid": 2, "species": "human", "culture": "bandit_company"})


def test_a_defeat_is_a_kill_too():
    victim, killer = _body(1), _body(2, "goblin", "goblin_warband")
    fact = death_fact(_state(10, [victim, killer]), _state(11, [_dead(victim, DeathCause.DEFEAT, attacker=2), killer]), 1)
    assert fact is not None and fact.killer == {"eid": 2, "species": "goblin", "culture": "goblin_warband"}


def test_a_kill_by_an_attacker_absent_from_the_prior_state_or_by_nobody_has_no_killer_but_keeps_the_id():
    victim = _body(1)
    gone = death_fact(_state(10, [victim]), _state(11, [_dead(victim, attacker=2)]), 1)
    nobody = death_fact(_state(10, [victim]), _state(11, [_dead(victim, attacker=None)]), 1)
    assert gone is not None and gone.killer is None and gone.last_attacker_id == 2
    assert nobody is not None and nobody.killer is None and nobody.last_attacker_id is None


@pytest.mark.parametrize("cause", [DeathCause.STARVATION, DeathCause.HAZARD, DeathCause.OLD_AGE, DeathCause.UNKNOWN])
def test_a_death_that_is_not_a_kill_has_no_killer_even_with_its_attacker_present(cause):
    victim, hitter = _body(1), _body(2)
    hazard = "lava" if cause is DeathCause.HAZARD else None
    fact = death_fact(_state(10, [victim, hitter]), _state(11, [_dead(victim, cause, attacker=2, hazard_kind=hazard), hitter]), 1)
    assert fact == DeathFact(body_id=1, tick=11, cause=cause.value, hazard_kind=hazard, last_attacker_id=2, killer=None)


def test_no_fact_while_alive_or_dead_with_no_record_or_when_the_record_was_already_there():
    body = _body(1)
    dead = _dead(body)
    assert death_fact(_state(10, [body]), _state(11, [body]), 1) is None
    assert death_fact(_state(10, [body]), _state(11, [_unrecorded_dead(body)]), 1) is None
    assert death_fact(_state(10, [dead]), _state(11, [dead]), 1) is None


def test_a_record_that_appears_after_an_unrecorded_death_or_on_a_new_body_is_a_fact():
    body = _body(1)
    after_unrecorded = death_fact(_state(10, [_unrecorded_dead(body)]), _state(11, [_dead(body, DeathCause.STARVATION)]), 1)
    new_body = death_fact(_state(10, []), _state(11, [_dead(body, DeathCause.STARVATION)]), 1)
    assert after_unrecorded is not None and after_unrecorded.cause == "STARVATION"
    assert new_body is not None and new_body.tick == 11


def test_a_body_gone_with_no_record_is_removed_with_its_own_last_attacker():
    body = _body(1, last_attacker=5)
    fact = removal_fact(_state(10, [body]), _state(11, []), 1)
    assert fact == DeathFact(body_id=1, tick=11, cause=REMOVED, hazard_kind=None, last_attacker_id=5, killer=None)


def test_a_body_dead_with_no_record_and_then_gone_is_removed_too():
    assert removal_fact(_state(10, [_unrecorded_dead(_body(1))]), _state(11, []), 1) is not None


def test_no_removal_for_a_recorded_death_a_body_still_present_or_one_never_seen():
    body = _body(1)
    assert removal_fact(_state(10, [_dead(body)]), _state(11, []), 1) is None
    assert removal_fact(_state(10, [body]), _state(11, [body]), 1) is None
    assert removal_fact(_state(10, []), _state(11, []), 1) is None


def test_the_fact_is_frozen():
    fact = removal_fact(_state(10, [_body(1)]), _state(11, []), 1)
    with pytest.raises(FrozenInstanceError):
        fact.tick = 12  # type: ignore[misc]
