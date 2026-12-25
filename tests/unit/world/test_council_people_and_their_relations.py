"""The hero trio are the council's people (M1 item 8, stage 8d): whose bodies they are, and how a council body stands to the other peoples."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.ai.goals.scorers import CombatEngageScorer
from src.content.repository import CatalogRepository
from src.content_semantics.faction import (
    are_entities_hostile,
    configure_faction_semantics_service,
    get_faction_id_str,
    reset_faction_semantics_service,
)
from src.content_semantics.relation import RelationContext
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
from tests.helpers.clock import DAY_WORLD_TIME

TICK = 100
# Who a council-held town serves: a person of each catalog faction, all of a species that keeps coin, so only the faction decides.
REFUSED = frozenset({"goblin_warband", "bandit_company", "orc_clan", "moon_cult", "undead_remnants", "dragon_cult"})
# The council bodies that meet a lizardfolk: a member of the trio, a townsperson, and a town guard (no engage path of its own: hostility never reads the role).
COUNCIL_BODIES = [pytest.param(EntityRole.HERO, "hero", id="trio"), pytest.param(EntityRole.CITIZEN, None, id="townsperson"),
                  pytest.param(EntityRole.GUARD, None, id="guard")]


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


def _day(*bodies):
    """The bodies in one state by day, so sight does not decide the answer."""
    return AuthoritativeState(tick=TICK, seed=1, entities={b.id: b for b in bodies}, world_time=DAY_WORLD_TIME)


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
    state = _day(a, b)
    assert relation(a, b, state=state) is not Relation.FACTION_HOSTILE
    assert LegalityServiceV2.verify_attack_legality(a, b, state) == (
        False, ReasonCode.FRIENDLY_FIRE_ILLEGAL)


def test_no_row_names_the_hero_guild_and_only_two_other_perspectives_do(catalog):
    assert [r.id for r in catalog.faction_relationships.values() if "hero_guild" in (r.source_faction, r.target_faction)] == []
    naming = [p.id for p in catalog.perspectives.values() if any("hero_guild" in group for group in (p.projected_labels or {}).values())]
    assert sorted(naming) == ["swamp_tribe_perspective", "wild_beast_pack_perspective"]


@pytest.mark.parametrize("faction_id,species", [("wild_beast_pack", "wolf"), ("swamp_tribe", "lizardfolk")])
def test_a_body_still_built_as_hero_guild_and_a_wolf_or_a_lizardfolk_are_enemies_both_ways(catalog, faction_id, species):
    """Until stage 8e removes the faction: the campaign and scenario runners build bodies with the HERO_GUILD bucket and no catalog faction id. No
    relationship row covers these pairs, so the other side rests on `hero_guild` in its perspective. No species is passed, so no species
    relation can stand in for it. For the wild_beast_pack half this proves the faction lookup only: a compiled wolf (a body with a diet, in a wild
    faction) is judged by appraisal and never reaches that lookup in a fight decision. Remove this test and the two entries with the faction."""
    hero = V2EntityBuilder(1).kind("human").location(10.0, 10.0).identity(role=EntityRole.HERO, faction=Faction.HERO_GUILD).build()
    other = _body(catalog, 2, faction_id, pos=(11.0, 10.0), species=species)
    engaged = RelationContext(distance=1.0, combat_engaged=True)
    assert get_faction_id_str(hero) == "hero_guild"
    assert are_entities_hostile(other, hero, engaged)
    assert are_entities_hostile(hero, other, engaged)


# ---------------------------------------------------------------- an attacked council body answers a lizardfolk (AGENCY-07, "when to fight back")

@pytest.mark.parametrize("role,occupation", COUNCIL_BODIES)
def test_a_council_body_hit_by_a_lizardfolk_fights_back_or_flees(catalog, role, occupation):
    """The tactical choice only. In a tick the combat posture may still withhold the blow (the kernel scenario of the council town shows both outcomes)."""
    lizardfolk = _body(catalog, 2, "swamp_tribe", pos=(11.0, 10.0), species="lizardfolk")
    victim = _hit_by(_body(catalog, 1, "town_council", role=role, occupation=occupation), lizardfolk)
    state = _day(victim, lizardfolk)
    assert relation(victim, lizardfolk, state=state) is Relation.FACTION_HOSTILE
    assert relation(lizardfolk, victim, state=state) is Relation.FACTION_HOSTILE

    intent = TacticalDecisionSystem.evaluate_entity_intent(state, victim, neighbors=[lizardfolk])
    payload = (intent.task.payload_set or {}) if intent.task else {}
    fights = payload.get("action") in ("ATTACK", "SKILL") and payload.get("target_id") == lizardfolk.id
    flees = intent.navigation is not None and intent.navigation.movement_mode_set == MovementMode.RETREAT
    assert fights or flees, f"an attacked council body does nothing about its attacker: {intent}"


def test_tactics_do_not_count_an_unengaged_lizardfolk_past_five_tiles_as_hostile(catalog):
    """The tactical layer; goal scoring gives the same answer (the next test)."""
    townsperson = _body(catalog, 1, "town_council")
    far = _body(catalog, 2, "swamp_tribe", pos=(17.0, 10.0), species="lizardfolk")
    assert relation(townsperson, far, state=_day(townsperson, far)) is not Relation.FACTION_HOSTILE


@pytest.mark.parametrize("role", [pytest.param(EntityRole.CITIZEN, id="townsperson"), pytest.param(EntityRole.GUARD, id="guard")])
@pytest.mark.parametrize("tiles,hit,chosen", [(5, False, True), (6, False, False), (7, False, False), (10, False, False), (7, True, True), (10, True, True), (11, True, False)])
def test_a_townsperson_or_guard_chooses_to_fight_a_far_lizardfolk_only_once_a_fight_is_on(catalog, role, tiles, hit, chosen):
    """Goal scoring reads the pair's real engagement, as tactics do: the contextual row is an enemy within 5 tiles, or as far as the scorer looks (10) after a hit."""
    lizardfolk = _body(catalog, 2, "swamp_tribe", pos=(10.0 + tiles, 10.0), species="lizardfolk")
    body = _body(catalog, 1, "town_council", role=role)
    body = _hit_by(body, lizardfolk) if hit else body
    score = CombatEngageScorer().score(body, _day(body, lizardfolk))
    assert (score.target_entity_id == lizardfolk.id and score.utility > 0.0) is chosen


@pytest.mark.parametrize("hit", [False, True])
def test_a_lizardfolk_reads_the_town_as_an_intruder_and_chooses_that_fight_only_once_it_is_on(catalog, hit):
    """The other direction has no 5-tile rule: its perspective makes the town an intruder, which counts in a fight only (nothing detects trespass yet,
    TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS)."""
    townsperson = _body(catalog, 1, "town_council")
    lizardfolk = _body(catalog, 2, "swamp_tribe", pos=(13.0, 10.0), species="lizardfolk")
    lizardfolk = _hit_by(lizardfolk, townsperson) if hit else lizardfolk
    score = CombatEngageScorer().score(lizardfolk, _day(townsperson, lizardfolk))
    assert (score.target_entity_id == townsperson.id and score.utility > 0.0) is hit


def test_a_plainly_hostile_row_is_chosen_at_seven_tiles_before_any_hit(catalog):
    orc, goblin = _body(catalog, 1, "orc_clan", species="orc"), _body(catalog, 2, "goblin_warband", pos=(17.0, 10.0), species="goblin")
    score = CombatEngageScorer().score(orc, _day(orc, goblin))
    assert score.target_entity_id == goblin.id and score.utility > 0.0
