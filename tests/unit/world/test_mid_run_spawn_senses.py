"""PERC-02a on the mid-run spawners: every ``EntityGenerator.spawn_*`` path refuses a content species with no usable sense profile, and the world compile refuses one before any tick
(TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK; STRAT-352)."""
from __future__ import annotations

import logging
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from src.content import common_knowledge_seed
from src.content.repository import CatalogRepository, check_sense_profiles
from src.core.species import SenseProfileError
from src.engine.behavior_consumers import (
    configure_behavior_consumers,
    reset_behavior_consumers,
)
from src.systems.world_systems.generator import EntityGenerator
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

# A species that no committed build refuses without the all-species load check: it bears no newborns and `urban_political` populates none of it.
IDLE_SPECIES = "dragonkin"

SPAWNS = {
    "spawn_hero": ("human", lambda gen: gen.spawn_hero((1.0, 1.0))),
    "spawn_monster": ("goblin", lambda gen: gen.spawn_monster((1.0, 1.0), species="goblin", occupation="goblin")),
    "spawn_magical_demonic_entity": ("goblin", lambda gen: gen.spawn_magical_demonic_entity((1.0, 1.0), kind="goblin")),
    "spawn_goblin": ("goblin", lambda gen: gen.spawn_goblin((1.0, 1.0))),
}


@pytest.fixture(scope="module")
def catalog() -> CatalogRepository:
    """The committed content, loaded once."""
    repo = CatalogRepository("data/content")
    repo.load_all()
    return repo


@pytest.fixture()
def installed(catalog: CatalogRepository) -> Iterator[Callable[[str], None]]:
    """`catalog` as the warmed one the build paths read, with a helper that gives one species a sense profile that does not exist."""
    saved = dict(catalog.species)

    def break_species(species_id: str) -> None:
        catalog.species[species_id] = catalog.species[species_id].model_copy(update={"sense_profile": "nope"})

    configure_behavior_consumers(catalog)
    try:
        yield break_species
    finally:
        catalog.species.update(saved)
        reset_behavior_consumers()


@pytest.mark.parametrize("method", sorted(SPAWNS))
def test_every_spawn_path_refuses_a_content_species_without_a_usable_profile(installed: Callable[[str], None], method: str) -> None:
    """Each spawn method raises and names itself."""
    species_id, spawn = SPAWNS[method]
    installed(species_id)
    with pytest.raises(SenseProfileError, match=f"EntityGenerator.{method}:"):
        spawn(EntityGenerator(seed=1))


@pytest.mark.parametrize("method", sorted(SPAWNS))
def test_every_spawn_path_builds_a_profiled_species(installed: Callable[[str], None], method: str) -> None:
    """The check does not change what a profiled species builds."""
    species_id, spawn = SPAWNS[method]
    assert spawn(EntityGenerator(seed=1)).kind == species_id


def test_a_kind_that_is_not_in_content_still_spawns(installed: Callable[[str], None]) -> None:
    """A kind with no species entry keeps the baseline senses."""
    mob = EntityGenerator(seed=1).spawn_monster((1.0, 1.0), species="bear", occupation="bear")
    assert mob.kind == "bear"


def test_every_species_a_spawner_names_in_source_resolves_a_profile(catalog: CatalogRepository) -> None:
    """The species the spawners name are all profiled in committed content."""
    for species_id in ("human", "goblin", "dragonkin"):
        assert catalog.get_sense_profile(catalog.species[species_id].sense_profile) is not None, species_id


def _content_with_a_dangling_profile(tmp_path: Path, species_id: str) -> Path:
    content = tmp_path / "content"
    shutil.copytree("data/content", content)
    species = content / "living" / "species.yaml"
    lines = species.read_text().split("\n")
    at = next(i for i, line in enumerate(lines) if line.strip() == f'- id: "{species_id}"')
    sense = next(i for i in range(at, len(lines)) if lines[i].strip().startswith("sense_profile:"))
    lines[sense] = '  sense_profile: "nope"'
    species.write_text("\n".join(lines))
    return content


def test_the_all_species_check_refuses_a_dangling_profile_on_a_species_that_bears_no_newborns(catalog: CatalogRepository, tmp_path: Path) -> None:
    """A species no build path reaches is still refused."""
    assert catalog.species[IDLE_SPECIES].reproduction_profile is None
    content = _content_with_a_dangling_profile(tmp_path, IDLE_SPECIES)
    repo = CatalogRepository(str(content))
    repo.load_all()  # the load itself accepts it, so the validator can report it
    with pytest.raises(SenseProfileError, match=f"'{IDLE_SPECIES}'"):
        check_sense_profiles(repo)


def test_the_compile_path_refuses_it_before_tick_zero_and_does_not_log_it_away(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    """The path the gate worlds build on (``WorldCompiler.compile``), with the content directory read from disk: the error is raised, not turned into a WARNING."""
    spec, context = WorldRepository("data/worlds").load_world_with_context("urban_political")
    content = str(_content_with_a_dangling_profile(tmp_path, IDLE_SPECIES))
    original = CatalogRepository.__init__

    def redirected(self: CatalogRepository, content_dir: str | None = None) -> None:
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
