"""The cause record reader (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES): each command on a small hand-made file, and the refusal to read a partial record."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pytest

from tools.rpg_measure import cause_record_reader as reader


def _side(eid: int, species: str, culture: str | None = None) -> Dict[str, Any]:
    return {"eid": eid, "species": species, "culture": culture}


ROWS: List[Dict[str, Any]] = [
    {"type": "header", "tick": 1, "schema_version": 1, "run_id": "hand", "seed": 1, "settings": {}, "lines": {"hunger": {"starving": 95.0}}},
    {"type": "body", "tick": 1, "eid": 6, "species": "human", "culture": "town_council", "kind_group": "meat+plant", "hunger": 10.0},
    {"type": "body", "tick": 1, "eid": 30, "species": "goblin", "culture": "warren", "kind_group": "meat", "hunger": 10.0},
    {"type": "body", "tick": 1, "eid": 31, "species": "wolf", "culture": None, "kind_group": "meat", "hunger": 10.0},
    {"type": "hunger", "tick": 50, "hunger": {"6": 60.0, "30": 70.0}},
    {"type": "line", "tick": 60, "eid": 6, "need": "hunger", "line": "starving", "direction": "up", "value": 95.5},
    {"type": "food_known", "tick": 60, "eid": 6, "ways": ["FORAGE"], "carried": [], "places": [], "nearest_in_reach": {"id": "node:9", "distance": 4.0}, "refused_carcasses": []},
    {"type": "refusal", "tick": 61, "eid": 6, "hunger": 95.5, "verb": "eat", "target": "CORPSE:7", "reason": "food_taboo", "basis": "derived"},
    {"type": "refusal", "tick": 62, "eid": 6, "hunger": 95.6, "verb": "eat", "target": "CORPSE:7", "reason": "food_taboo", "basis": "derived"},
    {"type": "refusal", "tick": 70, "eid": 30, "hunger": 80.0, "verb": "loot", "target": "CORPSE:8", "reason": "food_taboo", "basis": "derived"},
    {"type": "meal", "tick": 80, "eid": 30, "hunger_before": 80.0, "hunger_after": 50.0, "ate": [{"way": "CORPSE_FOOD", "item": "raw_meat", "corpse": 8, "dead_eid": 31, "species": "wolf"}]},
    {"type": "meal", "tick": 90, "eid": 6, "hunger_before": 96.0, "hunger_after": 60.0, "ate": [{"way": "NODE", "item": "berries", "node": 9, "node_kind": "bush"}]},
    {"type": "meal", "tick": 95, "eid": 6, "hunger_before": 70.0, "hunger_after": 60.0, "ate": []},
    {"type": "attack", "tick": 100, "attacker": {"eid": 31, "species": "wolf", "person": False}, "victim": {"eid": 30, "species": "goblin", "person": True}, "outcome": "HIT", "damage": 5.0},
    {"type": "line", "tick": 100, "eid": 30, "need": "hunger", "line": "starving", "direction": "up", "value": 96.0},
    {"type": "death", "tick": 110, "eid": 30, "cause": "COMBAT", "hazard_kind": None, "killer": _side(31, "wolf"), "last_attacker": None, "hunger": 97.0, **{"species": "goblin", "culture": "warren"}},
    {"type": "death", "tick": 120, "eid": 31, "cause": "REMOVED", "hazard_kind": None, "killer": None, "last_attacker": None, "hunger": 20.0, "species": "wolf", "culture": None},
    {"type": "line", "tick": 130, "eid": 6, "need": "hunger", "line": "starving", "direction": "down", "value": 90.0},
]


def _footer(rows: List[Dict[str, Any]], **over: Any) -> Dict[str, Any]:
    base = {"type": "footer", "tick": 140, "counts": {}, "dropped": 0, "errors": 0, "write_failures": 0, "rows_enqueued": len(rows), "rows_written": len(rows)}  # the header counts
    return {**base, **over}


def _write(tmp_path: Path, rows: List[Dict[str, Any]], footer: Dict[str, Any] | None, name: str = "rec.jsonl") -> str:
    path = tmp_path / name
    lines = [json.dumps(r) for r in rows] + ([json.dumps(footer)] if footer is not None else [])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(path)


@pytest.fixture
def record(tmp_path):
    return reader.load(_write(tmp_path, ROWS, _footer(ROWS)))


def test_trail_is_every_row_of_one_body_and_its_attacks_in_tick_order(record):
    rows = reader.trail(record, 30)
    assert [r["type"] for r in rows] == ["body", "hunger", "refusal", "meal", "attack", "line", "death"]
    assert [r["tick"] for r in rows] == sorted(r["tick"] for r in rows)
    assert rows[1] == {"type": "hunger", "tick": 50, "eid": 30, "hunger": 70.0}
    assert [r["type"] for r in reader.trail(record, 31)] == ["body", "attack", "death", "death"]  # the body row, then the attacker is a side of the attack and the killer of eid 30's death


def test_deaths_by_cause_victim_and_killer_with_removed_rows_listed_apart(record):
    out = reader.deaths(record)
    assert out["total"] == 2 and out["by_cause"] == {"COMBAT": 1, "REMOVED": 1}
    assert out["by_killer"] == {"wolf/None": 1} and out["by_victim"] == {"goblin/warren": 1, "wolf/None": 1}
    assert reader.deaths(record, [30])["total"] == 1


def test_meals_count_ways_and_what_was_eaten_and_an_unsourced_meal(record):
    out = reader.meals(record)
    assert out["total"] == 3 and out["unsourced"] == 1
    assert out["by_way"] == {"CORPSE_FOOD": 1, "NODE": 1}
    assert out["by_eaten"] == {"CORPSE_FOOD:raw_meat:wolf": 1, "NODE:berries:bush": 1}
    one = reader.meals(record, entity=6)
    assert one["total"] == 2 and len(one["meals"]) == 2


def test_refusals_group_by_body_verb_reason_and_basis_with_the_first_tick(record):
    assert reader.refusals(record) == [
        {"eid": 6, "verb": "eat", "reason": "food_taboo", "basis": "derived", "count": 2, "first_tick": 61},
        {"eid": 30, "verb": "loot", "reason": "food_taboo", "basis": "derived", "count": 1, "first_tick": 70},
    ]


def test_starvers_list_each_crossing_up_with_what_the_body_knew_of(record):
    out = reader.starvers(record)
    assert [(r["eid"], r["tick"]) for r in out] == [(6, 60), (30, 100)]
    assert out[0]["nearest_in_reach"] == {"id": "node:9", "distance": 4.0} and out[0]["ways"] == ["FORAGE"]
    assert out[1]["nearest_in_reach"] is None and out[1]["ways"] is None  # no food_known row at that tick: unknown, not "no food"


def test_need_harm_hand_count(record):
    # human 6: up at 60, down at 130 -> 70 ticks. goblin 30: up at 100, died at 110 -> 10 ticks (counted to its death).
    assert reader.need_harm(record) == {"goblin": {"starving": {"entity_ticks": 10, "bodies": 1}}, "human": {"starving": {"entity_ticks": 70, "bodies": 1}}}


def test_need_harm_counts_a_body_still_above_the_line_to_the_last_tick(tmp_path):
    rows = [r for r in ROWS if not (r["type"] == "line" and r["direction"] == "down")]
    out = reader.need_harm(reader.load(_write(tmp_path, rows, _footer(rows))))
    assert out["human"]["starving"]["entity_ticks"] == 140 + 1 - 60


def test_compare_gives_base_and_new_summaries(tmp_path, record):
    rows = [r for r in ROWS if r["type"] != "meal"]
    other = reader.load(_write(tmp_path, rows, _footer(rows), "other.jsonl"))
    out = reader.compare(record, other)
    assert out["meals"]["base"]["total"] == 3 and out["meals"]["new"]["total"] == 0
    assert out["deaths"]["base"] == out["deaths"]["new"]


def test_a_record_without_a_footer_is_refused_unless_allowed(tmp_path):
    path = _write(tmp_path, ROWS, None)
    with pytest.raises(reader.IncompleteRecord, match="no footer"):
        reader.load(path)
    assert reader.load(path, allow_incomplete=True).footer is None


@pytest.mark.parametrize("over, text", [({"dropped": 2}, "dropped = 2"), ({"errors": 1}, "errors = 1"), ({"rows_written": 3}, "rows_enqueued")])
def test_a_footer_that_says_rows_were_lost_is_refused(tmp_path, over, text):
    with pytest.raises(reader.IncompleteRecord, match=text):
        reader.load(_write(tmp_path, ROWS, _footer(ROWS, **over)))


def test_an_unreadable_line_and_a_foreign_schema_are_refused(tmp_path):
    path = Path(_write(tmp_path, ROWS, _footer(ROWS)))
    path.write_text(path.read_text(encoding="utf-8") + "{not json\n", encoding="utf-8")
    with pytest.raises(reader.IncompleteRecord, match="unreadable"):
        reader.load(str(path))
    other = [{**ROWS[0], "schema_version": 2}] + ROWS[1:]
    with pytest.raises(reader.IncompleteRecord, match="schema version"):
        reader.load(_write(tmp_path, other, _footer(other), "v2.jsonl"))


def test_the_command_line_prints_json_and_refuses_a_partial_record(tmp_path, capsys):
    good = _write(tmp_path, ROWS, _footer(ROWS))
    assert reader.main(["deaths", good]) == 0
    assert json.loads(capsys.readouterr().out)["total"] == 2
    assert reader.main(["deaths", _write(tmp_path, ROWS, None, "bad.jsonl")]) == 1
    assert "no footer" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        reader.main(["trail", good])  # trail needs --entity
