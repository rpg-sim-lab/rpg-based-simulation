"""``_declared_population_by_region``: the per-region sum of declared population that compile seeds region cohorts from."""
from __future__ import annotations

from types import SimpleNamespace

from src.worldbuilding.compiler import _declared_population_by_region


def test_populations_sharing_a_region_are_summed() -> None:
    """Two populations in one region add up."""
    spec = SimpleNamespace(entities=[
        SimpleNamespace(spawn_region="town", count=3),
        SimpleNamespace(spawn_region="woods", count=2),
        SimpleNamespace(spawn_region="town", count=4),
    ])
    assert _declared_population_by_region(spec) == {"town": 7, "woods": 2}


def test_a_spec_with_no_populations_declares_none() -> None:
    """No entities, no cohorts."""
    assert _declared_population_by_region(SimpleNamespace(entities=[])) == {}
