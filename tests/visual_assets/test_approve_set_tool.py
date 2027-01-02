"""`tools/visual_assets_approve_set.py` runs the store's own steps in order, stops at the first refusal and never repeats a finished step."""

from __future__ import annotations

import subprocess

import pytest

from tests.visual_assets import adopted_facts as af
from tools import visual_assets_approve_set as tool

ENTRY = {"adoption_id": af.LATER_ADOPTIONS[0].adoption_id, "visual_key": af.LATER_ADOPTIONS[0].visual_key}
SOURCE = af.LATER_ADOPTIONS[0].source_asset_id


@pytest.fixture
def world(monkeypatch):
    state = {"calls": [], "adopted": [], "released": set(), "refuse": None}

    def run(command, check):
        assert check and command[1:3] == ["-m", "visual_assets.store"]
        step = command[3]
        state["calls"].append(command[3:])
        if step == state["refuse"]:
            raise subprocess.CalledProcessError(2, command)
        if step == "adopt-set":
            state["adopted"] = [ENTRY]

    monkeypatch.setattr(tool.subprocess, "run", run)
    monkeypatch.setattr(tool, "adopted_entries", lambda set_id: state["adopted"])
    monkeypatch.setattr(tool, "released_slots", lambda: state["released"])
    return state


def steps(world) -> list[str]:
    return [call[0] for call in world["calls"]]


def test_a_new_set_is_checked_adopted_built_and_released_in_this_order(world):
    assert tool.main(["some-set", "--seen", "log 1"]) == 0
    assert steps(world) == ["draft", "adopt-set", "build", "release", "verify"]
    assert world["calls"][1][-2:] == ["--review-evidence", "log 1"] and world["calls"][2] == ["build", SOURCE]


@pytest.mark.parametrize(("refused", "ran"), [("draft", 1), ("adopt-set", 2), ("build", 3), ("release", 4)])
def test_a_refused_step_stops_everything_after_it(world, refused, ran, capsys):
    world["refuse"] = refused
    assert tool.main(["some-set", "--seen", "log 1"]) == 1
    assert len(world["calls"]) == ran and "nothing after it ran" in capsys.readouterr().err


def test_a_second_run_neither_adopts_nor_releases_again(world):
    world["adopted"], world["released"] = [ENTRY], {(ENTRY["visual_key"], None)}
    assert tool.main(["some-set", "--seen", "log 1"]) == 0
    assert steps(world) == ["draft", "build", "verify"]


def test_the_real_records_of_the_newest_set_are_found_and_released():
    record = af.LATER_SETS[-1]
    assert tool.adopted_entries(record["set_id"]) == record["entries"]
    assert {(e["visual_key"], e.get("detail")) for e in record["entries"]} <= tool.released_slots()
    assert tool.adopted_entries("no-such-set") == []
