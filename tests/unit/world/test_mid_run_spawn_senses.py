"""PERC-02a on the mid-run spawners: every ``EntityGenerator.spawn_*`` path refuses a content species with no usable sense profile, and the world compile refuses one before any tick
(TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK; STRAT-352)."""
from __future__ import annotations

import logging
import shutil

import pytest

from src.content.repository import CatalogRepository, check_sense_profiles
from src.core.species import SenseProfileError
from src.systems.world_systems.generator import EntityGenerator

# A species that no committed build refuses without the all-species load check: it bears no newborns and `urban_political` populates none of it.
IDLE_SPECIES = "dragonkin"

SPAWNS = {
    "spawn_hero": ("human", lambda gen: gen.spawn_hero((1.0, 1.0))),
    "spawn_monster": ("goblin", lambda gen: gen.spawn_monster((1.0, 1.0), species="goblin", occupation="goblin")),
    "spawn_magical_demonic_entity": ("goblin", lambda gen: gen.spawn_magical_demonic_entity((1.0, 1.0), kind="goblin")),
    "spawn_goblin": ("goblin", lambda gen: gen.spawn_goblin((1.0, 1.0))),
}


@pytest.fixture(scope="module")
def catalog():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


@pytest.fixture()
def installed(catalog):
    """`catalog` as the warmed one the build paths read, with a helper that gives one species a sense profile that does not exist."""
    from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
    saved = dict(catalog.species)

    def break_species(species_id):
        catalog.species[species_id] = catalog.species[species_id].model_copy(update={"sense_profile": "nope"})

    configure_behavior_consumers(catalog)
    try:
        yield break_species
    finally:
        catalog.species.update(saved)
        reset_behavior_consumers()


@pytest.mark.parametrize("method", sorted(SPAWNS))
def test_every_spawn_path_refuses_a_content_species_without_a_usable_profile(installed, method):
    species_id, spawn = SPAWNS[method]
    installed(species_id)
    with pytest.raises(SenseProfileError, match=f"EntityGenerator.{method}:"):
        spawn(EntityGenerator(seed=1))


@pytest.mark.parametrize("method", sorted(SPAWNS))
def test_every_spawn_path_builds_a_profiled_species(installed, method):
    species_id, spawn = SPAWNS[method]
    assert spawn(EntityGenerator(seed=1)).kind == species_id


def test_a_kind_that_is_not_in_content_still_spawns(installed):
    mob = EntityGenerator(seed=1).spawn_monster((1.0, 1.0), species="bear", occupation="bear")
    assert mob.kind == "bear"


def test_every_species_a_spawner_names_in_source_resolves_a_profile(catalog):
    for species_id in ("human", "goblin", "dragonkin"):
        assert catalog.get_sense_profile(catalog.species[species_id].sense_profile) is not None, species_id


def _content_with_a_dangling_profile(tmp_path, species_id):
    content = tmp_path / "content"
    shutil.copytree("data/content", content)
    species = content / "living" / "species.yaml"
    lines = species.read_text().split("\n")
    at = next(i for i, line in enumerate(lines) if line.strip() == f'- id: "{species_id}"')
    sense = next(i for i in range(at, len(lines)) if lines[i].strip().startswith("sense_profile:"))
    lines[sense] = '  sense_profile: "nope"'
    species.write_text("\n".join(lines))
    return content


def test_the_all_species_check_refuses_a_dangling_profile_on_a_species_that_bears_no_newborns(catalog, tmp_path):
    assert catalog.species[IDLE_SPECIES].reproduction_profile is None
    content = _content_with_a_dangling_profile(tmp_path, IDLE_SPECIES)
    repo = CatalogRepository(str(content))
    repo.load_all()  # the load itself accepts it, so the validator can report it
    with pytest.raises(SenseProfileError, match=f"'{IDLE_SPECIES}'"):
        check_sense_profiles(repo)


def test_the_compile_path_refuses_it_before_tick_zero_and_does_not_log_it_away(tmp_path, monkeypatch, caplog):
    """The path the gate worlds build on (``WorldCompiler.compile``), with the content directory read from disk: the error is raised, not turned into a WARNING."""
    from src.content import common_knowledge_seed
    from src.engine.behavior_consumers import reset_behavior_consumers
    from src.worldbuilding.compiler import WorldCompiler
    from src.worldbuilding.repository import WorldRepository

    spec, context = WorldRepository("data/worlds").load_world_with_context("urban_political")
    content = str(_content_with_a_dangling_profile(tmp_path, IDLE_SPECIES))
    original = CatalogRepository.__init__

    def redirected(self, content_dir=None):
        original(self, content if content_dir in (None, "data/content") else content_dir)

    monkeypatch.setattr(CatalogRepository, "__init__", redirected)
    monkeypatch.setattr(common_knowledge_seed, "_fallback_catalog", None)
    reset_behavior_consumers()
    try:
        with caplog.at_level(logging.WARNING), pytest.raises(SenseProfileError, match=f"'{IDLE_SPECIES}'"):
            WorldCompiler.compile(spec, 42, context=context)
        assert not [r for r in caplog.records if IDLE_SPECIES in r.getMessage()]
    finally:
        reset_behavior_consumers()
