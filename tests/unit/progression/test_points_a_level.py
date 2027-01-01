"""
TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE

A kind's row may say how many points a level is worth (``points_a_level``). A row that says nothing has the general number, the sum of
``attribute_gain_per_level``. The attributes not open to choice grow as written; the body places the rest.
"""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from src.content.progression_settings import (
    ProgressionSettings,
    ProgressionSettingsError,
    progression_settings,
)
from src.content.repository import CatalogRepository, check_points_a_level
from src.content.settings_schema import PROGRESSION_SETTINGS_ID
from src.content_semantics.level_points import level_points
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, EntityState
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.evolution import EvolutionSystem
from src.engine.level_up_choice import choose_level_up_growth
from src.progression.leveling import LevelingService
from tests.helpers.level_up import settings_with_only, settings_with_two_closed

REAL = Path("data/content")
SPECIES_FILE = "living/species.yaml"
#: The table of the plan; every kind not in it has the general number.
OWN_PACE = {"goblin": 11, "wolf": 11, "elf": 13, "orc": 13, "troll": 15, "dragonkin": 20}


@pytest.fixture(scope="module")
def catalog() -> CatalogRepository:
    """The shipped catalog."""
    repo = CatalogRepository(str(REAL))
    repo.load_all()
    return repo


def _general(settings: ProgressionSettings) -> int:
    return sum(settings.attribute_gain_per_level.values())


def _body(kind: str) -> EntityState:
    return (V2EntityBuilder(1).kind(kind).location(0.0, 0.0)
            .identity(evolution_level=1)
            .aptitude(vit_apt=1.0, str_apt=1.0, end_apt=1.0, agi_apt=1.0)
            .lifecycle(active=True).build())


def test_every_kind_has_its_own_number_or_the_general_one(catalog: CatalogRepository) -> None:
    """The whole shipped catalog against the table of the plan."""
    settings = progression_settings(catalog)
    assert set(OWN_PACE) <= set(catalog.species)
    for species_id, species in catalog.species.items():
        assert level_points(species, settings) == OWN_PACE.get(species_id, _general(settings)), species_id
    assert level_points(None, settings) == _general(settings)


@pytest.mark.parametrize("kind", ["troll", "goblin", "human"])
def test_three_levels_give_three_times_the_points_of_one(catalog: CatalogRepository, kind: str) -> None:
    """The points of one level are multiplied, not the total."""
    settings = progression_settings(catalog)
    one = level_points(catalog.species[kind], settings)
    assert sum(points for _, points in choose_level_up_growth(_body(kind), settings, 1, 3).points) == 3 * one


def test_the_general_number_is_still_one_number(catalog: CatalogRepository) -> None:
    """Changing the gains moves every kind without a number, and no other."""
    settings = replace(progression_settings(catalog), attribute_gain_per_level={"strength": 6, "vitality": 6, "endurance": 2})
    assert level_points(catalog.species["human"], settings) == _general(settings)
    assert level_points(catalog.species["orc"], settings) == OWN_PACE["orc"]


def test_after_ten_levels_a_troll_has_gained_more_health_and_attack_than_a_human(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both place their points the same way (every reason off)."""
    settings = settings_with_only()
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: settings)
    xp = sum(LevelingService.get_xp_required(level) for level in range(1, 11))

    def gained(kind: str) -> int:
        body = _body(kind)
        state = AuthoritativeState(tick=1, seed=1, entities={1: body})
        update = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, identity=IdentityUpdate(evolution_points_delta=xp))})
        after = ApplyPath._apply_entity_update(body, EvolutionSystem.evaluate(state, update).entity_updates[1])
        assert after.identity.evolution_level == 11
        return after.combat.max_hp + after.combat.atk - body.combat.max_hp - body.combat.atk

    assert gained("troll") > gained("human")


def test_a_number_that_only_covers_the_fixed_gains_is_refused(catalog: CatalogRepository) -> None:
    """With two attributes open and a fixed 2 on endurance, a kind worth 2 points has none to place and one worth 3 has."""
    settings = {PROGRESSION_SETTINGS_ID: settings_with_two_closed(progression_settings(catalog))}

    def check(points: int) -> None:
        check_points_a_level(SimpleNamespace(progression_settings=settings, species={"goblin": SimpleNamespace(points_a_level=points)}))

    check(3)
    with pytest.raises(ProgressionSettingsError, match="at least 3"):
        check(2)


def test_a_kind_with_nothing_to_place_is_refused_at_load(tmp_path: Path, catalog: CatalogRepository) -> None:
    """A number not above the attributes that are not open to choice."""
    settings = progression_settings(catalog)
    fixed = sum(gain for a, gain in settings.attribute_gain_per_level.items() if a not in settings.level_up_choice.open_attributes)
    root = tmp_path / "content"
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / SPECIES_FILE
    records = yaml.safe_load(path.read_text())
    next(row for row in records if row["id"] == "goblin")["points_a_level"] = fixed
    path.write_text(yaml.safe_dump(records))
    with pytest.raises(ProgressionSettingsError, match=rf"living/species\.yaml.*'goblin'.*at least {fixed + 1}"):
        CatalogRepository(str(root)).load_all()
