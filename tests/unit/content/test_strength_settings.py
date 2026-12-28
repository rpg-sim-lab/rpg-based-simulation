"""The strength settings family: one record, read from the catalog, part of its fingerprint."""
from __future__ import annotations

import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from pydantic import ValidationError

from src.content.repository import CatalogRepository
from src.content.settings_schema import (
    FIRST_LEVEL_STEP,
    RESTED_XP_MULTIPLIER,
    LessonValues,
)
from src.content.strength_settings import (
    STRENGTH_SETTINGS_FILE,
    StrengthSettingsError,
    strength_settings,
)
from src.core.strategic import ErrandAct
from src.engine.evolution import xp_multiplier
from src.progression.leveling import LevelingService

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("unit")]


def _load(tmp_path, name, **values):
    root = tmp_path / name
    shutil.copytree(Path("data/content"), root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / "strategy/strength_settings.yaml"
    records = yaml.safe_load(path.read_text())
    records[0]["options"][0].update(values)
    path.write_text(yaml.safe_dump(records))
    repo = CatalogRepository(str(root))
    repo.load_all()
    return repo


def test_the_record_loads_with_its_lesson_values():
    settings = strength_settings()
    row, lesson = settings.options[0], settings.acts.lesson

    assert (row.id, row.act, row.bid_base, row.bid_per_gain, row.bid_cap) == ("lesson", ErrandAct.LESSON, 40.0, 10.0, 45.0)
    assert (lesson.price, lesson.xp, lesson.talk_tiles) == (10, 30, 2)


def test_a_rested_lesson_may_not_reach_a_whole_first_level():
    with pytest.raises(ValidationError):
        LessonValues(price=10, xp=67, talk_tiles=2)


def test_a_catalog_without_the_record_is_refused():
    class Empty:
        strength_settings: dict = {}

    with pytest.raises(StrengthSettingsError, match=STRENGTH_SETTINGS_FILE):
        strength_settings(Empty())


def test_changing_a_value_changes_the_catalog_fingerprint(tmp_path):
    a, a_again, b = _load(tmp_path, "a"), _load(tmp_path, "a_again"), _load(tmp_path, "b", bid_cap=41.0)

    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint


def test_the_schema_repeats_the_real_rested_multiplier_and_first_level_step():
    rested = SimpleNamespace(biological=SimpleNamespace(well_rested_until=0))

    assert xp_multiplier(rested, 0) == RESTED_XP_MULTIPLIER
    assert LevelingService.get_xp_required(1) == FIRST_LEVEL_STEP

