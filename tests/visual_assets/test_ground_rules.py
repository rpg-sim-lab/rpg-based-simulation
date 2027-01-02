"""The shared ground rules and their test values (`TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS`). The web side is `groundRules.test.ts`."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tests.visual_assets import ground_reference as ref
from visual_assets.store.catalog.registry import load_registry

CRITERIA = Path(__file__).resolve().parents[2] / "docs" / "assets" / "pilot_terrain_m5_criteria.md"


@pytest.fixture(scope="module", name="rules")
def rules_fixture() -> dict[str, Any]:
    """The committed rules."""
    return ref.load_rules()


@pytest.fixture(scope="module", name="committed")
def committed_fixture() -> dict[str, Any]:
    """The committed test values."""
    return json.loads(ref.VALUES_PATH.read_text(encoding="utf-8"))


def _entries(rules: dict[str, Any]) -> list[dict[str, Any]]:
    return rules["border_order"] + rules["hard_edged"]


def test_the_committed_values_are_what_the_reference_computes(rules: dict[str, Any], committed: dict[str, Any]) -> None:
    """A failure prints the text the file should hold."""
    computed = ref.compute_values(rules)
    assert committed == computed, "ground_test_values.json should hold:\n" + ref.render(computed)


def test_every_terrain_of_the_registry_is_in_exactly_one_list(rules: dict[str, Any]) -> None:
    """No terrain is missing and none is listed twice."""
    names = [entry["name"] for entry in _entries(rules)]
    assert len(names) == len(set(names))
    assert {f"terrain.{name}" for name in names} == {key for key in load_registry().keys if key.startswith("terrain.")}


def test_the_numbers_are_unique_and_are_the_tile_codes_of_the_registry(rules: dict[str, Any]) -> None:
    """The pick number of a terrain is its tile code."""
    keys = load_registry().keys
    numbers = [entry["number"] for entry in _entries(rules)]
    assert len(numbers) == len(set(numbers))
    for entry in _entries(rules):
        assert f"(tile code {entry['number']})" in keys[f"terrain.{entry['name']}"].description, entry["name"]


def test_the_order_and_the_hard_edged_list_equal_the_criteria_page(rules: dict[str, Any]) -> None:
    """The data file holds the AM5-B table and `crisp` set."""
    section = CRITERIA.read_text(encoding="utf-8").split("### AM5-B: the priority order")[1].split("### AM5-B: fringe rules")[0]
    table = [(int(code), name) for _, code, name in re.findall(r"^\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([a-z_]+)\s*\|$", section, re.MULTILINE)]
    assert table == [(entry["number"], entry["name"]) for entry in rules["border_order"]]
    crisp = re.findall(r"([a-z_]+) \((\d+)\)", section.split("`crisp`:")[1].split(".")[0])
    assert {(int(code), name) for name, code in crisp} == {(entry["number"], entry["name"]) for entry in rules["hard_edged"]}


@pytest.mark.parametrize(
    ("text", "expected"),
    [("terrain.forest|0|0|1", 2553659498), ("terrain.forest|-3|-9|1", 1245209784), ("terrain.forest|100000|2000000|1", 1806053651), ("ui.other|7|7|1", 4127443676)],
)
def test_the_reference_hash_gives_the_golden_values_of_the_web_test(text: str, expected: int) -> None:
    """The golden vectors of `pickDetail.test.ts`."""
    assert ref.fnv1a32(text) == expected


def test_the_mask_variants_in_the_values_are_the_registry_ones(rules: dict[str, Any], committed: dict[str, Any]) -> None:
    """The maps declare the masks as the registry does."""
    registry = load_registry()
    for entry in committed["maps"]:
        for key, variants in entry["masks"].items():
            assert key in rules["mask_keys"].values()
            assert variants == list(registry.keys[key].detail.values)


def test_an_alias_picks_with_the_key_of_its_target_and_the_values_show_it(rules: dict[str, Any], committed: dict[str, Any]) -> None:
    """At least one value would differ if `plain` were hashed under its own name."""
    picks = [p for p in committed["picks"] if p["name"] == "plain"]
    assert picks and all(p["key"] == "terrain.grassland" for p in picks)
    assert any(ref.pick(rules, "terrain.plain", p["x"], p["y"], p["values"]) != p["result"] for p in picks)
    assert committed["aliases"] == {"plain": "grassland"}


@pytest.mark.parametrize("change", ["order", "number", "seed"])
def test_a_changed_rule_changes_the_values(rules: dict[str, Any], committed: dict[str, Any], change: str) -> None:
    """The controls: a changed order, number or seed does not give the committed maps."""
    other = copy.deepcopy(rules)
    order = {entry["name"]: index for index, entry in enumerate(other["border_order"])}
    if change == "order":
        first, second = order["desert"], order["grassland"]
        other["border_order"][first], other["border_order"][second] = other["border_order"][second], other["border_order"][first]
    elif change == "number":
        other["border_order"][order["forest"]]["number"] = 99
    else:
        other["seed"] = 2
    assert ref.compute_values(other)["maps"] != committed["maps"]
