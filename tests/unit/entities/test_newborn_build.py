# Compliance IDs: WORLD-122
"""ArchetypeEntityFactory.build_newborn: the species' newborn body at CHILD, none of the archetype's job (M1 births, rulings v2.2 D3)."""
from dataclasses import replace

import pytest

from src.core.species import SenseProfileError, species_of
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers

from src.content.repository import CatalogRepository
from src.content.resolver import EntityArchetypeResolver
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import LifeStage
from src.engine.danger_reports import _defend_weight
from src.systems.lifecycle_systems.genetics import GeneticsSystem
from src.entities.archetype_factory import ArchetypeEntityFactory, NewbornBirth, declared_newborn_role
from src.entities.contract_builder import resolved_archetype_to_contract


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


def _parent(entity_id: int, kind: str, role: int, **properties):
    return (
        V2EntityBuilder(entity_id).kind(kind).location(3.0, 4.0)
        .identity(role=role, faction=Faction.TOWN_COUNCIL, properties=properties, occupation="worker")
        .navigation(home_position=(1.0, 2.0), leash_radius=6.0)
        .build()
    )


def _newborn(catalog, archetype_id="village_worker", entity_id=900, seed=42, mother_role=EntityRole.CITIZEN, mother_archetype=None, **mother_props):
    if mother_archetype is not None:  # the MOTHER's archetype (`archetype_id` above is the newborn's own archetype)
        mother_props["archetype_id"] = mother_archetype
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve(archetype_id))
    mother = _parent(1, contract.species_id, mother_role, **mother_props)
    mate = _parent(2, contract.species_id, mother_role)
    child = ArchetypeEntityFactory().build_newborn(
        entity_id, contract, NewbornBirth(mother, mate, (3.0, 4.0), 120, seed, GeneticsSystem.generate_profile_from_seed(1), GeneticsSystem.generate_profile_from_seed(2), "r1", declared_newborn_role(catalog, mother)[0]))
    return contract, mother, mate, child


def test_newborn_takes_the_archetype_body_and_none_of_its_job(catalog):
    contract, mother, mate, child = _newborn(catalog)
    assert child.kind == contract.species_id
    assert species_of(child) == species_of(mother) == contract.species_id and "species_id" not in child.identity.properties  # K8: the newborn's species is its kind (the parents' species), read through species_of; the mirror key is gone (main's step 5)
    assert (child.combat.hp, child.combat.max_hp, child.combat.atk, child.combat.def_stat) == (contract.hp, contract.max_hp, contract.atk, contract.def_stat)
    assert child.identity.occupation is None
    assert child.identity.life_stage == LifeStage.CHILD
    assert child.inventory.gold == 0 and not child.inventory.items
    assert child.identity.traits == set(contract.species_trait_ids) and contract.species_trait_ids
    assert child.identity.properties["archetype_id"] == catalog.get_species(contract.species_id).newborn_archetype
    for job_key in ("role_id", "profession_id", "skill_profile_id"):
        assert job_key not in child.identity.properties


def test_newborn_carries_its_species_newborn_archetype_id_not_the_mothers(catalog):
    child = _newborn(catalog, mother_archetype="frontier_guard")[3]
    assert child.identity.properties["archetype_id"] == catalog.get_species("human").newborn_archetype != "frontier_guard"


def test_a_body_with_no_archetype_id_loads_and_weighs_nothing(catalog):
    child = _newborn(catalog, archetype_id="frontier_guard")[3]
    bare = replace(child, identity=replace(child.identity, properties={k: v for k, v in child.identity.properties.items() if k != "archetype_id"}))
    configure_behavior_consumers(catalog)
    try:
        assert _defend_weight(child) == catalog.get_entity_archetype("frontier_guard").defend_weight
        assert _defend_weight(bare) == 0.0
    finally:
        reset_behavior_consumers()


def test_a_grown_raiders_child_is_a_raider(catalog):
    child = _newborn(catalog, archetype_id="goblin_raider", mother_archetype="goblin_raider")[3]
    grown = replace(child, identity=replace(child.identity, life_stage=LifeStage.ADULT))
    role, source = declared_newborn_role(catalog, grown)
    assert (role, source) == (EntityRole.MONSTER, "ARCHETYPE")
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve("goblin_raider"))
    grandchild = ArchetypeEntityFactory().build_newborn(
        901, contract, NewbornBirth(grown, grown, (3.0, 4.0), 240, 42, GeneticsSystem.generate_profile_from_seed(1), GeneticsSystem.generate_profile_from_seed(2), "r1", role))
    assert grandchild.identity.role == EntityRole.MONSTER


def test_newborn_birth_record_and_faction_follow_the_parents(catalog):
    _, mother, mate, child = _newborn(catalog, faction_id="town_council")
    assert (child.lifecycle.parent_a_entity_id, child.lifecycle.parent_b_entity_id, child.lifecycle.birth_tick) == (1, 2, 120)
    assert child.identity.faction == mother.identity.faction
    assert child.identity.properties["faction_id"] == "town_council"
    assert child.strategic.home_region_id == "r1"
    assert child.navigation.home_position is None  # a human keeps no home, so no anchor is copied (a homed kind takes its mother's home: tests/unit/entities/test_newborn_home.py)


def test_newborn_role_is_monster_only_for_a_monster_mother(catalog):
    # SETUP: the mothers now carry the archetype the role is read from (a MONSTER mother is a goblin_raider, a WORKER mother a village_worker); the claim and both assertions are unchanged.
    assert _newborn(catalog, mother_role=EntityRole.MONSTER, mother_archetype="goblin_raider")[3].identity.role == EntityRole.MONSTER
    assert _newborn(catalog, mother_role=EntityRole.WORKER, mother_archetype="village_worker")[3].identity.role == EntityRole.CITIZEN


def test_the_newborn_role_is_the_mothers_archetype_declaration_whatever_her_own_role_is(catalog):
    assert _newborn(catalog, mother_role=EntityRole.CITIZEN, mother_archetype="goblin_raider")[3].identity.role == EntityRole.MONSTER
    assert _newborn(catalog, mother_role=EntityRole.MONSTER, mother_archetype="village_worker")[3].identity.role == EntityRole.CITIZEN


def test_a_mother_with_no_archetype_or_an_unknown_one_gets_the_no_archetype_default_and_the_source_says_so(catalog):
    mother = _parent(1, "human", EntityRole.MONSTER)
    assert declared_newborn_role(catalog, mother) == (EntityRole.CITIZEN, "NO_ARCHETYPE_DEFAULT")
    assert declared_newborn_role(catalog, _parent(1, "human", EntityRole.MONSTER, archetype_id="no_such_archetype")) == (EntityRole.CITIZEN, "NO_ARCHETYPE_DEFAULT")
    assert declared_newborn_role(catalog, _parent(1, "human", EntityRole.CITIZEN, archetype_id="goblin_raider")) == (EntityRole.MONSTER, "ARCHETYPE")
    assert _newborn(catalog, mother_role=EntityRole.MONSTER)[3].identity.role == EntityRole.CITIZEN  # a mother with no archetype: CITIZEN whatever her own role


def test_newborn_copies_the_mothers_population_id_and_spawn_region_and_never_writes_none(catalog):
    props = _newborn(catalog, population_id="p1", spawn_region="r0")[3].identity.properties
    assert (props["population_id"], props["spawn_region"]) == ("p1", "r0")
    bare = _newborn(catalog)[3].identity.properties
    assert "population_id" not in bare and "spawn_region" not in bare


def test_personality_is_keyed_by_world_seed_and_newborn_id(catalog):
    a = _newborn(catalog, entity_id=900, seed=42)[3].identity.personality
    assert a == _newborn(catalog, entity_id=900, seed=42)[3].identity.personality
    assert a != _newborn(catalog, entity_id=901, seed=42)[3].identity.personality
    assert a != _newborn(catalog, entity_id=900, seed=43)[3].identity.personality


def test_newborn_omits_the_home_anchor_and_home_region_when_there_is_none_and_copies_no_reputation(catalog):
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve("village_worker"))
    bare = V2EntityBuilder(1).kind("human").location(3.0, 4.0).build()
    child = ArchetypeEntityFactory().build_newborn(
        900, contract, NewbornBirth(bare, bare, (3.0, 4.0), 5, 42, GeneticsSystem.generate_profile_from_seed(1), GeneticsSystem.generate_profile_from_seed(2)))
    assert child.navigation.home_position is None and child.strategic.home_region_id is None
    assert child.social.public_reputation == V2EntityBuilder(900).build().social.public_reputation


def _troll_contract_and_birth(catalog, **mother_props):
    """The troll newborn contract resolved while the catalog is GOOD (a bad sense profile already fails in the resolver), and the birth for it."""
    contract = resolved_archetype_to_contract(EntityArchetypeResolver(catalog).resolve(catalog.species["troll"].newborn_archetype))
    mother, mate = _parent(1, contract.species_id, EntityRole.CITIZEN, **mother_props), _parent(2, contract.species_id, EntityRole.CITIZEN)
    birth = NewbornBirth(mother, mate, (3.0, 4.0), 120, 42, GeneticsSystem.generate_profile_from_seed(1), GeneticsSystem.generate_profile_from_seed(2), "r1")
    return contract, birth


@pytest.fixture()
def break_troll_senses(catalog):
    """Installs the module catalog as the warmed one the build paths read, then breaks the troll's sense profile; call the returned function AFTER the contract is resolved."""
    troll = catalog.species["troll"]
    configure_behavior_consumers(catalog)

    def _break():
        catalog.species["troll"] = troll.model_copy(update={"sense_profile": "nope"})
        configure_behavior_consumers(catalog)

    try:
        yield _break
    finally:
        catalog.species["troll"] = troll
        reset_behavior_consumers()


def test_a_newborn_of_a_species_with_no_usable_sense_profile_is_refused_at_build_newborn(catalog, break_troll_senses):
    contract, birth = _troll_contract_and_birth(catalog)
    break_troll_senses()
    with pytest.raises(SenseProfileError):
        ArchetypeEntityFactory().build_newborn(900, contract, birth)


def test_a_newborn_of_a_species_with_a_usable_sense_profile_is_built(catalog, break_troll_senses):
    contract, birth = _troll_contract_and_birth(catalog)
    child = ArchetypeEntityFactory().build_newborn(900, contract, birth)
    assert child.kind == contract.species_id == "troll"


def test_the_checked_contract_is_the_newborns_not_the_mothers(catalog, break_troll_senses, monkeypatch):
    """The mother names a different archetype in her own properties; the contract that build_newborn checks (recorded at the call) AND builds from is the NEWBORN's, whose archetype_id is the species' newborn_archetype. The
    SenseProfileError for a species with a declared-but-missing profile does not itself name the archetype, so the check is on the contract the guard received. Senses resolve by species, so the profile is the same either
    way: this proves which contract is checked and used, not per-archetype senses (out of scope, rpg-designer-ubuntu section 28)."""
    import src.entities.archetype_factory as factory
    contract, birth = _troll_contract_and_birth(catalog, mother_archetype_id="a_different_archetype")
    assert contract.archetype_id == catalog.species["troll"].newborn_archetype and birth.mother.identity.properties["mother_archetype_id"] == "a_different_archetype"
    seen = []
    real = factory.require_archetype_senses
    monkeypatch.setattr(factory, "require_archetype_senses", lambda c: (seen.append(c.archetype_id), real(c))[1])
    child = ArchetypeEntityFactory().build_newborn(900, contract, birth)
    assert seen == [contract.archetype_id] and child.kind == contract.species_id
    break_troll_senses()
    seen.clear()
    with pytest.raises(SenseProfileError):
        ArchetypeEntityFactory().build_newborn(901, contract, birth)
    assert seen == [contract.archetype_id]


def test_a_compiled_population_species_with_a_newborn_archetype_and_no_usable_sense_profile_fails_at_compile(catalog):
    """(D)(a): every mother in a compiled world is a body of a declared population species, and compile refuses a population species with no usable sense profile (PERC-02a), so a newborn species that
    declares a newborn_archetype is checked before tick 0. Planted world: crowded_frontier with goblin (newborn_archetype set) declaring a sense profile that does not exist."""
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository
    spec, context = WorldRepository("data/worlds").load_world_with_context("crowded_frontier")
    goblin = catalog.species["goblin"]
    assert goblin.newborn_archetype is not None
    catalog.species["goblin"] = goblin.model_copy(update={"sense_profile": "nope"})
    configure_behavior_consumers(catalog)
    try:
        with pytest.raises(SenseProfileError, match="goblin"):
            WorldCompiler.compile(spec, 42, context=context)
    finally:
        catalog.species["goblin"] = goblin
        reset_behavior_consumers()
