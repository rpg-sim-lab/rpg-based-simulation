"""The text reader of a review record (tools/rpg_measure/review_record_reader.py).

The four small fixtures beside the real one are made from it by ``_variants`` below: ticks 20 to 40 (from a key), with the
terrain reduced to one empty run. The page's tests read the same files.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.rpg_measure import review_record_reader as reader

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "review_record"
REAL = FIXTURES / "frontier_living_world_42.jsonl"
FIRST_TICK = 20
LOST_TICKS = range(25, 28)
# Timelines both the reader and the review page (frontend/src/lib/reviewRecord) must produce: [record file, body id].
SHARED = FIXTURES / "timelines_expected.json"
SHARED_CASES = [("frontier_living_world_42.jsonl", 18), ("frontier_living_world_42.jsonl", 14), ("frontier_living_world_42.jsonl", 56), ("hole.jsonl", 14), ("frontier_living_world_42_peoples.jsonl", 15)]


def _line(row) -> str:
    return json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n"


def _window():
    rows = [json.loads(line) for line in REAL.read_text().splitlines()]
    header, footer = rows[0], rows[-1]
    terrain = header["world"]["terrain"]
    terrain["runs"] = [-1, terrain["width"] * terrain["height"]]
    body = [r for r in rows[1:-1] if r["type"] == "body" or r["t"] >= FIRST_TICK]
    kept = [header, *body]
    for seq, row in enumerate(kept):
        row["seq"] = seq
    footer.update(seq=len(kept), rows_enqueued=len(kept), rows_written=len(kept))
    return kept, footer


def _variants():
    rows, footer = _window()
    lost = [r for r in rows if r["type"] in ("tick", "mark") and r["t"] in LOST_TICKS]
    holed = [r for r in rows if r not in lost]
    cut = _line(rows[-1])
    return {
        "hole.jsonl": "".join(map(_line, holed)) + _line({**footer, "dropped": len(lost), "rows_written": len(holed)}),
        "unclosed.jsonl": "".join(map(_line, rows[:-1])) + cut[: len(cut) // 2],
        "size_cap.jsonl": "".join(map(_line, rows)) + _line({**footer, "reason": "size_cap"}),
        "wrong_schema.jsonl": _line({**rows[0], "schema": 2}) + _line(footer),
    }


@pytest.mark.parametrize("name", sorted(_variants()))
def test_small_fixtures_are_made_from_the_real_one(name):
    assert (FIXTURES / name).read_text() == _variants()[name]


def test_itinerary_of_a_body_that_dies_lists_its_moments_in_order_with_building_names():
    record = reader.load(str(REAL))
    assert record.problems == []
    lines = reader.itinerary(record, 18, 0, 40)
    assert lines[0].startswith("t0 first recorded at")
    assert lines[-1] == "t37 dies (COMBAT, by human#16)"
    assert "t3 goal combat_engage/defeat_enemy on human#16" in lines
    assert "t15 fights human#16: 1 hit(s), 0 dealt, 18 taken" in lines
    ticks = [int(line.split()[0].split("-")[0][1:]) for line in lines]
    assert ticks == sorted(ticks)
    building = record.header["world"]["buildings"][0]
    assert record.place(building["position"]).startswith(f"{building['kind']}#{building['id']} (")


def test_two_kinds_are_read_alike_a_birth_is_named_with_both_parents():
    assert reader.itinerary(reader.load(str(REAL)), 56, 0, 40)[0] == "t1 born to wolf#45, wolf#46"


def test_route_is_one_row_per_recorded_tick_equal_to_the_files_state():
    record = reader.load(str(REAL))
    rows = reader.route(record, 18, 0, 40)
    assert [r["tick"] for r in rows] == list(range(0, 38))
    state = {}
    for line in REAL.read_text().splitlines():
        row = json.loads(line)
        if row["type"] in ("key", "tick") and row["t"] <= 37:
            state.update(row["bodies"].get("18", {}))
            got = rows[row["t"]]
            assert ([got["x"], got["y"]], got["hp"], got["gold"], got["target"]) == (state["position"], state["hp"], state["gold"], state["target"])


def test_a_hole_is_printed_and_nothing_is_read_across_it():
    record = reader.load(str(FIXTURES / "hole.jsonl"))
    assert record.gaps() == [(25, 39)]
    lines = reader.itinerary(record, 14, 0, 40)
    assert "ticks 25 to 39 missing" in lines
    assert not any("arrives" in line for line in lines[lines.index("ticks 25 to 39 missing"):])
    assert all(line.startswith(("by t40", "t")) for line in lines if "missing" not in line)
    assert [r["tick"] for r in reader.route(record, 14, 0, 40)] == [20, 21, 22, 23, 24, 40]


def test_a_fight_is_one_for_both_directions_ends_at_its_last_hit_and_is_cut_by_a_gap():
    record = reader.Record(header={}, states={t: {} for t in (1, 2, 3, 4, 8, 9)}, first_tick=1, last_tick=9)
    hit = lambda t, a, b: {"type": "mark", "kind": "fight", "t": t, "attacker": a, "victim": b, "damage": t, "outcome": "hit"}
    record.marks = [hit(1, 5, 6), hit(3, 6, 5), hit(9, 5, 6)]
    first, second = reader.fights(record)
    assert (first.pair, first.first, first.last, first.hits, first.damage) == ((5, 6), 1, 3, 2, {5: 1, 6: 3})
    assert first.cut_by_gap and not second.cut_by_gap


@pytest.mark.parametrize("name, message", [
    ("unclosed.jsonl", "the record is not closed"),
    ("size_cap.jsonl", "stopped at its size cap at tick 40"),
    ("hole.jsonl", "ticks 25 to 39 missing"),
])
def test_a_record_that_is_not_whole_is_read_and_labelled(name, message, capsys):
    assert reader.main(["world", str(FIXTURES / name)]) == reader.NOT_WHOLE
    out = capsys.readouterr()
    assert message in out.err and "living" in out.out


def test_a_wrong_schema_is_refused_with_its_version(capsys):
    assert reader.main(["world", str(FIXTURES / "wrong_schema.jsonl")]) == 1
    assert "schema 2" in capsys.readouterr().err


def test_an_unknown_field_prints_as_unknown_and_an_unknown_body_is_said(capsys):
    record = reader.Record(header={}, states={1: {7: {"position": [1, 2]}}}, first_tick=1, last_tick=1)
    assert reader.route(record, 7, 0, 1)[0]["gold"] == reader.UNKNOWN
    assert reader.main(["itinerary", str(REAL), "--entity", "999"]) == 1
    assert "999 is not in" in capsys.readouterr().err


def test_world_counts_and_the_real_record_is_left_unchanged(capsys):
    before = REAL.read_bytes()
    assert reader.main(["world", str(REAL), "--every", "40"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "t0-39: living 55 at t39, born 1, died 1 (COMBAT 1), fights begun 12"
    assert REAL.read_bytes() == before


def test_level_is_unknown_where_the_record_has_none_and_a_change_is_a_moment():
    old = reader.load(str(FIXTURES / "hole.jsonl"))
    assert reader.heading(old, 14) == "human#14, people unknown, level UNKNOWN"
    assert {r["level"] for r in reader.route(old, 14, 0, 40)} == {reader.UNKNOWN}
    record = reader.Record(header={}, kinds={7: "wolf"}, states={1: {7: {"level": 2}}, 2: {7: {"level": 3}}}, first_tick=1, last_tick=2)
    assert reader.heading(record, 7) == "wolf#7, people unknown, level 2"
    assert "t2 level 2 -> 3" in reader.itinerary(record, 7, 0, 2)


def _timelines():
    out = []
    for name, body_id in SHARED_CASES:
        record = reader.load(str(FIXTURES / name))
        out.append({"file": name, "body": body_id, "heading": reader.heading(record, body_id), "lines": reader.itinerary(record, body_id, 0, 10**9)})
    return out


def test_the_timelines_shared_with_the_review_page_are_what_the_reader_prints():
    assert json.loads(SHARED.read_text()) == _timelines()


def test_a_damaged_but_parseable_row_is_counted_unreadable_and_a_run_with_no_tick_says_so(tmp_path):
    lines = (FIXTURES / "frontier_living_world_42.jsonl").read_text().splitlines()
    damaged = tmp_path / "damaged.jsonl"
    damaged.write_text("\n".join(lines[:5] + ["null", '{"type":"tick","seq":99}'] + lines[5:]) + "\n")
    assert "2 unreadable line(s)" in reader.load(str(damaged)).problems
    empty = tmp_path / "empty.jsonl"
    empty.write_text('{"type":"footer","seq":0,"reason":"shutdown"}\n')
    with pytest.raises(reader.UnreadableRecord, match="recorded no tick"):
        reader.load(str(empty))


def test_a_body_is_named_with_its_people_by_the_headers_name_or_the_plain_id():
    header = {"peoples": {"bandit_company": "Bandit Company"}}
    states = {1: {14: {"faction_id": "bandit_company"}, 15: {"faction_id": "unlisted"}, 16: {"faction_id": None}},
              2: {14: {"faction_id": "unlisted"}, 15: {"faction_id": "unlisted"}, 16: {"faction_id": None}}}
    record = reader.Record(header=header, kinds={14: "human", 15: "human", 16: "human"}, states=states, first_tick=1, last_tick=2)
    assert reader.heading(record, 14) == "human#14, Bandit Company, level UNKNOWN"
    assert reader.heading(record, 15) == "human#15, unlisted, level UNKNOWN"
    assert reader.heading(record, 16) == "human#16, people unknown, level UNKNOWN"
    assert "t2 people Bandit Company -> unlisted" in reader.itinerary(record, 14, 0, 2)
