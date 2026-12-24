"""TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT: each autouse registry-isolation fixture of tests/conftest.py still resets.

One pair per fixture: the first test dirties the registry and leaves it dirty; the second must find it restored.
A pair is order-dependent; the xdist group keeps both halves on one worker under `--dist loadgroup` (pytest-xdist 3.9.0
or later with pytest 9.2). The second half fails when the first was collected but did not run before it in this process,
and skips only when the first was deselected (one test run by hand).
"""
from __future__ import annotations

from typing import Any, Callable, List, Tuple

import pytest

from src.core.items import ItemRegistry
from src.core.registries import (
    EnemyRegistry,
    RecipeRegistry,
    RegionRegistry,
    ResourceRegistry,
    ServiceRegistry,
)
from src.core.registries import (
    ItemRegistry as RegistriesItemRegistry,
)
from tests import conftest as root_conftest

pytestmark = pytest.mark.xdist_group("root_conftest_isolation")

_DIRTIED: List[str] = []


def test_the_snapshot_was_taken_before_this_module_ran() -> None:
    """A src-using module imports src at its top, so the hook has run by the time any test does."""
    snap = root_conftest._SNAPSHOT
    assert snap is not None
    assert snap.items and snap.resources and snap.registries_items
    assert all(canonical for _, _, canonical in snap.catalog)


def _dirty_catalog() -> None:
    for cls, attr in ((EnemyRegistry, "_enemies"), (RecipeRegistry, "_recipes"),
                      (ServiceRegistry, "_services"), (RegionRegistry, "_regions")):
        setattr(cls, attr, {})


def _pairs() -> List[Tuple[str, Callable[[], None], Callable[[], Any], Callable[[], Any]]]:
    """name, dirty, current state, canonical state."""
    snap = lambda: root_conftest._SNAPSHOT  # noqa: E731
    return [
        ("item_registry", lambda: setattr(ItemRegistry, "_items", {}),
         lambda: (ItemRegistry._items, ItemRegistry._backup_items), lambda: (snap().items, snap().backup)),
        ("resource_registry", lambda: setattr(ResourceRegistry, "_resources", {}),
         lambda: ResourceRegistry._resources, lambda: snap().resources),
        ("registries_item_registry", lambda: setattr(RegistriesItemRegistry, "_items", {}),
         lambda: RegistriesItemRegistry._items, lambda: snap().registries_items),
        ("catalog_registries", _dirty_catalog,
         lambda: [getattr(c, a) for c, a, _ in snap().catalog], lambda: [d for _, _, d in snap().catalog]),
    ]


@pytest.mark.parametrize("name", [p[0] for p in _pairs()])
def test_1_a_test_leaves_the_registry_dirty(name: str) -> None:
    """Dirty one registry for the next test (the fixture's teardown restores it, so this also shows teardown works)."""
    dirty = {p[0]: p[1] for p in _pairs()}[name]
    dirty()
    _DIRTIED.append(name)
    current = {p[0]: p[2] for p in _pairs()}[name]()
    assert current != {p[0]: p[3] for p in _pairs()}[name]()


@pytest.mark.parametrize("name", [p[0] for p in _pairs()])
def test_2_the_next_test_sees_it_restored(name: str, request: pytest.FixtureRequest) -> None:
    """The fixture restored the registry after the dirtying test and before this one."""
    if name not in _DIRTIED:
        first = f"test_1_a_test_leaves_the_registry_dirty[{name}]"
        if any(item.path == request.path and item.name == first for item in request.session.items):
            pytest.fail(f"{first} was collected but did not run before this test in this process: the pair was split")
        pytest.skip("the dirtying test was not selected")
    current = {p[0]: p[2] for p in _pairs()}[name]()
    assert current == {p[0]: p[3] for p in _pairs()}[name]()
