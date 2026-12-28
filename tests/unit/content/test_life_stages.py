"""The declared life stages: the reader, the start of life, the loading refusals and the creation-path refusal."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from src.content.life_stages import declared_life_stages, life_stages, require_species_row, start_of
from src.content.repository import CatalogRepository
from src.core.calendar import TICKS_PER_DAY
from src.core.life_span import LifeOrigin, LifeStagesError, start_of_life
from src.core.species import NON_LIVING_KIND_ALLOWLIST
from src.core.state import LifeStage

CONTENT = Path("data/content")


def _content_with(tmp_path: Path, species_id: str, edit) -> Path:
    content = tmp_path / "content"
    shutil.copytree(CONTENT, content)
    path = content / "living" / "species.yaml"
    rows = yaml.safe_load(path.read_text())
    edit(next(row for row in rows if row["id"] == species_id))
    path.write_text(yaml.safe_dump(rows, sort_keys=False))
    return content


def _load(content: Path) -> None:
    CatalogRepository(str(content)).load_all()


def test_every_declaration_is_ordered_and_read_in_ticks():
    declared = declared_life_stages()
    assert declared
    for stages in declared.values():
        assert 0 < stages.adult_ticks < stages.old_ticks < stages.death_ticks
        assert stages.adult_ticks % TICKS_PER_DAY == 0


def test_a_start_of_life_takes_the_declared_death_age_and_a_newborn_is_a_child():
    stages = life_stages("human")
    for origin, stage in ((LifeOrigin.FOUNDER, LifeStage.ADULT), (LifeOrigin.NEWBORN, LifeStage.CHILD), (LifeOrigin.RISEN, LifeStage.ADULT)):
        start = start_of_life(stages, origin)
        assert (start.age_ticks, start.max_age_ticks, start.life_stage) == (0, stages.death_ticks, stage)
        assert start_of_life(None, origin).max_age_ticks is None


def test_a_living_kind_with_no_species_row_is_refused_and_the_non_living_are_not():
    with pytest.raises(LifeStagesError, match="no_such_kind"):
        start_of("no_such_kind", LifeOrigin.FOUNDER, "a test")
    for kind in NON_LIVING_KIND_ALLOWLIST:
        require_species_row(kind, "a test")
        assert start_of(kind, LifeOrigin.FOUNDER, "a test").max_age_ticks is None


def test_the_shipped_content_loads():
    _load(CONTENT)


@pytest.mark.parametrize("stages", [
    {"adult": 7200, "old": 7200, "death": 8400},
    {"adult": 1440, "old": 8400, "death": 8400},
])
def test_loading_refuses_ages_out_of_order(tmp_path, stages):
    content = _content_with(tmp_path, "human", lambda row: row.update(life_stages=stages))
    with pytest.raises(LifeStagesError, match="human"):
        _load(content)


def test_loading_refuses_a_species_that_can_give_birth_and_declares_no_stages(tmp_path):
    content = _content_with(tmp_path, "human", lambda row: row.pop("life_stages"))
    with pytest.raises(LifeStagesError, match="human"):
        _load(content)


def test_loading_refuses_a_pregnancy_not_shorter_than_childhood(tmp_path):
    content = _content_with(tmp_path, "human", lambda row: row.update(life_stages={"adult": 1, "old": 7200, "death": 8400}))
    with pytest.raises(LifeStagesError, match="human"):
        _load(content)
