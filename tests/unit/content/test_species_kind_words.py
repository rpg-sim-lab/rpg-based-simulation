"""A kind's danger, temperament and group habit are closed words (M1 item 2); its walking ticks are a number above 0."""
import shutil
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from src.content.repository import CatalogRepository, WalkTicksError
from src.content.schema import SpeciesDefinition


@pytest.fixture(scope="module")
def species():
    repo = CatalogRepository(str(Path("data/content")))
    repo.load_all()
    return repo.species


@pytest.mark.parametrize("field, good", [("danger", "extreme"), ("temperament", "timid"), ("group_habit", "pack")])
def test_each_word_field_accepts_its_vocabulary_and_refuses_anything_else(species, field, good):
    base = species["human"].model_dump()
    assert getattr(SpeciesDefinition(**{**base, field: good}), field) == good
    assert getattr(SpeciesDefinition(**{**base, field: None}), field) is None
    with pytest.raises(ValidationError, match=field):
        SpeciesDefinition(**{**base, field: "no_such_word"})


def test_every_shipped_kind_declares_temperament_and_group_habit(species):
    assert not [k for k, s in species.items() if None in (s.temperament, s.group_habit)]


def test_the_shipped_walking_ticks(species):
    assert {k: s.walk_ticks for k, s in species.items()} == {
        "wolf": 1.0, "dragonkin": 1.0,
        "small_plant_eater": 1.25, "human": 1.25,"elf": 1.25, "goblin": 1.25, "lizardfolk": 1.25, "spider": 1.25, "spirit": 1.25,
        "orc": 1.5, "dwarf": 1.5, "undead": 1.75, "troll": 1.75, "slime": 2.0,
    }


def test_a_kind_without_walking_ticks_is_refused_and_so_is_zero(species):
    base = species["human"].model_dump()
    with pytest.raises(ValidationError, match="walk_ticks"):
        SpeciesDefinition(**{k: v for k, v in base.items() if k != "walk_ticks"})
    with pytest.raises(ValidationError, match="walk_ticks"):
        SpeciesDefinition(**{**base, "walk_ticks": 0})


@pytest.mark.parametrize("bad", [None, 0, -1.0, "slow", "absent"])
def test_a_catalog_with_a_kind_without_usable_walking_ticks_does_not_load_and_names_the_kind(tmp_path, bad):
    content = tmp_path / "content"
    shutil.copytree("data/content", content)
    path = content / "living" / "species.yaml"
    rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    troll = next(row for row in rows if row["id"] == "troll")
    if bad == "absent":
        del troll["walk_ticks"]
    else:
        troll["walk_ticks"] = bad
    path.write_text(yaml.safe_dump(rows), encoding="utf-8")
    with pytest.raises(WalkTicksError, match="troll"):
        CatalogRepository(str(content)).load_all()
