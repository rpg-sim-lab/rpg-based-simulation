"""The item table a test runs on is the game's own (TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES)."""
from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from src.core.items import ItemDefinition, ItemRegistry

REPO = Path(__file__).resolve().parents[3]

# What a command-line run imports before its first tick: the entry point, then the world compiler. No conftest is involved.
COMMAND_LINE_TABLE = """
import dataclasses, json
import src.cli.entry
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from src.core.items import ItemRegistry
print("TABLE" + json.dumps({k: {f: repr(v) for f, v in dataclasses.asdict(d).items() if f != "properties"}
                            | {"properties": repr(sorted(d.properties.items()))} for k, d in ItemRegistry._items.items()}))
"""


def _fields(definition: ItemDefinition) -> Dict[str, str]:
    """Every field of an item as text, in the form COMMAND_LINE_TABLE prints it."""
    plain: Dict[str, Any] = dataclasses.asdict(definition)
    return {name: repr(sorted(value.items()) if name == "properties" else value) for name, value in plain.items()}


def test_the_item_table_in_a_test_is_the_table_of_a_command_line_run() -> None:
    """Same item ids and the same value in every field, so an engine run inside a test pays the game's prices."""
    child = subprocess.run([sys.executable, "-B", "-c", COMMAND_LINE_TABLE], cwd=REPO, capture_output=True, text=True, timeout=300)
    assert "TABLE" in child.stdout, child.stderr[-2000:]
    game = json.loads(child.stdout.split("TABLE", 1)[1])
    in_test = {item_id: _fields(definition) for item_id, definition in ItemRegistry._items.items()}
    differing = {
        item_id: {f: (in_test[item_id][f], game[item_id][f]) for f in game[item_id] if in_test[item_id][f] != game[item_id][f]}
        for item_id in game.keys() & in_test.keys()
        if in_test[item_id] != game[item_id]
    }
    assert game, "the reference table is empty, so the comparison would prove nothing"
    assert sorted(in_test.keys() - game.keys()) == [], "items the game does not have"
    assert sorted(game.keys() - in_test.keys()) == [], "items of the game that a test does not have"
    assert differing == {}, "fields that differ, as (in a test, in the game)"
