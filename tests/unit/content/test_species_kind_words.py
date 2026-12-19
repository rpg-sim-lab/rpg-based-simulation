"""A kind's danger, speed, temperament and group habit are closed words (M1 item 2)."""
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.content.repository import CatalogRepository
from src.content.schema import SpeciesDefinition


@pytest.fixture(scope="module")
def species():
    repo = CatalogRepository(str(Path("data/content")))
    repo.load_all()
    return repo.species


@pytest.mark.parametrize("field, good", [("danger", "extreme"), ("speed", "small"), ("temperament", "timid"), ("group_habit", "pack")])
def test_each_word_field_accepts_its_vocabulary_and_refuses_anything_else(species, field, good):
    base = species["human"].model_dump()
    assert getattr(SpeciesDefinition(**{**base, field: good}), field) == good
    assert getattr(SpeciesDefinition(**{**base, field: None}), field) is None
    with pytest.raises(ValidationError, match=field):
        SpeciesDefinition(**{**base, field: "no_such_word"})


def test_every_shipped_kind_declares_speed_temperament_and_group_habit(species):
    assert not [k for k, s in species.items() if None in (s.speed, s.temperament, s.group_habit)]
