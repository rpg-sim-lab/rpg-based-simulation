"""The owner's condition (TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING): every field of a row changed in data only, and one row added with an existing sort, are
followed by the game with no change of code. The content is a copy of the shipped tree with the rows rewritten; only the catalog the rows are read from is swapped.

``sort`` keeps one of the two built sorts (the added row names ``take``). ``serves_need`` and ``head_start`` are read at their one reader: no outcome of a short
staged run tells them from chance."""
from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from src.content import actions
from src.content.repository import CatalogRepository
from src.core.action_record import ActionRecord, ActionTarget, TargetSort
from src.core.builder import V2EntityBuilder
from src.core.updates import CombatUpdate, EntityUpdate, StateUpdate
from src.engine.decision.decide import _going_on_head_start as head_start
from src.engine.interruption import busy_need_wakes
from src.engine.need_pull import ESCALATION_ONSET, HUNGER_LINE
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from tests.mechanic_scenarios import test_a_shift_stopped_halfway_pays_its_part as shift
from tests.mechanic_scenarios import test_gathering_takes_the_rows_ticks as gather
from tests.mechanic_scenarios.test_a_body_at_work_through_the_kernel import (
    _kernel,
    _wood,
)

REAL = Path("data/content")
ROWS = "actions/action_rows.yaml"
SETTINGS = "actions/action_settings.yaml"

CHANGED = {
    "harvest_heavy": {"ticks": 10, "quicker_with": "agility", "per_point": 0.05, "most": 0.5, "stamina_per_tick": 0.5, "bar": "fills", "serves_need": "hunger",
                      "head_start": 40.0},
    "paid_shift": {"ticks": 50, "when_stopped": "part", "part_worth": 0.5, "hit_share": 1.0, "hit_points": 1000.0},
}
ADDED = {"id": "chop", "sort": "take", "ticks": 4, "stamina_per_tick": 0.0, "bar": "waits", "when_stopped": "lost"}


def _use(monkeypatch, tmp_path: Path, *, default_row: str | None = None, changed: dict = CHANGED) -> None:
    """The game reads its action rows from a changed copy of the content."""
    root = tmp_path / "content"
    shutil.copytree(REAL, root)
    rows = yaml.safe_load((REAL / ROWS).read_text(encoding="utf-8"))
    rows = [{**row, **changed.get(row["id"], {})} for row in rows] + [ADDED]
    (root / ROWS).write_text(yaml.safe_dump(rows), encoding="utf-8")
    if default_row is not None:
        settings = yaml.safe_load((REAL / SETTINGS).read_text(encoding="utf-8"))
        settings[0]["default_harvest_action"] = default_row
        (root / SETTINGS).write_text(yaml.safe_dump(settings), encoding="utf-8")
    repo = CatalogRepository(root)
    repo.load_all()
    monkeypatch.setattr(actions, "warmed_catalog", lambda: repo)


def _gathering(kind: str, node_kind: str = "wood_node") -> dict:
    """Ticks until the thing is in the bag, the stamina it cost and the bar at the end, for an agile body."""
    state = gather._scene(kind)
    one = state.entities[1]
    one = replace(one, attributes=replace(one.attributes, agility=15), stamina=replace(one.stamina, current=50.0))
    node = replace(state.resource_nodes[gather.NODE_ID], kind=node_kind)
    kernel = _kernel(replace(state, entities={1: one}, resource_nodes={gather.NODE_ID: node}))
    try:
        for n in range(1, 30):
            kernel.tick_once()
            if _wood(kernel.state):
                body = kernel.state.entities[1]
                return {"ticks": n, "stamina": 50.0 - body.stamina.current, "bar": body.combat.readiness}
        raise AssertionError("nothing came in")
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", gather.KINDS)
def test_the_length_the_price_and_the_bar_follow_the_changed_row(monkeypatch, tmp_path, kind):
    shipped = _gathering(kind)
    _use(monkeypatch, tmp_path / "free", changed={"harvest_heavy": {"stamina_per_tick": 0.0}})
    free = _gathering(kind)
    _use(monkeypatch, tmp_path)
    changed = _gathering(kind)

    assert (shipped["ticks"], shipped["bar"]) == (gather.TICKS, gather.BAR), "control: the shipped row takes the node's ticks and the bar stands"
    assert changed["ticks"] == 5, "10 ticks, ten points of agility at 5 % each, 50 % at most"
    assert changed["stamina"] == pytest.approx(2.5), "0.5 for each of 5 ticks, and nothing comes back while it lasts"
    assert free["stamina"] < 0, "control: with no price, stamina comes back during the work"
    assert changed["bar"] > gather.BAR, "the bar fills"


@pytest.mark.parametrize("kind", gather.KINDS)
def test_an_added_row_is_gathered_on_once_the_data_names_it(monkeypatch, tmp_path, kind):
    _use(monkeypatch, tmp_path, default_row="chop")  # a kind of node with no content row gathers on the default row

    assert _gathering(kind, node_kind="unlisted_node")["ticks"] == ADDED["ticks"]


def _shift_coins(species: str, *, closed_after: int | None = None, blow: int | None = None) -> tuple:
    kernel = shift._kernel(shift._state(species))
    try:
        record = shift._started(kernel)
        length = record.until_tick - record.since_tick + 1
        if blow is not None:
            last = replace(kernel.state, tick=record.until_tick)
            hit = StateUpdate(entity_updates={1: EntityUpdate(entity_id=1, combat=CombatUpdate(damage_taken=blow))})
            return length, [t.gold_delta for t in BodyActionPhase.run(last, hit).entity_updates[1].resource_transfers]
        for _ in range(length + 5):
            if closed_after is not None and kernel.state.tick == record.since_tick + closed_after:
                kernel._state = replace(kernel.state, buildings={shift.INN: replace(kernel.state.buildings[shift.INN], hires_for_pay=False)})
            kernel.tick_once()
            if kernel.state.entities[1].action is None:
                break
        return length, [kernel.state.entities[1].inventory.gold]
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("species", shift.KINDS)
def test_the_shift_follows_its_changed_length_part_and_hit_numbers(monkeypatch, tmp_path, species):
    assert _shift_coins(species, blow=50) == (200, [5]), "control: the shipped row stops at this blow"
    _use(monkeypatch, tmp_path)

    assert _shift_coins(species) == (50, [6])
    assert _shift_coins(species, closed_after=25) == (50, [1]), "half done, worth half: 6 x 0.5 x 0.5"
    assert _shift_coins(species, blow=50) == (50, [6]), "no blow of this size stops it now"


@pytest.mark.parametrize("kind", gather.KINDS)
def test_the_served_need_and_the_head_start_follow_the_changed_row(monkeypatch, tmp_path, kind):
    record = ActionRecord("harvest_heavy", ActionTarget(TargetSort.NODE, gather.NODE_ID), since_tick=1, until_tick=30)
    body = V2EntityBuilder(1).kind(kind).biological(hunger=ESCALATION_ONSET * HUNGER_LINE, sleep_debt=0.0).build()
    body = replace(body, action=record)
    assert (busy_need_wakes(body, 20), head_start(body)) == (True, 15.0), "control: the shipped row serves no need, so hunger come to press wakes it"
    _use(monkeypatch, tmp_path)

    assert (busy_need_wakes(body, 20), head_start(body)) == (False, 40.0), "it serves hunger now, so hunger does not wake it"
