"""The hero trio are the council's people (M1 item 8, stage 8d): whose bodies they are, and how a council body stands to the other peoples."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.content.repository import CatalogRepository
from src.content_semantics.faction import (
    configure_faction_semantics_service,
    get_faction_id_str,
    reset_faction_semantics_service,
)
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction, ReasonCode
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState, BuildingState, RegionState
from src.engine import behavior_consumers
from src.engine.hostility import Relation, relation
from src.engine.legality import LegalityServiceV2
from src.engine.serves import serves
from src.engine.tactical import TacticalDecisionSystem
from src.systems.world_systems.generator import EntityGenerator

TICK = 100
# Who a council-held town serves: a person of each catalog faction, all of a species that keeps coin, so only the faction decides.
REFUSED = frozenset({"goblin_warband", "bandit_company", "orc_clan", "moon_cult", "undead_remnants", "dragon_cult"})
# The two council bodies that meet a lizardfolk: a member of the trio, and a townsperson.
COUNCIL_BODIES = [pytest.param(EntityRole.HERO, "hero", id="trio"), pytest.param(EntityRole.CITIZEN, None, id="townsperson")]


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


@pytest.fixture(autouse=True)
def _content(catalog):
    configure_faction_semantics_service(catalog)
    behavior_consumers.configure_behavior_consumers(catalog)
    yield
    behavior_consumers.reset_behavior_consumers()
    reset_faction_semantics_service()


def _body(catalog, eid, faction_id, pos=(10.0, 10.0), species="human", role=EntityRole.CITIZEN, occupation=None):
    bucket = Faction[catalog.get_faction(faction_id).legacy_engine_bucket]
    return (V2EntityBuilder(eid).kind(species).location(*pos)
            .identity(role=role, faction=bucket, occupation=occupation, properties={"species_id": species, "faction_id": faction_id})
            .combat(hp=100, max_hp=100, atk=10, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).build())


def _hit_by(body, attacker):
    """`body` as it stands after a blow from `attacker` landed on the last tick (the typed hit record)."""
    return replace(body, combat=replace(body.combat, hp=body.combat.hp - 8, last_attacker_id=attacker.id, last_hit_tick=TICK - 1, last_hit_damage=8,
                                        last_hit_attackers=(attacker.id,), last_hit_damages=(8,)))


# ---------------------------------------------------------------- bodies

def test_a_spawned_hero_is_a_council_body_whose_work_is_adventuring():
    hero = EntityGenerator(7).spawn_hero((5.0, 5.0))
    assert hero.identity.faction == Faction.TOWN_COUNCIL
    assert get_faction_id_str(hero) == "town_council"
    assert hero.identity.occupation == "hero"


# ---------------------------------------------------------------- who a council town serves

def test_a_council_town_serves_every_people_but_its_declared_enemies(catalog):
    """The whole table on purpose: orc_clan is refused because its own row toward the town is hostile (accepted by the owner, #1093 7942190282)."""
    town = RegionState(id="hometown", name="Hometown", bounds=(0, 0, 20, 20), kind="TOWN", owner_faction_id=Faction.TOWN_COUNCIL)
    inn = BuildingState(id=1, kind="inn", position=(5, 5), functional=True)
    state = AuthoritativeState(tick=1, seed=1, regions={"hometown": town}, buildings={1: inn})
    refused = {f for f in catalog.factions if not serves(state, _body(catalog, 5, f), inn)}
    assert refused == REFUSED


# ---------------------------------------------------------------- the re-keyed rows

@pytest.mark.parametrize("attacker,target", [("forest_wardens", "town_council"), ("town_council", "forest_wardens")])
def test_the_wardens_and_the_council_are_declared_friends_and_may_not_strike_each_other(catalog, attacker, target):
    assert any(r.source_faction == attacker and r.target_faction == target for r in catalog.faction_relationships.values())
    a, b = _body(catalog, 1, attacker), _body(catalog, 2, target, pos=(11.0, 10.0))
    assert relation(a, b, night=False, tick=TICK) is not Relation.FACTION_HOSTILE
    assert LegalityServiceV2.verify_attack_legality(a, b, AuthoritativeState(tick=TICK, seed=1, entities={1: a, 2: b})) == (
        False, ReasonCode.FRIENDLY_FIRE_ILLEGAL)


def test_no_row_and_no_other_perspective_names_the_hero_guild(catalog):
    assert [r.id for r in catalog.faction_relationships.values() if "hero_guild" in (r.source_faction, r.target_faction)] == []
    naming = [p.id for p in catalog.perspectives.values() if any("hero_guild" in group for group in (p.projected_labels or {}).values())]
    assert naming == []


# ---------------------------------------------------------------- an attacked council body answers a lizardfolk (AGENCY-07, "when to fight back")

@pytest.mark.parametrize("role,occupation", COUNCIL_BODIES)
def test_a_council_body_hit_by_a_lizardfolk_fights_back_or_flees(catalog, role, occupation):
    lizardfolk = _body(catalog, 2, "swamp_tribe", pos=(11.0, 10.0), species="lizardfolk")
    victim = _hit_by(_body(catalog, 1, "town_council", role=role, occupation=occupation), lizardfolk)
    state = AuthoritativeState(tick=TICK, seed=1, entities={1: victim, 2: lizardfolk})
    assert relation(victim, lizardfolk, night=False, tick=TICK) is Relation.FACTION_HOSTILE
    assert relation(lizardfolk, victim, night=False, tick=TICK) is Relation.FACTION_HOSTILE

    intent = TacticalDecisionSystem.evaluate_entity_intent(victim, state, neighbors=[lizardfolk])
    payload = (intent.task.payload_set or {}) if intent.task else {}
    fights = payload.get("action") in ("ATTACK", "SKILL") and payload.get("target_id") == lizardfolk.id
    flees = intent.navigation is not None and intent.navigation.movement_mode_set == MovementMode.RETREAT
    assert fights or flees, f"an attacked council body does nothing about its attacker: {intent}"


def test_a_lizardfolk_far_off_that_has_struck_nobody_is_no_enemy_of_the_council(catalog):
    """The row is contextual: beyond 5 tiles, with no blow struck and no step toward the body, there is nothing to answer."""
    townsperson = _body(catalog, 1, "town_council")
    far = _body(catalog, 2, "swamp_tribe", pos=(17.0, 10.0), species="lizardfolk")
    assert relation(townsperson, far, night=False, tick=TICK) is not Relation.FACTION_HOSTILE
