"""The stability score, the glance numbers and the new layout of the daily report (TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE)."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tools.test_architecture import daily_report_gather as gather
from tools.test_architecture import daily_report_post as post
from tools.test_architecture import daily_report_score as score
from tools.test_architecture import daily_report_sections as sections
from tools.test_architecture import daily_report_text as text

LAND = {"resources": 80, "livable_land": 100, "working_buildings": 60}  # a half of 80
SETTINGS = score.load_settings()


def cell(world="w", seed=42, town=(2, 1), land=None, **extra):
    block = {} if land is None else {"land_towns": land}
    return {"world": world, "seed": seed, "deaths": [], "townspeople": {"start": town[0], "end": town[1], "day1_deaths": town[0] - town[1]},
            "species": {"human": {"at_start": 2, "alive_end": 1}}, "ticks_per_day": 10, "final_hash": "h", "hard_law": [], "hard_rules": {},
            "person_ate_person": 0, **block, **extra}


def record(deaths=1, born=0):
    """Two humans at the start, ``deaths`` of them die, ``born`` appear later; 30 ticks."""
    bodies = [{"type": "body", "eid": eid, "tick": 1, "species": "human", "culture": "town_council", "kind_group": "people"} for eid in (1, 2)]
    bodies += [{"type": "body", "eid": 10 + n, "tick": 5, "species": "human", "culture": "town_council", "kind_group": "people"} for n in range(born)]
    died = [{"type": "death", "eid": eid, "tick": 3, "species": "human", "culture": "town_council", "cause": "HAZARD"} for eid in range(1, deaths + 1)]
    return [*bodies, *died, {"type": "footer", "tick": 30}]


def records(cells, **kwargs):
    return {(c["world"], c["seed"]): record(**kwargs) for c in cells}


def batch(cells, run=2):
    return {"run_id": run, "sha": "a" * 40, "batch": True, "cells": list(cells)}


def worlds(count=4, land=None, without=()):
    return [cell(f"w{n}", land=None if f"w{n}" in without else land) for n in range(count)]


def compared(now, ref, now_records=None, ref_records=None):
    old = None if ref is None else {(c["world"], c["seed"]): c for c in ref}
    return score.compare_days({(c["world"], c["seed"]): c for c in now}, records(now) if now_records is None else now_records, old,
                              records(ref or []) if ref_records is None else ref_records, SETTINGS)


def page(now, ref, now_records=None, ref_records=None, **kwargs):
    reference = None if ref is None else batch(ref, run=1)
    return text.render(batch(now), reference, [], 0, [], "2026-12-26", "o/r", records=records(now) if now_records is None else now_records,
                       ref_records=records(ref or []) if ref_records is None else ref_records, **kwargs)


# Life of one record with one death of two: creatures 50, replacement 0, kinds 100, townspeople 50.
LIFE = 50.0


def test_without_a_land_block_the_total_is_life_only_and_land_is_a_dash():
    found = compared(worlds(), worlds())
    assert (found.now.total.score, found.now.total.land, found.now.land_counted) == (LIFE, None, False)
    said = page(worlds(), worlds())
    assert "Land and towns is not recorded yet (–), so today's score is Life only." in said
    assert "| 🟠 `w0` | 50 → **50** | 50 | – | replacement (0) |" in said


def test_a_full_land_block_is_the_other_half():
    found = compared(worlds(land=LAND), worlds(land=LAND))
    assert (found.now.total.life, found.now.total.land, found.now.total.score) == (LIFE, 80.0, 65.0) and found.last.total.score == 65.0
    said = page(worlds(land=LAND), worlds(land=LAND))
    assert "Life only" not in said and "jumped" not in said and "80 → **80**" in said


def test_a_land_part_can_be_the_weakest_in_the_table_and_in_what_it_says():
    now = worlds(land={**LAND, "resources": 10})
    said = page(now, now, now_records=records(now, deaths=0), ref_records=records(now, deaths=0))
    assert "resources (10)" in said
    assert "**What it says:** resources is the weakest part in 4 of the 4 worlds. The land can give less than it could at the start." in said


def test_a_batch_without_the_day_one_count_still_renders_with_a_dash():
    now = worlds()
    for row in now:
        del row["townspeople"]["day1_deaths"]
    said = page(now, now)
    assert "Townspeople who died on day 1: – → **–** of 8." in said
    assert "on day 1" not in said.split("## 1.")[0]


def test_a_not_read_block_is_a_dash_and_never_zero():
    broken = worlds(land={"not_read": "no region"})
    found = compared(broken, broken)
    assert (found.now.total.score, found.now.total.land) == (LIFE, None)
    assert "Land and towns is not recorded yet (–)" in page(broken, broken)


@pytest.mark.parametrize("missing", [["w0"], ["w0", "w1"]])
def test_one_or_two_worlds_without_land_leave_both_totals(missing):
    now, ref = worlds(land=LAND, without=missing), worlds(land=LAND)
    found = compared(now, ref)
    assert (found.now.total.score, found.last.total.score, found.no_land) == (65.0, 65.0, missing)
    said = page(now, ref)
    assert "there is no Land and towns record: `w0`" in said and "| 🟠 `w0` | 50 → **50** | 50 | – |" in said


def test_more_than_two_worlds_without_land_make_the_total_life_only():
    now, ref = worlds(land=LAND, without=("w0", "w1", "w2")), worlds(land=LAND)
    found = compared(now, ref)
    assert (found.now.total.score, found.last.total.score, found.no_land) == (LIFE, 65.0, [])
    said = page(now, ref)
    assert "Land and towns is missing in 3 worlds, more than 2, so today's score is Life only." in said
    assert "so the score jumped for that reason. Life half alone: 50 → **50**." in said


def test_two_and_two_different_worlds_without_land_make_both_days_life_only():
    now, ref = worlds(5, land=LAND, without=("w0", "w1")), worlds(5, land=LAND, without=("w2", "w3"))
    found = compared(now, ref)
    assert (found.now.total.score, found.last.total.score, found.land_missing) == (LIFE, LIFE, 4)


def test_the_first_day_with_land_says_that_the_score_jumped_and_shows_the_life_half():
    said = page(worlds(land=LAND), worlds())
    assert "**65 of 100** (last: 50)." in said and "so the score jumped for that reason. Life half alone: 50 → **50**." in said


def test_a_world_without_townspeople_leaves_that_part_out():
    now = [cell(town=(0, 0))]
    parts = score.life_parts({("w", 42): now[0]}, records(now), [("w", 42)])
    assert "townspeople" not in parts and len(parts) == 3


def test_a_world_without_deaths_has_full_replacement():
    now = [cell(town=(2, 2))]
    assert score.life_parts({("w", 42): now[0]}, records(now, deaths=0), [("w", 42)])["replacement"] == 100.0


def test_a_new_world_is_shown_as_new_and_stays_out_of_the_total():
    now, ref = [cell("old"), cell("added", town=(2, 0))], [cell("old")]
    found = compared(now, ref)
    assert found.counted == ["old"] and found.now.total.score == LIFE
    assert "| new → **" in page(now, ref)


def test_a_world_with_a_missing_record_leaves_both_totals_and_is_named():
    now = worlds(2)
    ref_records = records(now)
    del ref_records[("w1", 42)]
    found = compared(now, now, ref_records=ref_records)
    assert found.counted == ["w0"] and found.no_record == ["w1"] and not found.records_gone
    assert "because a run has no whole record: `w1`." in page(now, now, ref_records=ref_records)


def test_without_any_record_of_the_last_batch_last_is_a_dash():
    now = worlds(2)
    found = compared(now, now, ref_records={})
    assert found.last is None and found.records_gone and found.now.total.score == LIFE
    said = page(now, now, ref_records={})
    assert "**50 of 100** (last: –)." in said and "could not be read, so “last” shows –" in said and "| All deaths, last | – |" in said


def test_a_missing_number_never_reads_zero():
    said = page(worlds(1), None, now_records={})
    assert "**– of 100**" in said and "The stability score could not be computed." in said
    assert "| Day |" in said and "| 12-26 | – | – | – | – | – | – |" in said


def test_history_keeps_one_row_per_run_from_the_file_and_from_the_comments(tmp_path):
    first = tmp_path / "rows.json"
    first.write_text(json.dumps([{"run": 1, "day": "2026-12-24", "total": 44.3}]))
    said = page(worlds(1), worlds(1))
    comment = {"id": 1, "login": post.BOT, "url": "u", "body": post.with_run_mark(said, 2)}
    rows = gather.history_rows([comment], 3, first)
    assert [(row["run"], row["day"]) for row in rows] == [(1, "2026-12-24"), (2, "2026-12-26")] and rows[1]["total"] == LIFE
    assert gather.history_rows([comment], 2, first) == rows[:1]  # a second attempt does not read its own row
    assert [row["run"] for row in sections.history_rows(rows, {**rows[1], "total": 1})] == [1, 2]


def test_a_last_score_that_reads_differently_today_is_said():
    said = page(worlds(1), worlds(1), rows=[{"run": 1, "day": "2026-12-25", "total": 61.0}])
    assert "The report of that day gave 61; it reads 50 here because a different set of runs is counted." in said
    assert "\"Last\" is the run of 2026-12-25." in said


def _item_page(comments=()):
    now, ref = batch([cell(deaths=[["COMBAT", "human/town_council", "wolf/wild_beast_pack", 40]])]), batch([cell()], run=1)
    return gather.build(now, ref, [], [], list(comments), records(now["cells"]), "", "2026-12-26", "o/r", ref_records=records(ref["cells"]))


def _comment(number, login, body):
    return {"id": number, "login": login, "body": body, "url": f"u{number}"}


def test_replies_tickets_hiding_and_explanations_work_on_a_new_format_comment():
    body = post.with_run_mark(_item_page(), 2)
    made = _comment(1, post.BOT, body)
    assert "| 🔴 **1** | More deaths from fighting | 0 → 40 | `1 watch`, `1 investigate` or `1 fine` |" in body
    watched = [made, _comment(2, post.OWNER, "1 watch")]
    assert post.answers(watched)["deaths:COMBAT:up"]["word"] == "watch" and "| 0 → 40 | watch |" in _item_page(watched)
    hidden = _item_page([made, _comment(2, post.OWNER, "1 fine")])
    assert "| 🔴" not in hidden and "Hidden until clearly worse" in hidden
    asked = [made, _comment(2, post.OWNER, "1 investigate"), _comment(3, post.OWNER, "<!-- seat --> ticket deaths:COMBAT:up TCK-20261226-LOOK")]
    assert "ticket TCK-20261226-LOOK." in _item_page(asked)
    explained = post.explain(body, 1, "Fighting went from 0 to 40.")
    assert "- **Explanation (by a seat):** Fighting went from 0 to 40." in explained and "not explained yet" not in explained
    assert "Explanation (by a seat)" in post.keep_explanations(explained, body)


def test_an_old_format_comment_is_still_read_and_explained():
    numbers = {"run": 1, "cols": ["deaths:COMBAT", "town:left", "town:start"], "cells": {"w:42": [5, 1, 2]},
               "items": [{"n": 1, "id": "deaths:COMBAT:up", "value": 40}]}
    body = "\n".join([text.MARKER, "# Daily world review: 2026-12-24", "", "## 🔴 1. More deaths from fighting", "- **Explanation:** not explained yet",
                      "", "```json", json.dumps(numbers), "```", ""])
    comments = [_comment(1, post.BOT, body), _comment(2, post.OWNER, "1 watch")]
    assert post.answers(comments)["deaths:COMBAT:up"]["word"] == "watch"
    assert [s["run_id"] for s in gather.history_of(comments, 9)] == [1]
    assert "(by a seat):** Seen." in post.explain(body, 1, "Seen.")
    assert gather.history_rows(comments, 10**12) == gather.history_rows([], 10**12)  # an old report carries no row of its own


def test_the_records_of_an_earlier_run_that_are_gone_read_as_none(monkeypatch):
    class Failed:
        returncode = 1

    monkeypatch.setattr(gather.subprocess, "run", lambda *args, **kwargs: Failed())
    assert gather.records_of("o/r", 7) == {}


def test_the_minutes_since_a_run_started():
    assert post.minutes_since("2026-12-26T17:17:00Z", datetime(2026, 12, 26, 17, 46, tzinfo=timezone.utc)) == 29


def test_the_posting_module_needs_only_the_standard_library():
    """The posting job installs nothing: it runs the system's python on main's checkout."""
    root = Path(__file__).resolve().parents[3]
    code = f"import sys; sys.path.insert(0, {str(root)!r}); import tools.test_architecture.daily_report_post"
    done = subprocess.run([sys.executable, "-I", "-S", "-c", code], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr


def test_the_page_has_the_danger_column_and_it_changes_no_score_order_or_history_row() -> None:
    """The same batch with and without the ``danger`` sum differs in the last column only."""
    plain = [cell("a"), cell("b", town=(2, 0))]
    summed = {"ticks": {}, "bodies": {}, "other": {}, "unlisted": {}, "last_tick": 200, "danger": {"span_ticks": 10, "spans": [[5, 10]] * 20}}
    measured = [{**row, "activity": summed} for row in plain]

    def table(said: str) -> list:
        return [line for line in said.splitlines() if line.startswith(("| 🔴 `", "| 🟠 `", "| 🟡 `", "| 🟢 `"))]

    with_it, without = page(measured, measured), page(plain, plain)
    assert "| Weakest part | Danger, first → last day |" in with_it and "It does not change the score." in with_it
    assert all(line.endswith("| 5.0 → 5.0, **steady** |") for line in table(with_it))
    assert all(line.endswith("| – |") for line in table(without))
    assert [line.rsplit("|", 2)[0] for line in table(with_it)] == [line.rsplit("|", 2)[0] for line in table(without)] and len(table(with_it)) == 2
    rows = [sections.facts(sections.Batch(batch(side), records(side)), None, "2026-12-26").history for side in (measured, plain)]
    assert rows[0] == rows[1]


def test_the_page_has_the_rest_and_money_tables_and_level_ups_are_no_longer_unmeasured() -> None:
    said = page(worlds(1), worlds(1))
    assert said.index("### What creatures do") < said.index("### Rest, levels, fights, money and inns") < said.index("### Not measured yet")
    grow = said.index("### Creatures of one kind grow apart")
    assert said.index("### Rest, levels, fights, money and inns") < grow < said.index("### Not measured yet")
    assert "| Where experience came from |" in said and "Level-ups and where experience came from" not in said


def test_two_batches_of_one_date_are_told_apart_in_the_history_table():
    rows = [{"run": 1, "day": "2026-12-24"}, {"run": 2, "day": "2026-12-25"}, {"run": 3, "day": "2026-12-25"}]
    said = "\n".join(sections.history_section(rows))
    assert "| 12-24 |" in said and "| 12-25 (run 2) |" in said and "| 12-25 (run 3) |" in said
