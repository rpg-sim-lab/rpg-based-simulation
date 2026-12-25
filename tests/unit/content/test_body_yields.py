"""What each kind's dead body yields: the approved table, the load check on it, and what a rising does with it (Bible 03 section 3.2)."""
from __future__ import annotations

import dataclasses
import inspect

import pytest

from src.content.repository import CatalogRepository
from src.content.validator import yield_issues
from src.core.builder import V2EntityBuilder
from src.core.models.inventory import ItemStack
from src.core.models.world_records import CorpseState
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine import carcass
from src.engine.corpse_goods import rotted_events
from src.engine.risen import _Risings

pytestmark = [pytest.mark.domain("content"), pytest.mark.level("unit")]

# The table approved on #715 (7097645868 for hide and bone, 7097769107 for the rest and for which kind yields what).
APPROVED = {
    "human": {"bone": 1}, "elf": {"bone": 1}, "dwarf": {"bone": 1}, "orc": {"bone": 2}, "goblin": {},
    "undead": {"bone": 1}, "troll": {"hide": 2, "bone": 2}, "lizardfolk": {"scale": 1, "bone": 1}, "dragonkin": {"scale": 2, "bone": 2},
    "wolf": {"hide": 1, "bone": 1}, "small_plant_eater": {}, "spider": {"silk": 1}, "slime": {"slime_gel": 1}, "spirit": {},
}
VALUES = {"hide": 2, "bone": 1, "silk": 2, "scale": 3, "slime_gel": 1}


@pytest.fixture(scope="module")
def repo():
    catalog = CatalogRepository("data/content")
    catalog.load_all()
    return catalog


def _yield(kind):
    body = V2EntityBuilder(1).kind(kind).properties({"species_id": kind}).build()
    return {s.item_id: s.quantity for s in carcass.body_yield(body)}


def test_every_species_yields_the_approved_materials(repo):
    assert set(repo.species) == set(APPROVED), "a new species needs a row in the approved table"
    table = {kind: _yield(kind) for kind in APPROVED}
    print(*(f"{kind:18} {repo.body_models[repo.species[kind].body_model].size:7} {row}" for kind, row in table.items()), sep="\n")
    assert table == APPROVED
    assert {item: repo.items[item].base_value for item in VALUES} == VALUES
    assert max(sum(VALUES[i] * q for i, q in row.items()) for row in table.values()) == 8


def test_the_load_check_passes_the_shipped_content(repo):
    assert yield_issues(repo) == []


def _edited(repo, kind_of_record, record_id, **changes):
    edited = CatalogRepository("data/content")
    edited.load_all()
    records = getattr(edited, kind_of_record)
    records[record_id] = records[record_id].model_copy(update=changes)
    return [i.message for i in yield_issues(edited)]


@pytest.mark.parametrize("kind_of_record, record_id, changes, needle", [
    ("body_models", "arachnid_body", {"yields": ["cobweb"]}, "is not an item"),
    ("body_models", "arachnid_body", {"size": None}, "declares no body size"),
    ("items", "silk", {"quantity_by_size": {"small": 1}}, "quantity_by_size"),
    ("items", "silk", {"rots_with_corpse": False}, "rots_with_corpse"),
    ("items", "silk", {"food_class": "meat"}, "is food"),
])
def test_the_load_check_refuses_a_yield_that_cannot_work(repo, kind_of_record, record_id, changes, needle):
    messages = _edited(repo, kind_of_record, record_id, **changes)
    assert messages and all(needle in m for m in messages if "arachnid_body" in m), messages


def test_a_rising_sends_the_resources_out_as_rotted_and_puts_none_on_the_ground():
    corpse = CorpseState(id=1000001, original_entity_id=1, position=(5.0, 5.0), items=[ItemStack("bone", 1), ItemStack("bone", 1), ItemStack("potion", 1)], decay_tick=400)
    risings = _Risings(next_item_id=10)
    risings.add(corpse, V2EntityBuilder(2).build(), tick=60)
    assert [g.item_id for g in risings.ground] == ["potion"]
    assert [(e.category, e.payload) for e in risings.events] == [(WorldEventCategory.RESOURCE_DECAYED, {"item_id": "bone", "quantity": 2.0, "cause": "risen"})]


def test_only_a_stack_that_rots_with_its_corpse_is_recorded():
    assert rotted_events(1000001, [ItemStack("wood", 3), ItemStack("raw_meat", 2)], 60, "decay") == []


def test_no_kind_or_body_name_decides_what_a_body_yields(repo):
    source = inspect.getsource(carcass.body_yield)
    assert not [name for name in [*repo.species, *repo.body_models] if f'"{name}"' in source or f"'{name}'" in source]
