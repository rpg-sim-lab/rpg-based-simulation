"""The one rule for every release after rc-0012: the release before it, unchanged, plus whole sets the owner adopted, and nothing else (rpg-private#2 8306865976).

It replaces the test that was written for each release. A new picture set needs no edit here. A release that changes or drops an older picture fails on purpose: that is its own decision."""

from __future__ import annotations

import json

import pytest

from tests.visual_assets import adopted_facts as af
from visual_assets.store import config
from visual_assets.store.catalog.registry import load_registry

FIRST = 13


def _slots(release_id: str) -> dict[tuple[str, str | None], dict]:
    path = config.CATALOG_ROOT / "manifests" / "candidates" / "pilot" / f"{release_id}.json"
    entries = json.loads(path.read_text())["entries"]
    slots = {(e["visual_key"], e.get("detail")): e for e in entries}
    assert len(slots) == len(entries)
    return slots


def _set_slots() -> list[set[tuple[str, str | None]]]:
    return [{(e["visual_key"], e.get("detail")) for e in record["entries"]} for record in af.LATER_SETS]


def release_problems(old: dict, new: dict, sets: list[set]) -> list[str]:
    problems = [f"{slot}: changed or dropped" for slot, entry in old.items() if new.get(slot) != entry]
    added = set(new) - set(old)
    whole = [s for s in sets if s <= added]
    problems += [f"{slot}: not in a set the owner adopted" for slot in sorted(added - set().union(*whole), key=str)]
    return problems + ([] if added else ["it adds nothing"])


@pytest.mark.parametrize("number", range(FIRST, len(af.RELEASE_CANDIDATES) + 1))
def test_a_release_is_the_one_before_it_plus_whole_adopted_sets(number):
    assert release_problems(_slots(f"rc-{number - 1:04d}"), _slots(f"rc-{number:04d}"), _set_slots()) == []


def test_the_newest_release_holds_the_adopted_picture_of_every_later_set():
    newest = _slots(af.LATEST_RELEASE_ID)
    for adoption in af.LATER_ADOPTIONS:
        entry = newest[(adoption.visual_key, adoption.detail_value)]
        assert entry["artifact_id"] == f"{adoption.source_asset_id}--x1"
        (artifact,) = (config.CATALOG_ROOT / "generated" / entry["artifact_id"]).glob("*.json")
        assert json.loads(artifact.read_text())["pixel_hash"] == entry["pixel_hash"]


def test_the_rule_catches_a_changed_a_dropped_an_unapproved_and_a_partly_released_picture():
    old = {("a.one", None): {"p": 1}, ("a.two", None): {"p": 2}}
    new = {**old, ("b.one", None): {"p": 3}, ("b.two", None): {"p": 4}}
    sets = [{("b.one", None), ("b.two", None)}]
    assert release_problems(old, new, sets) == []
    assert release_problems(old, {**new, ("a.one", None): {"p": 9}}, sets) == ["('a.one', None): changed or dropped"]
    assert release_problems(old, {k: v for k, v in new.items() if k != ("a.two", None)}, sets) == ["('a.two', None): changed or dropped"]
    assert release_problems(old, {**new, ("c.one", None): {}}, sets) == ["('c.one', None): not in a set the owner adopted"]
    assert release_problems(old, {k: v for k, v in new.items() if k != ("b.two", None)}, sets) == ["('b.one', None): not in a set the owner adopted"]
    assert release_problems(old, old, sets) == ["it adds nothing"]


def test_every_figure_is_16_by_24_with_its_foot_point():
    """The figure rules of `docs/assets/icon_style_guide.md`, on the adopted records."""
    figures = [k for k in load_registry().keys if k.startswith("figure.")]
    assert figures
    for key in figures:
        (source,) = (config.CATALOG_ROOT / "sources" / key.replace(".", "_")).glob("r0001.source.json")
        record = json.loads(source.read_text())
        assert (record["width"], record["height"]) == (16, 24), key
        assert record["slices"] == [{"name": "figure", "keys": [{"frame": 0, "bounds": {"x": 0, "y": 0, "w": 16, "h": 24}, "pivot": {"x": 8, "y": 23}}]}], key
