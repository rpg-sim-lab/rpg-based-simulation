"""Assembly refuses a CITY place outside a region of type "town"; a camp with a healer's hut and no town is accepted."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.worldassembly.resolve_io import load_composition_spec, load_content_repositories, resolve_composition
from src.worldbuilding.schema import InvalidWorldSpecError

pytestmark = [pytest.mark.domain("world_dynamics"), pytest.mark.level("unit")]


def _composition(world: str):
    return load_composition_spec(Path("data/worlds") / world / "world.yaml")


def test_a_city_place_in_a_region_of_another_type_is_refused_by_module_and_region():
    catalog, modules = load_content_repositories()
    module = modules.get_module("settled_quarter")
    module.regions[0] = module.regions[0].model_copy(update={"type": "settlement"})

    with pytest.raises(InvalidWorldSpecError, match=r"region 'hometown' \(type 'settlement'\) of module 'settled_quarter'"):
        resolve_composition(_composition("highland_traverse"), catalog, modules)


def test_a_camp_with_a_healer_hut_and_no_town_is_accepted():
    bundle, _text = resolve_composition(_composition("wilderness_survival"), *load_content_repositories())
    spec = bundle.world_spec

    assert not [r for r in spec.regions if r.type == "town"]
    assert [p.kind for r in spec.regions for p in r.places if r.id == "survivor_outpost"] == ["CAMP"]
    assert "healer_hut" in {b.type for b in spec.buildings}
