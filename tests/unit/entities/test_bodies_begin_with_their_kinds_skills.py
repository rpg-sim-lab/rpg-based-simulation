"""A kind's own row offers skills (``natural_skills``): every way a body is made gives it them, a survivor keeps what it saved, and the load refuses an offer the kind
cannot use (TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY)."""
import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

import src.content.common_knowledge_seed as seed
from src.content.repository import CatalogRepository
from src.content.requirements import body_facts
from src.content.resolver import EntityArchetypeResolver
from src.content.skill_checks import SkillUnlockError
from src.content.skills import Offer, natural_offers, starting_skills
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole
from src.core.state import AttributeComponent, AuthoritativeState
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.evolution import EvolutionSystem
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext, NewbornBirth
from src.entities.contract_builder import resolved_archetype_to_contract
from src.progression.leveling import LevelingService
from src.systems.world_systems.generator import EntityGenerator
from src.worldassembly.entity_spawner import WorldEntitySpawner
from src.worldbuilding.founder_content import with_declared_content
from tests.helpers.entities import make_entity
from tests.unit.domains.campaigns.test_carry_forward_birth_gift import _carry, _rebuilt
from tests.unit.worldassembly.test_entity_spawner_legacy_guard import _profile

REAL = Path("data/content")
SPECIES = "living/species.yaml"
OFFERED = {"wolf": {"bite"}, "spider": {"bite"}, "lizardfolk": {"bite"}, "orc": {"HEAVY_STRIKE"}, "undead": {"HEAVY_STRIKE"}, "spirit": {"arcane_burst"}}


def _contract(archetype_id):
    return resolved_archetype_to_contract(EntityArchetypeResolver(seed.warmed_catalog()).resolve(archetype_id))


def _newborn():
    parents = [V2EntityBuilder(i).kind("wolf").location(1.0, 1.0).build() for i in (1, 2)]
    birth = NewbornBirth(parents[0], parents[1], (1.0, 1.0), 120, 42, None, "r1", EntityRole.MONSTER)
    return ArchetypeEntityFactory().build_newborn(900, _contract("hungry_wolf"), birth)


def _camp_spawn():
    state = AuthoritativeState(tick=700, seed=42)
    return EntityGenerator.for_state(state).spawn_monster((0.0, 0.0), state=state, species="orc", occupation="orc_warrior")


WAYS = {
    "founder": lambda: with_declared_content(V2EntityBuilder(1).kind("wolf"), None, "wolf", "pop").build(),
    "catalog_spawn": lambda: ArchetypeEntityFactory().build_entity(1, _contract("hungry_wolf"), EntitySpawnContext()),
    "risen": lambda: ArchetypeEntityFactory().build_risen(1, _contract("orc_brute"), (0.0, 0.0), 10, 42),
    "newborn": _newborn,
    "camp_spawn": _camp_spawn,
    "old_guard": lambda: WorldEntitySpawner()._spawn_legacy_guard(1, _profile(species_id="spirit"), EntitySpawnContext(), seed=42),
}


@pytest.mark.parametrize("way", sorted(WAYS))
def test_a_body_made_this_way_begins_with_its_kinds_skill(way):
    body = WAYS[way]()
    assert set(body.identity.learned_skills) == OFFERED[body.kind]


def test_the_shipped_kinds_offer_what_the_table_says_and_no_other():
    repo = _shipped()
    assert {key: set(row.natural_skills) for key, row in repo.species.items() if row.natural_skills} == OFFERED


@pytest.mark.parametrize("saved", [(), ("power_strike",)], ids=["none", "one"])
def test_a_campaign_survivor_keeps_exactly_its_saved_skills(saved):
    assert set(_rebuilt(_carry(kind="wolf", learned_skills=saved)).identity.learned_skills) == set(saved)


def test_a_wolf_from_before_the_change_learns_bite_at_its_next_level():
    body = make_entity(1, kind="wolf", evolution_level=1)
    assert not body.identity.learned_skills
    xp = LevelingService.get_xp_required(1) - body.identity.evolution_points
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate(evolution_points_delta=xp))})
    learned = EvolutionSystem.evaluate(AuthoritativeState(tick=1, seed=1, entities={1: body}), update).entity_updates[1].identity
    assert learned.learned_skills == ["bite"] and learned.skill_sources == (("bite", "natural"),)


@pytest.mark.parametrize("archetype_id, learns", [("arcane_mage", True), ("apprentice_mage", False)], ids=["offered", "not_offered"])
def test_a_mage_without_fireball_gets_it_at_its_next_level_from_its_archetype_alone(archetype_id, learns):
    born = ArchetypeEntityFactory().build_entity(1, _contract(archetype_id), EntitySpawnContext())
    body = replace(born, identity=replace(born.identity, learned_skills=set(), evolution_level=1))
    xp = LevelingService.get_xp_required(1) - body.identity.evolution_points
    update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate(evolution_points_delta=xp))})
    learned = EvolutionSystem.evaluate(AuthoritativeState(tick=1, seed=1, entities={1: body}), update).entity_updates[1].identity
    assert (("fireball", "archetype") in learned.skill_sources) is learns


def test_starting_skills_takes_any_source_and_only_what_the_body_can_learn():
    offers = (Offer("power_strike", "archetype"), Offer("bite", "natural"))
    assert starting_skills(offers, body_facts("wolf", (), AttributeComponent(strength=9), ())) == ("bite",)
    assert starting_skills((), body_facts("wolf", (), AttributeComponent(), ())) == ()
    assert natural_offers("no_such_kind") == ()


def _shipped(root=REAL):
    repo = CatalogRepository(str(root))
    repo.load_all(strict=True)
    return repo


def _content_where(tmp_path, kind, skills, traits=()):
    """A copy of the shipped content where `kind` offers `skills` and also has `traits`."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / SPECIES
    records = yaml.safe_load(path.read_text())
    row = next(record for record in records if record["id"] == kind)
    row["natural_skills"] = list(skills)
    row["natural_traits"] = [*row["natural_traits"], *traits]
    path.write_text(yaml.safe_dump(records))
    return root


@pytest.mark.parametrize("kind, skill, problem", [
    ("troll", "no_such_skill", "for which progression/skills.yaml has no valid row"),
    ("troll", "bite", "which requires {'trait': 'strong_jaws'} that the kind does not have"),
    ("troll", "power_strike", "which requires {'wits': 'medium'} that the kind does not have"),
], ids=["no_row", "trait", "wits"])
def test_a_kind_offering_what_it_cannot_use_is_refused_naming_the_file_and_row(tmp_path, kind, skill, problem):
    with pytest.raises(SkillUnlockError) as refused:
        _shipped(_content_where(tmp_path, kind, [skill]))
    assert str(refused.value) == f"living/species.yaml: species '{kind}' offers skill '{skill}', {problem}"


def test_a_newborn_begins_with_its_kinds_skills_and_none_of_its_archetypes(tmp_path, monkeypatch):
    root = _content_where(tmp_path, "wolf", [])
    path = root / "entities/entity_archetypes.yaml"
    records = yaml.safe_load(path.read_text())
    next(record for record in records if record["id"] == "hungry_wolf")["starting_skills"] = ["bite"]
    path.write_text(yaml.safe_dump(records))
    changed = _shipped(root)
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: changed)

    assert set(WAYS["catalog_spawn"]().identity.learned_skills) == {"bite"}
    assert set(_newborn().identity.learned_skills) == set()


def test_a_troll_gets_heavy_strike_by_rows_alone(tmp_path, monkeypatch):
    changed = _shipped(_content_where(tmp_path, "troll", ["HEAVY_STRIKE"], ["heavy_arms"]))
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: changed)
    state = AuthoritativeState(tick=700, seed=42)
    troll = EntityGenerator.for_state(state).spawn_monster((0.0, 0.0), state=state, species="troll", occupation="brute")
    assert set(troll.identity.learned_skills) == {"HEAVY_STRIKE"}
