"""Pytest plugin for the item-table census: swap the test item table and record which tests read an item that differs.

Measurement only: loaded with `-p item_table_census_plugin` (this directory on PYTHONPATH), it edits no file under tests/ or src/.

ITEM_TABLE_MODE   base            the table tests/conftest.py builds today (hardcoded entries win)
                  values          base, with the content value on the shared items
                  shared          base, with the whole content definition on the shared items (value, weight); legacy-only ids stay
                  content         the content table alone, what a command-line run has
                  corrected       for the corrected conftest: its table is left alone, only the lookups of OLD_DIFFERENCE are recorded
ITEM_TABLE_OUT    directory; one tab-separated file per worker process: node id, outcome, differing item ids looked up
"""
from __future__ import annotations

import dataclasses
import os
from typing import Any, Dict, Set

import pytest

MODES = ("base", "values", "shared", "content", "corrected")
# The ids that differed between the old test table and the content (item_table_field_diff.txt). All 18: eight shared, ten hardcoded only.
OLD_DIFFERENCE = frozenset({
    "herb", "iron_ore", "iron_sword", "steel_sword", "leather_armor", "wooden_staff", "stone", "wood",
    "ORE", "WOOD", "bread", "gold", "gold_coin", "healing_potion", "iron_dagger", "iron_plate", "ore", "wooden_club",
})
_looked_up: Set[str] = set()
_outcome: Dict[str, str] = {}
_writes = {"rows": True, "wrapped": False}


def _table(mode: str, base: Dict[str, Any], content: Dict[str, Any]) -> Dict[str, Any]:
    if mode == "base":
        return dict(base)
    if mode == "values":
        return {k: dataclasses.replace(d, value=content[k].value) if k in content else d for k, d in base.items()}
    if mode == "shared":
        return {k: content.get(k, d) for k, d in base.items()}
    return dict(content)


def wrap_snapshot(conftest: Any, mode: str) -> None:
    """Make the conftest's one-time snapshot install the table of `mode`, and record lookups of items that differ."""
    if mode not in MODES:
        raise ValueError(f"ITEM_TABLE_MODE must be one of {MODES}, not {mode!r}")
    original = conftest._take_src_snapshot

    def take() -> None:
        original()
        snap = conftest._SNAPSHOT
        registry = snap.item_registry
        content = dict(registry._items)  # the live table right after the content bootstrap
        if mode == "corrected":
            if snap.items != content:
                raise pytest.UsageError("this conftest does not install the content table: use the modes of the old conftest")
            differs = OLD_DIFFERENCE
        else:
            differs = {k for k, d in snap.items.items() if content.get(k) != d}
            conftest._SNAPSHOT = snap._replace(items=_table(mode, snap.items, content))
        read = registry.get.__func__

        def get(cls: Any, item_id: str) -> Any:
            if item_id in differs:
                _looked_up.add(item_id)
            return read(cls, item_id)

        registry.get = classmethod(get)

    conftest._take_src_snapshot = take


def pytest_plugin_registered(plugin: Any) -> None:
    """Wrap the root conftest the moment it is registered: a conftest further down (tests/perf, ...) may import src while it loads."""
    if hasattr(plugin, "_take_src_snapshot") and hasattr(plugin, "_SNAPSHOT"):
        if plugin._SNAPSHOT is not None:
            raise pytest.UsageError("src was imported before the plugin could wrap the snapshot")
        wrap_snapshot(plugin, os.environ["ITEM_TABLE_MODE"])
        _writes["wrapped"] = True


@pytest.hookimpl(trylast=True)
def pytest_configure(config: Any) -> None:
    # under xdist the controller also gets every report but runs no test, so only the workers hold the lookups
    _writes["rows"] = hasattr(config, "workerinput") or not getattr(config.option, "numprocesses", None)
    if not _writes["wrapped"]:
        raise pytest.UsageError("the root conftest was never wrapped, so the run would measure nothing")


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: Any) -> None:
    _looked_up.clear()
    _outcome.pop(item.nodeid, None)


def pytest_runtest_logreport(report: Any) -> None:
    if not hasattr(report, "node") and (report.when == "call" or report.outcome != "passed"):
        _outcome[report.nodeid] = report.outcome if report.when == "call" else f"{report.when}-{report.outcome}"


@pytest.hookimpl(trylast=True)
def pytest_runtest_logfinish(nodeid: str, location: Any) -> None:
    if not _writes["rows"]:
        return
    path = os.path.join(os.environ["ITEM_TABLE_OUT"], f"census_{os.environ['ITEM_TABLE_MODE']}_{os.getpid()}.tsv")
    with open(path, "a", encoding="utf-8") as out:
        out.write(f"{nodeid}\t{_outcome.get(nodeid, 'none')}\t{','.join(sorted(_looked_up))}\n")
