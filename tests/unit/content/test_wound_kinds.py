"""The kinds of wound are a catalog family (data/content/combat/wound_kinds.yaml): the row a blow takes, and what is refused at load."""
import shutil
from pathlib import Path

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.settings_schema import WoundKindsError
from src.content.wound_kinds import kind_for, wound_kinds

REAL = Path("data/content")
FILE = "combat/wound_kinds.yaml"


def _content_with(tmp_path, name, change):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / FILE
    records = yaml.safe_load(path.read_text())
    change(records[0])
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    repo.load_all()
    return repo


@pytest.fixture(scope="module")
def shipped():
    return _load(REAL)


def test_the_shipped_rows(shipped):
    record = wound_kinds(shipped)
    assert (record.rest_factor, record.most_scars) == (2, 5)
    rows = {row.id: (row.made_by, row.from_share, row.heal_ticks, row.scar_share, row.default) for row in record.kinds}
    assert rows == {"bruise": (("blunt",), 0.25, 2400, 0.0, False),
                    "cut": (("slashing", "piercing"), 0.25, 7200, 0.0, True),
                    "deep_wound": (("any",), 0.5, 14400, 0.3, False)}
    assert {(row.weakens.attack, row.weakens.defence, row.weakens.largest_health) for row in record.kinds} == {(3.0, 2.0, 10.0)}


@pytest.mark.parametrize("tags, share, kind", [
    (("physical", "blunt"), 0.25, "bruise"),
    (("physical", "slashing"), 0.3, "cut"),
    (("arcane", "piercing"), 0.3, "cut"),
    (("fire", "arcane"), 0.3, "cut"),  # no fitting row: the default
    ((), 0.3, "cut"),
    (("physical", "blunt"), 0.5, "deep_wound"),
    ((), 0.9, "deep_wound"),
])
def test_the_kind_follows_the_tags_and_the_share(shipped, tags, share, kind):
    assert kind_for(tags, share, shipped).id == kind


def test_below_the_smallest_share_there_is_no_wound(shipped):
    assert kind_for(("physical", "blunt"), 0.2499, shipped) is None


def _tie(record):
    record["kinds"].append(dict(record["kinds"][0], id="welt"))


def _no_default(record):
    del record["kinds"][1]["default"]


def _late_default(record):
    record["kinds"][1]["from_share"] = 0.3


def _unknown_tag(record):
    record["kinds"][0]["made_by"] = ["blunted"]


@pytest.mark.parametrize("change", [_tie, _no_default, _late_default, _unknown_tag,
                                    lambda r: r["kinds"][0].update(heal_ticks=0),
                                    lambda r: r["kinds"][0].update(scar_share=1.5),
                                    lambda r: r.pop("rest_factor")])
def test_wrong_rows_stop_the_load(tmp_path, change):
    with pytest.raises(WoundKindsError, match="wound_kinds.yaml"):
        _load(_content_with(tmp_path, "bad", change))


def test_changing_a_value_changes_the_catalog_fingerprint(shipped, tmp_path):
    changed = _load(_content_with(tmp_path, "c", lambda r: r.update(most_scars=4)))
    assert changed.fingerprint != shipped.fingerprint
