"""TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE: the re-anchor tool needs an identical pair, honours exclusions and keeps the fixture layout."""
from __future__ import annotations

import copy
import json
import math

import pytest

from tests.simulation_quality import test_grade_regression as gr
from tools.test_architecture import simq_reanchor as ra

FIXTURE = {
    "_note": "meta",
    "w_seed1_200t": {"FACTION": {"grade": "S", "score": 2.9}, "ECONOMY": {"grade": "B", "score": 0.18}},
    "w_seed2_200t": {"FACTION": {"grade": "A", "score": 1.0}},
}


def _pillars(faction=(0.0, "C"), economy=(3.58, "S")):
    return {"ECONOMY": {"grade": economy[1], "norm": economy[0], "raw": 1.0, "events": 80}, "FACTION": {"grade": faction[1], "norm": faction[0], "raw": 0.0, "events": 0}}


def _pair(key, **kw):
    row = {"key": key, "exit": 0, "pillars": _pillars(**kw), "overall": ["B", 1.0], "audit_mode": True, "signals_zeroed": True}
    return {1: {**copy.deepcopy(row), "rep": 1, "run_id": f"{key}-a"}, 2: {**copy.deepcopy(row), "rep": 2, "run_id": f"{key}-b"}}


def _rows(**kw):
    return {"w_seed1_200t": _pair("w_seed1_200t", **kw), "w_seed2_200t": _pair("w_seed2_200t", faction=(1.02, "A"))}


def test_the_tool_agrees_with_the_regression_tests_constants():
    assert (ra.SCORE_ABS_FLOOR, ra.SCORE_REL_PCT, ra.GRADE_ORDER) == (gr.SCORE_TOLERANCE_ABS_FLOOR, gr.SCORE_TOLERANCE_REL_PCT, tuple(gr.GRADE_ORDER))


def test_a_moved_row_takes_the_audit_value_and_an_in_band_row_is_not_moved():
    new, table = ra.reanchor(FIXTURE, _rows())
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "C", "score": 0.0} and new["w_seed1_200t"]["ECONOMY"] == {"grade": "S", "score": 3.58}
    by = {(r["run_key"], r["pillar"]): r for r in table}
    assert by[("w_seed1_200t", "FACTION")]["moved"] and not by[("w_seed1_200t", "FACTION")]["in_band_before"] and by[("w_seed1_200t", "FACTION")]["in_band_after"]
    assert not by[("w_seed2_200t", "FACTION")]["moved"] and new["_note"] == "meta"  # 1.0 -> 1.02 is inside max(0.05, 20%)
    assert new["w_seed2_200t"]["FACTION"] == {"grade": "A", "score": 1.02}  # an in-band row still takes the audit value (policy: one measured value per row)


def test_an_excluded_row_keeps_its_committed_anchor_and_stays_out_of_band():
    new, table = ra.reanchor(FIXTURE, _rows(), excluded={("w_seed1_200t", "FACTION")})
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "S", "score": 2.9} and new["w_seed1_200t"]["ECONOMY"]["grade"] == "S"
    row = next(r for r in table if (r["run_key"], r["pillar"]) == ("w_seed1_200t", "FACTION"))
    assert row["excluded"] and row["moved"] and not row["in_band_after"]


def test_a_non_identical_pair_a_missing_key_and_an_incomplete_run_refuse():
    rows = _rows()
    rows["w_seed2_200t"][2]["pillars"]["FACTION"]["events"] = 3
    with pytest.raises(ra.ReanchorRefused, match=r"w_seed2_200t.*NOT identical.*FACTION"):
        ra.reanchor(FIXTURE, rows)
    with pytest.raises(ra.ReanchorRefused, match="needs 2 isolated"):
        ra.reanchor(FIXTURE, {"w_seed1_200t": _pair("w_seed1_200t")})
    bad = _rows()
    bad["w_seed1_200t"][1]["exit"] = 1
    with pytest.raises(ra.ReanchorRefused, match="did not complete"):
        ra.reanchor(FIXTURE, bad)
    with pytest.raises(ra.ReanchorRefused, match="not in the fixture"):
        ra.reanchor(FIXTURE, _rows(), excluded={("nope", "FACTION")})


def test_the_committed_fixture_round_trips_byte_exact_and_the_cli_writes_files(tmp_path, monkeypatch):
    real = gr.FIXTURE_PATH
    assert ra.dump_fixture(json.loads(real.read_text())) == real.read_text()  # the layout the tool writes is the committed one
    fixture = tmp_path / "f.json"
    fixture.write_text(ra.dump_fixture(FIXTURE))
    rows = tmp_path / "rows.jsonl"
    rows.write_text("".join(json.dumps(r) + "\n" for pair in _rows().values() for r in pair.values()))
    exclude = tmp_path / "x.tsv"
    exclude.write_text("# rpg ruled this a regression\nw_seed1_200t\tFACTION\n")
    out, table = tmp_path / "new.json", tmp_path / "t.tsv"
    monkeypatch.chdir(gr.FIXTURE_PATH.parents[3])
    assert ra.main(["--rows", str(rows), "--fixture", str(fixture), "--out", str(out), "--table", str(table), "--exclude", str(exclude)]) == 0
    assert json.loads(out.read_text())["w_seed1_200t"]["FACTION"]["grade"] == "S" and "excluded" in table.read_text().splitlines()[0]


def test_a_prior_measurement_adds_the_three_column_comparison_and_flags_what_changed_since_the_ruling():
    prior = _rows()  # FACTION (0.0, C) and ECONOMY (3.58, S) for w_seed1; FACTION (1.02, A) for w_seed2
    now = _rows(faction=(0.0, "C"), economy=(3.0, "A"))
    new, table = ra.reanchor(FIXTURE, now, prior_rows=prior)
    by = {(r["run_key"], r["pillar"]): r for r in table}
    eco = by[("w_seed1_200t", "ECONOMY")]
    assert (eco["prior_grade"], eco["prior_score"], eco["audit_grade"], eco["audit_score"]) == ("S", 3.58, "A", 3.0)
    assert eco["grade_changed"] and eco["changed_since_ruling"]
    fac = by[("w_seed1_200t", "FACTION")]
    assert not fac["grade_changed"] and not fac["changed_since_ruling"]
    text = ra.table_tsv(table)
    assert text.splitlines()[0].split("\t")[4:6] == ["prior_grade", "prior_score"] and "changed_since_ruling" in text.splitlines()[0]
    plain = ra.table_tsv(ra.reanchor(FIXTURE, now)[1])
    assert "prior_grade" not in plain


def test_a_prior_measurement_that_is_not_an_identical_pair_refuses():
    bad = _rows()
    bad["w_seed1_200t"][2]["pillars"]["FACTION"]["norm"] = 0.5
    with pytest.raises(ra.ReanchorRefused, match="NOT identical"):
        ra.reanchor(FIXTURE, _rows(), prior_rows=bad)


def test_the_ruling_table_groups_rows_by_value_comparison_only():
    fixture = {"w_seed1_200t": {"FACTION": {"grade": "S", "score": 2.9}, "ECONOMY": {"grade": "B", "score": 0.18}}, "w_seed2_200t": {"FACTION": {"grade": "C", "score": 0.0}}}
    prior = _rows()  # w_seed1: FACTION C/0.0, ECONOMY S/3.58; w_seed2: FACTION A/1.02
    now = {"w_seed1_200t": _pair("w_seed1_200t", faction=(0.0, "C"), economy=(3.0, "A")), "w_seed2_200t": _pair("w_seed2_200t", faction=(1.02, "A"))}
    _, table = ra.reanchor(fixture, now, prior_rows=prior)
    rows = {(r["run_key"], r["pillar"]): r for r in ra.ruling_rows(table)}
    assert rows[("w_seed1_200t", "ECONOMY")]["group"] == ra.GROUP_CHANGED and rows[("w_seed1_200t", "ECONOMY")]["direction"] == "down"
    assert (rows[("w_seed1_200t", "ECONOMY")]["pre_536"], rows[("w_seed1_200t", "ECONOMY")]["post_536"]) == ("S/3.58", "A/3")
    assert rows[("w_seed1_200t", "FACTION")]["group"] == ra.GROUP_UNCHANGED  # same as ruled, differs from committed: a FACTION row by value, not by name
    assert rows[("w_seed2_200t", "FACTION")]["group"] == ra.GROUP_UNCHANGED and rows[("w_seed2_200t", "FACTION")]["direction"] == "up"
    equal = ra.ruling_rows(ra.reanchor({"w_seed1_200t": {"FACTION": {"grade": "C", "score": 0.0}}}, {"w_seed1_200t": _pair("w_seed1_200t")}, prior_rows={"w_seed1_200t": _pair("w_seed1_200t")})[1])
    assert equal == []
    assert ra.ruling_tsv(rows.values()).splitlines()[0] == "run_key\tpillar\tcommitted\tpre_536\tpost_536\tdirection\tgroup"


def test_the_ruling_table_cli_needs_the_prior_rows(tmp_path):
    with pytest.raises(SystemExit):
        ra.main(["--rows", "x", "--fixture", "y", "--out", "z", "--table", "t", "--ruling-table", str(tmp_path / "r.tsv")])


def test_a_row_the_owner_holds_stays_at_its_committed_anchor_and_is_listed_in_its_own_group():
    fixture = {"w_seed1_200t": {"FACTION": {"grade": "S", "score": 2.9}, "ECONOMY": {"grade": "B", "score": 0.18}}}
    now = {"w_seed1_200t": _pair("w_seed1_200t", faction=(0.0, "C"), economy=(3.0, "A"))}
    new, table = ra.reanchor(fixture, now, excluded={("w_seed1_200t", "ECONOMY")}, prior_rows={"w_seed1_200t": _pair("w_seed1_200t")})
    assert new["w_seed1_200t"]["ECONOMY"] == {"grade": "B", "score": 0.18} and new["w_seed1_200t"]["FACTION"] == {"grade": "C", "score": 0.0}
    groups = {(r["run_key"], r["pillar"]): r["group"] for r in ra.ruling_rows(table)}
    assert groups[("w_seed1_200t", "ECONOMY")] == ra.GROUP_HELD and groups[("w_seed1_200t", "FACTION")] == ra.GROUP_UNCHANGED


# ---------------------------------------------------------------------------
# TCK-20261013-SIMQ-NO-DATA-PILLAR-IN-GRADE-REGRESSION (AC4): no-data pillars
# ---------------------------------------------------------------------------

ND_ROW = {"status": "no-data", "grade": None, "norm": None, "raw": None, "events": 1, "min_events": 3}
ND_ANCHOR = {"status": "no-data", "reason": "below_min_events", "min_events": 3}


def _nd_rows(key="w_seed1_200t", faction=ND_ROW):
    pillars = {**_pillars(faction=(1.02, "A")), "FACTION": faction}
    row = {"key": key, "exit": 0, "pillars": pillars, "overall": ["B", 1.0], "audit_mode": True, "signals_zeroed": True}
    return {1: {**copy.deepcopy(row), "rep": 1, "run_id": f"{key}-a"}, 2: {**copy.deepcopy(row), "rep": 2, "run_id": f"{key}-b"}}


def _fixture_with(anchor):
    return {"w_seed1_200t": {"FACTION": anchor, "ECONOMY": {"grade": "S", "score": 3.58}}}


def test_a_no_data_audit_row_writes_the_no_data_anchor_with_no_grade_or_score():
    new, table = ra.reanchor(_fixture_with({"grade": "S", "score": 2.9}), {"w_seed1_200t": _nd_rows()})
    assert new["w_seed1_200t"]["FACTION"] == ND_ANCHOR
    row = next(r for r in table if r["pillar"] == "FACTION")
    assert (row["moved"], row["committed_status"], row["audit_status"], row["audit_grade"], row["audit_score"]) == (True, "ok", "no-data", None, None)
    assert "no-data" in ra.table_tsv(table).splitlines()[1 + [r["pillar"] for r in table].index("FACTION")]


def test_a_status_change_is_a_moved_row_both_ways_and_an_unchanged_no_data_row_is_not():
    _, back = ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _rows(faction=(1.02, "A"))["w_seed1_200t"]})
    row = next(r for r in back if r["pillar"] == "FACTION")
    assert row["moved"] and (row["committed_status"], row["audit_status"]) == ("no-data", "ok")
    new, same = ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _nd_rows()})
    assert new["w_seed1_200t"]["FACTION"] == ND_ANCHOR and not next(r for r in same if r["pillar"] == "FACTION")["moved"]
    _, moved = ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _nd_rows(faction={**ND_ROW, "min_events": 5})})
    assert next(r for r in moved if r["pillar"] == "FACTION")["moved"]  # a changed threshold is a moved row


def test_the_pair_identity_check_includes_status_and_min_events():
    pair = _nd_rows()
    pair[2]["pillars"]["FACTION"] = {**ND_ROW, "min_events": 4}
    with pytest.raises(ra.ReanchorRefused, match="NOT identical"):
        ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": pair})
    pair = _nd_rows()
    pair[2]["pillars"]["FACTION"] = {"grade": "C", "norm": 0.0, "raw": 0.0, "events": 4}
    with pytest.raises(ra.ReanchorRefused, match="NOT identical"):
        ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": pair})


def test_a_malformed_audit_pillar_or_committed_anchor_refuses():
    for bad in ({**ND_ROW, "grade": "C"}, {"status": "no-data", "grade": None, "norm": None}, {"grade": "C"}):
        with pytest.raises(ra.ReanchorRefused, match="audit_mode pillar"):
            ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _nd_rows(faction=bad)})
    with pytest.raises(ra.ReanchorRefused, match="committed anchor is malformed"):
        ra.reanchor(_fixture_with({**ND_ANCHOR, "grade": "C"}), {"w_seed1_200t": _nd_rows()})


def test_the_ruling_table_shows_status_transitions_and_held_no_data_rows():
    prior = {"w_seed1_200t": _rows(faction=(1.02, "A"))["w_seed1_200t"]}
    _, table = ra.reanchor(_fixture_with({"grade": "S", "score": 2.9}), {"w_seed1_200t": _nd_rows()}, prior_rows=prior)
    rows = {r["pillar"]: r for r in ra.ruling_rows(table)}
    assert rows["FACTION"]["direction"] == "to-no-data" and rows["FACTION"]["post_536"] == "no-data(min_events=3)" and rows["FACTION"]["pre_536"] == "A/1.02"
    _, table = ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _rows(faction=(1.02, "A"))["w_seed1_200t"]}, prior_rows={"w_seed1_200t": _nd_rows()})
    row = next(r for r in ra.ruling_rows(table) if r["pillar"] == "FACTION")
    assert row["direction"] == "from-no-data" and row["committed"] == "no-data(min_events=3)"
    _, held = ra.reanchor(_fixture_with(ND_ANCHOR), {"w_seed1_200t": _nd_rows()}, [("w_seed1_200t", "FACTION")], prior_rows={"w_seed1_200t": _nd_rows()})
    assert next(r for r in ra.ruling_rows(held) if r["pillar"] == "FACTION")["group"] == ra.GROUP_HELD


def test_ok_only_measurements_are_unchanged_by_the_status_columns():
    new, table = ra.reanchor(FIXTURE, _rows())
    assert all(r["committed_status"] == r["audit_status"] == "ok" for r in table)
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "C", "score": 0.0}


# TCK-20261014-SIMQ-COMPARE-TOOLS-REFUSE-RUNS-NOT-RECORDED-HOST-INDEPENDENT (AC2): an anchor is an audit_mode contract, read from the rows' own record.
def _with(rows, rep, **fields):
    rows["w_seed1_200t"][rep].update(fields)
    return rows


def test_a_pair_recorded_audit_mode_is_accepted():
    new, _ = ra.reanchor(FIXTURE, _rows())
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "C", "score": 0.0}


@pytest.mark.parametrize(
    "fields",
    [
        {"audit_mode": False, "signals_zeroed": False},  # a live run
        {"audit_mode": False, "signals_zeroed": True},  # a pinned-governor run: host-independent, but not an anchor run
        {"audit_mode": None, "signals_zeroed": None},  # recorded as nothing
    ],
)
@pytest.mark.parametrize("rep", [1, 2])
def test_either_run_not_recorded_audit_mode_refuses_naming_key_and_run(fields, rep):
    with pytest.raises(ra.ReanchorRefused, match=rf"w_seed1_200t: run {rep} \(run id w_seed1_200t-{'a' if rep == 1 else 'b'}\) is not recorded as audit_mode.*--audit-mode"):
        ra.reanchor(FIXTURE, _with(_rows(), rep, **fields))


def test_an_old_row_with_no_fields_is_refused():
    rows = _rows()
    for rep in (1, 2):
        del rows["w_seed1_200t"][rep]["audit_mode"], rows["w_seed1_200t"][rep]["signals_zeroed"]
    with pytest.raises(ra.ReanchorRefused, match="not recorded as audit_mode"):
        ra.reanchor(FIXTURE, rows)


def test_audit_mode_true_with_signals_not_zeroed_is_refused_through_rpgs_definition():
    with pytest.raises(ra.ReanchorRefused, match=r"not recorded as host-independent.*w_seed1_200t run 2 \(w_seed1_200t-b\)"):
        ra.reanchor(FIXTURE, _with(_rows(), 2, signals_zeroed=False))


def test_the_cli_has_no_escape_hatch_for_unaudited_runs(tmp_path, capsys):
    with pytest.raises(SystemExit) as caught:
        ra.main(["--rows", str(tmp_path / "r.jsonl"), "--fixture", str(tmp_path / "f.json"), "--out", str(tmp_path / "o.json"), "--table", str(tmp_path / "t.tsv"), "--allow-unaudited"])
    assert caught.value.code == 2 and "unrecognized arguments: --allow-unaudited" in capsys.readouterr().err


# ---- a partial re-anchor (TCK-20261123-SIMQ-REANCHOR-ONLY-KEY-MODE-FOR-A-PARTIAL-RE-ANCHOR)

def _only_rows(key="w_seed1_200t", **kw):
    return {key: _pair(key, **kw)}


def test_only_the_named_key_changes_and_an_unnamed_key_is_byte_identical():
    new, table = ra.reanchor(FIXTURE, _only_rows(), only=["w_seed1_200t"])
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "C", "score": 0.0}
    assert new["w_seed2_200t"] == FIXTURE["w_seed2_200t"] and new["_note"] == "meta"
    assert ra.dump_fixture(new).count('"w_seed2_200t"') == 1 and json.dumps(new["w_seed2_200t"]) == json.dumps(FIXTURE["w_seed2_200t"])
    assert {r["run_key"] for r in table} == {"w_seed1_200t"}  # no table row for an unnamed key


def test_an_unnamed_key_needs_no_rows_and_a_bad_pair_for_it_is_not_read():
    rows = {**_only_rows(), "w_seed2_200t": {1: {"key": "w_seed2_200t", "rep": 1, "exit": 1}}}
    new, _ = ra.reanchor(FIXTURE, rows, only=["w_seed1_200t"])
    assert new["w_seed2_200t"] == FIXTURE["w_seed2_200t"]


def test_an_unknown_or_meta_key_in_only_is_refused():
    for bad in ("nope", "_note"):
        with pytest.raises(ra.ReanchorRefused, match="--only names run key"):
            ra.reanchor(FIXTURE, _only_rows(), only=["w_seed1_200t", bad])


def test_a_named_key_with_one_run_is_refused():
    rows = _only_rows()
    del rows["w_seed1_200t"][2]
    with pytest.raises(ra.ReanchorRefused, match="needs 2 isolated"):
        ra.reanchor(FIXTURE, rows, only=["w_seed1_200t"])


def test_a_named_key_still_needs_the_full_audit_mode_pair():
    rows = _only_rows()
    rows["w_seed1_200t"][1]["audit_mode"] = False
    with pytest.raises(ra.ReanchorRefused, match="not recorded as audit_mode"):
        ra.reanchor(FIXTURE, rows, only=["w_seed1_200t"])
    rows = _only_rows()
    rows["w_seed1_200t"][2]["pillars"]["FACTION"]["events"] = 3
    with pytest.raises(ra.ReanchorRefused, match="NOT identical"):
        ra.reanchor(FIXTURE, rows, only=["w_seed1_200t"])


def test_an_exclusion_inside_a_named_key_keeps_that_row():
    new, table = ra.reanchor(FIXTURE, _only_rows(), excluded={("w_seed1_200t", "FACTION")}, only=["w_seed1_200t"])
    assert new["w_seed1_200t"]["FACTION"] == {"grade": "S", "score": 2.9} and new["w_seed1_200t"]["ECONOMY"]["grade"] == "S"
    assert next(r for r in table if r["pillar"] == "FACTION")["excluded"]


def test_an_exclusion_on_an_unnamed_key_is_refused():
    with pytest.raises(ra.ReanchorRefused, match=r"not named by --only.*w_seed2_200t:FACTION"):
        ra.reanchor(FIXTURE, _only_rows(), excluded={("w_seed2_200t", "FACTION")}, only=["w_seed1_200t"])


def test_prior_rows_apply_to_the_named_keys_only_and_a_named_key_needs_its_pair_there():
    new, table = ra.reanchor(FIXTURE, _only_rows(), prior_rows=_only_rows(), only=["w_seed1_200t"])
    assert all("prior_grade" in r for r in table) and new["w_seed2_200t"] == FIXTURE["w_seed2_200t"]
    with pytest.raises(ra.ReanchorRefused, match="needs 2 isolated"):
        ra.reanchor(FIXTURE, _only_rows(), prior_rows={}, only=["w_seed1_200t"])


def test_without_only_every_key_is_re_anchored_and_a_missing_key_still_refuses():
    new, table = ra.reanchor(FIXTURE, _rows())
    assert new == ra.reanchor(FIXTURE, _rows(), only=None)[0] and {r["run_key"] for r in table} == {"w_seed1_200t", "w_seed2_200t"}
    with pytest.raises(ra.ReanchorRefused, match="needs 2 isolated"):
        ra.reanchor(FIXTURE, _only_rows())


def test_the_cli_only_flag_is_repeatable_and_writes_unnamed_keys_unchanged(tmp_path):
    fixture = tmp_path / "f.json"
    fixture.write_text(ra.dump_fixture(FIXTURE))
    rows = tmp_path / "rows.jsonl"
    rows.write_text("".join(json.dumps(r) + "\n" for pair in _only_rows().values() for r in pair.values()))
    out, table = tmp_path / "new.json", tmp_path / "t.tsv"
    base = ["--rows", str(rows), "--fixture", str(fixture), "--out", str(out), "--table", str(table)]
    assert ra.main([*base, "--only", "w_seed1_200t"]) == 0
    assert json.loads(out.read_text())["w_seed2_200t"] == FIXTURE["w_seed2_200t"] and "w_seed2_200t" not in table.read_text()
    out.unlink()
    assert ra.main([*base, "--only", "w_seed1_200t", "--only", "nope"]) == 2 and not out.exists()


def test_the_real_fixture_unnamed_keys_are_byte_identical_for_a_partial_re_anchor():
    real = json.loads(gr.FIXTURE_PATH.read_text())
    named = [k for k in real if not k.startswith("_")][:2]
    rows = {k: _pair(k) for k in named}
    for k in named:  # the audit values are the fixture's own, so the pair is a valid, identical, in-band one
        for rep in (1, 2):
            rows[k][rep]["pillars"] = {
                p: ({"status": "no-data", "grade": None, "norm": None, "events": 0, "min_events": a["min_events"]} if a.get("status") == "no-data"
                    else {"grade": a["grade"], "norm": a["score"], "raw": 1.0, "events": 80})
                for p, a in real[k].items()
            }
    new, _ = ra.reanchor(real, rows, only=named)
    unnamed = [k for k in real if k not in named]
    assert len(unnamed) > 70 and all(json.dumps(new[k]) == json.dumps(real[k]) for k in unnamed)
    assert list(new) == list(real)


# --- spread mode: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN ---

THRESHOLDS = {"S": 2.0, "A": 0.5, "B": 0.0, "C": -0.5, "D": -1.0}
SPREAD_FIXTURE = {
    "_note": "meta",
    "w_seed42_200t": {"NARRATIVE": {"grade": "S", "score": 2.2778}, "SOCIAL": {"grade": "S", "score": 57.315}, "AGENCY": {"status": "no-data", "reason": "below_min_events", "min_events": 3}},
    "w_seed7_200t": {"NARRATIVE": {"grade": "A", "score": 1.0}},
}


def _grade(norm):
    return "S" if norm > 2.0 else "A" if norm > 0.5 else "B"


def _spread(key, narrative, social=None, offsets=range(1, 9), **row_over):
    out = {}
    for i, k in enumerate(offsets):
        pillars = {"NARRATIVE": {"grade": _grade(narrative[i]), "norm": narrative[i], "raw": 1.0, "events": 30, "status": "ok"}}
        if social is not None:
            pillars["SOCIAL"] = {"grade": "S", "norm": social[i], "raw": 1.0, "events": 30, "status": "ok"}
        out[k] = {"key": key, "k": k, "rep": 1, "exit": 0, "run_id": f"{key}_k{k}", "audit_mode": True, "signals_zeroed": True, "pillars": pillars, **row_over}
    return out


NARR = [1.65, 1.91, 1.88, 1.80, 1.95, 1.90, 1.93, 2.00]
SOC = [70.0, 80.0, 72.0, 75.0, 68.0, 77.0, 74.0, 79.0]


def test_a_spread_sets_the_named_anchor_to_the_mean_and_the_grade_of_the_mean():
    rows = {"w_seed42_200t": _spread("w_seed42_200t", NARR, SOC)}
    new, table = ra.reanchor_spread(SPREAD_FIXTURE, rows, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)
    mean = math.fsum(NARR) / 8
    assert new["w_seed42_200t"]["NARRATIVE"] == {"grade": "A", "score": mean}  # all 8 runs are A (the last is exactly 2.0, not above it): the mean is A, the anchor was S
    row = table[0]
    assert (row["n"], row["grade_of_mean"], row["grade_changed"], row["per_offset_grades"]) == (8, "A", True, "AAAAAAAA")
    assert row["mean"] == mean and row["min"] == 1.65 and row["max"] == 2.0 and row["committed_grade"] == "S"


def test_the_grade_is_read_off_the_mean_not_off_the_runs_and_the_boundary_is_strict():
    mixed = [2.5, 2.5, 2.5, 2.5, 1.0, 1.0, 1.0, 1.0]  # four S runs and four A runs: the mean 1.75 is A
    new, _ = ra.reanchor_spread(SPREAD_FIXTURE, {"w_seed42_200t": _spread("w_seed42_200t", mixed)}, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)
    assert new["w_seed42_200t"]["NARRATIVE"]["grade"] == "A"
    flat = [2.0] * 8  # exactly the S threshold is not above it
    new, _ = ra.reanchor_spread(SPREAD_FIXTURE, {"w_seed42_200t": _spread("w_seed42_200t", flat)}, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)
    assert new["w_seed42_200t"]["NARRATIVE"]["grade"] == "A"


def test_every_other_pillar_and_key_stays_byte_identical():
    rows = {"w_seed42_200t": _spread("w_seed42_200t", NARR, SOC)}
    new, _ = ra.reanchor_spread(SPREAD_FIXTURE, rows, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)
    assert new["_note"] == "meta" and new["w_seed7_200t"] == SPREAD_FIXTURE["w_seed7_200t"]
    assert new["w_seed42_200t"]["SOCIAL"] == SPREAD_FIXTURE["w_seed42_200t"]["SOCIAL"] and new["w_seed42_200t"]["AGENCY"] == SPREAD_FIXTURE["w_seed42_200t"]["AGENCY"]
    assert list(new["w_seed42_200t"]) == list(SPREAD_FIXTURE["w_seed42_200t"])  # the layout and order are kept
    assert SPREAD_FIXTURE["w_seed42_200t"]["NARRATIVE"] == {"grade": "S", "score": 2.2778}  # the input is not mutated


def test_the_tolerance_is_the_tests_own_and_a_wide_spread_is_flagged():
    rows = {"w_seed42_200t": _spread("w_seed42_200t", NARR, SOC)}
    _, table = ra.reanchor_spread(SPREAD_FIXTURE, rows, [("w_seed42_200t", "NARRATIVE"), ("w_seed42_200t", "SOCIAL")], THRESHOLDS)
    narrative, social = table
    assert narrative["tolerance"] == max(ra.SCORE_ABS_FLOOR, ra.SCORE_REL_PCT * abs(narrative["mean"])) and narrative["tolerance_covers_3sd"]
    assert social["tolerance"] == ra.SCORE_REL_PCT * social["mean"] and social["tolerance_covers_3sd"]
    wide = _spread("w_seed42_200t", [0.0, 4.0, 0.0, 4.0, 0.0, 4.0, 0.0, 4.0])
    _, table = ra.reanchor_spread(SPREAD_FIXTURE, {"w_seed42_200t": wide}, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)
    assert not table[0]["tolerance_covers_3sd"] and table[0]["tolerance_in_sd"] < 3


@pytest.mark.parametrize("what", ["seven", "offset_zero", "not_audit", "not_zeroed", "failed_run", "no_pillar", "no_data", "duplicate_offset"])
def test_a_spread_short_of_8_completed_audit_runs_with_an_ok_pillar_refuses(what, tmp_path):
    runs = _spread("w_seed42_200t", NARR)
    if what == "seven":
        del runs[8]
    elif what == "offset_zero":
        runs[0] = runs.pop(8)
    elif what == "not_audit":
        runs[3]["audit_mode"] = False
    elif what == "not_zeroed":
        runs[3]["signals_zeroed"] = False
    elif what == "failed_run":
        runs[3]["exit"] = 1
    elif what == "no_pillar":
        runs[3]["pillars"] = {"SOCIAL": {"grade": "S", "norm": 70.0, "raw": 1.0, "events": 3, "status": "ok"}}
    elif what == "no_data":
        runs[3]["pillars"]["NARRATIVE"] = {"grade": None, "norm": None, "raw": 0.0, "events": 0, "status": "no-data", "min_events": 3}
    if what == "duplicate_offset":
        path = tmp_path / "rows.jsonl"
        path.write_text("".join(json.dumps(runs[k]) + "\n" for k in sorted(runs)) + json.dumps(runs[2]) + "\n", encoding="utf-8")
        with pytest.raises(ra.ReanchorRefused, match="twice"):
            ra.load_spread_rows(path)
        return
    with pytest.raises(ra.ReanchorRefused):
        ra.reanchor_spread(SPREAD_FIXTURE, {"w_seed42_200t": runs}, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)


def test_a_target_the_fixture_lacks_or_a_no_data_anchor_or_no_target_refuses():
    rows = {"w_seed42_200t": _spread("w_seed42_200t", NARR), "w_seed7_200t": _spread("w_seed7_200t", NARR)}
    for target in (("w_seed42_200t", "COMBAT"), ("nope", "NARRATIVE"), ("_note", "NARRATIVE"), ("w_seed42_200t", "AGENCY")):
        with pytest.raises(ra.ReanchorRefused):
            ra.reanchor_spread(SPREAD_FIXTURE, rows, [target], THRESHOLDS)
    for targets in ([], [("w_seed42_200t", "NARRATIVE")] * 2):
        with pytest.raises(ra.ReanchorRefused):
            ra.reanchor_spread(SPREAD_FIXTURE, rows, targets, THRESHOLDS)
    with pytest.raises(ra.ReanchorRefused):
        ra.reanchor_spread(SPREAD_FIXTURE, {}, [("w_seed42_200t", "NARRATIVE")], THRESHOLDS)  # a key with no rows


def test_the_spread_mode_agrees_with_the_hubs_thresholds_file():
    from src.simulation_quality.weights import ScoringWeights

    hub = ScoringWeights.load(weights_path="config/simulation_quality/scoring_weights.yaml", grade_path="config/simulation_quality/grade_thresholds.yaml",
                              detection_path="config/simulation_quality/detection_params.yaml")
    assert ra.load_thresholds() == dict(hub.grade_thresholds)


def test_the_spread_cli_writes_the_fixture_and_the_provenance_table_and_refuses_with_exit_2(tmp_path, capsys):
    fixture, rows, thresholds = tmp_path / "f.json", tmp_path / "rows.jsonl", tmp_path / "t.yaml"
    fixture.write_text(ra.dump_fixture(SPREAD_FIXTURE), encoding="utf-8")
    thresholds.write_text("".join(f"{k}: {v}\n" for k, v in THRESHOLDS.items()), encoding="utf-8")
    runs = _spread("w_seed42_200t", NARR)
    rows.write_text("".join(json.dumps(runs[k]) + "\n" for k in sorted(runs)), encoding="utf-8")
    common = ["--spread-rows", str(rows), "--fixture", str(fixture), "--thresholds", str(thresholds), "--out", str(tmp_path / "o.json"), "--table", str(tmp_path / "t.tsv")]
    assert ra.main(common + ["--pillar", "w_seed42_200t:NARRATIVE"]) == 0
    out = json.loads((tmp_path / "o.json").read_text(encoding="utf-8"))
    assert out["w_seed42_200t"]["NARRATIVE"]["grade"] == "A" and out["w_seed7_200t"] == SPREAD_FIXTURE["w_seed7_200t"]
    header, line = (tmp_path / "t.tsv").read_text(encoding="utf-8").splitlines()
    assert header.split("\t") == list(ra.SPREAD_COLUMNS) and line.split("\t")[0:2] == ["w_seed42_200t", "NARRATIVE"]
    assert "1 grade change(s)" in capsys.readouterr().out
    (tmp_path / "o.json").unlink()
    assert ra.main(common + ["--pillar", "w_seed42_200t:SOCIAL"]) == 2 and not (tmp_path / "o.json").exists()  # no SOCIAL in the rows: refused, nothing written
    for bad in (["--pillar", "nocolon"], [], ["--pillar", "w_seed42_200t:NARRATIVE", "--only", "w_seed42_200t"]):
        with pytest.raises(SystemExit):
            ra.main(common + bad)
    with pytest.raises(SystemExit):
        ra.main(["--fixture", str(fixture), "--out", str(tmp_path / "o2.json"), "--table", str(tmp_path / "t2.tsv"), "--pillar", "a:b"])  # --pillar needs --spread-rows


def test_the_pair_mode_still_refuses_what_it_refused_after_the_shared_check_was_extracted():
    rows = _rows()
    rows["w_seed1_200t"][1]["audit_mode"] = False
    with pytest.raises(ra.ReanchorRefused, match="run 1 .* is not recorded as audit_mode"):
        ra.reanchor(FIXTURE, rows)


LINE_ANCHOR = {"status": "at_the_line", "grade": "B", "score": 1.0, "min_events": 3, "events_min": 1, "events_max": 5}


def _line_case(live):
    fixture = {"w_seed1_200t": {"FACTION": dict(LINE_ANCHOR)}}
    row = {"key": "w_seed1_200t", "exit": 0, "audit_mode": True, "signals_zeroed": True, "run_id": "r", "pillars": {"FACTION": live}, "overall": ["B", 1.0]}
    return fixture, {"w_seed1_200t": {1: row, 2: copy.deepcopy(row)}}


def test_pair_mode_keeps_a_committed_at_the_line_anchor_and_prints_it(capsys):
    fixture, rows = _line_case({"status": "no-data", "grade": None, "norm": None, "events": 2, "min_events": 3})
    new, table = ra.reanchor(fixture, rows)
    assert new == fixture and not table[0]["moved"]
    assert "w_seed1_200t: at_the_line: FACTION live_events=2 (recorded 1-5)" in capsys.readouterr().out
    assert ra.ruling_rows([{**table[0], "prior_grade": None, "prior_score": None, "prior_status": "no-data"}]) == []


def test_pair_mode_refuses_when_the_pair_fails_a_committed_at_the_line_anchor():
    fixture, rows = _line_case({"status": "ok", "grade": "S", "norm": 9.0, "events": 30, "min_events": 3})
    with pytest.raises(ra.ReanchorRefused, match="at_the_line"):
        ra.reanchor(fixture, rows)
