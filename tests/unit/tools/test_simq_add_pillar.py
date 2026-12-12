"""``simq_reanchor --combined`` (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): one rule for every pillar, what it writes, holds and refuses."""
from __future__ import annotations

import copy
import json

import pytest

from tools.test_architecture import simq_add_pillar as ap
from tools.test_architecture import simq_reanchor as ra

THRESHOLDS = {"S": 2.0, "A": 0.5, "B": 0.0, "C": -0.5, "D": -1.0}
FIXTURE = {"_note": "meta", "w_seed42_200t": {"COMBAT": {"grade": "A", "score": 1.0}}, "w_seed7_200t": {"COMBAT": {"grade": "A", "score": 1.0}}}
KEY, OTHER = "w_seed7_200t", "w_seed42_200t"
STEADY = (1.0, 1.01, 0.99, 1.0, 1.0, 1.02, 0.98, 1.0)


def _cell(score, status="ok", min_events=3):
    if status != "ok":
        return {"status": "no-data", "grade": None, "norm": None, "events": 0, "min_events": min_events}
    return {"grade": "S" if score > 2.0 else "A" if score > 0.5 else "B" if score > 0.0 else "C", "norm": score, "raw": score * 100, "events": 30}


def _row(key, combat, survival, end="x", **over):
    return {"key": key, "exit": 0, "audit_mode": True, "signals_zeroed": True, "run_id": "r", "end_state_hash": end,
            "pillars": {"COMBAT": combat, "SURVIVAL": survival}, "overall": ["A", 1.0], **over}


def _cells(scores):
    return [_cell(0, "no-data") if v is None else _cell(v) for v in scores]


def _rows(offset0=1.0, spread=STEADY, survival0=0.2, survival=(0.2,) * 8):
    """Both keys alike; ``None`` as a score is a no-data pillar."""
    pairs = {k: {rep: _row(k, *_cells((offset0, survival0))) for rep in (1, 2)} for k in (OTHER, KEY)}
    offsets = {key: {k: _row(key, *_cells((c, s)), end=f"h{k}") for k, (c, s) in enumerate(zip(spread, survival), start=1)} for key in (OTHER, KEY)}
    return pairs, offsets


def _run(pairs, offsets, causes=None, fixture=FIXTURE):
    new, table = ap.combined(fixture, pairs, offsets, THRESHOLDS, causes or {})
    return new, {(line["run_key"], line["pillar"]): line for line in table}


def test_the_mean_case_writes_the_mean_and_appends_the_new_pillar_last():
    new, table = _run(*_rows())
    assert list(new[KEY]) == ["COMBAT", "SURVIVAL"] and new["_note"] == "meta" and "SURVIVAL" not in FIXTURE[KEY]
    assert new[KEY]["COMBAT"] == {"grade": "A", "score": pytest.approx(1.0)} and new[KEY]["SURVIVAL"] == {"grade": "B", "score": pytest.approx(0.2)}
    assert (table[KEY, "COMBAT"]["basis"], table[KEY, "COMBAT"]["change"], table[KEY, "SURVIVAL"]["change"]) == (ap.MEAN, ap.IN_BAND, ap.ADDED)
    assert table[KEY, "COMBAT"]["distinct_end_states"] == 8 and not table[KEY, "COMBAT"]["seed_dependent"]


def test_all_no_data_writes_the_no_data_anchor():
    new, table = _run(*_rows(survival0=None, survival=(None,) * 8))
    assert new[KEY]["SURVIVAL"] == {"status": "no-data", "reason": "below_min_events", "min_events": 3}
    assert table[KEY, "SURVIVAL"]["basis"] == ap.ALL_NO_DATA and table[KEY, "SURVIVAL"]["per_offset_grades"] == "--------"


@pytest.mark.parametrize("kwargs, pillar, anchor, grades", [
    ({"survival": (0.2,) * 7 + (None,)}, "SURVIVAL", {"grade": "B", "score": 0.2}, "BBBBBBB-"),                                        # mixed: the pair's value
    ({"survival0": None, "survival": (0.2,) * 8}, "SURVIVAL", {"status": "no-data", "reason": "below_min_events", "min_events": 3}, "BBBBBBBB"),
    ({"spread": (0.6, 1.4) * 4}, "COMBAT", {"grade": "A", "score": 1.0}, "AAAAAAAA"),                                                  # tolerance under 3 sd
    ({"offset0": 2.5}, "COMBAT", {"grade": "S", "score": 2.5}, "AAAAAAAA"),                                                           # offset 0 fails against the mean
])
def test_anything_else_takes_the_offset0_value_flags_it_and_still_writes_the_other_rows(kwargs, pillar, anchor, grades):
    new, table = _run(*_rows(**kwargs), causes={(KEY, "COMBAT"): "c", (OTHER, "COMBAT"): "c"})
    assert new[KEY][pillar] == anchor
    line = table[KEY, pillar]
    assert line["basis"] == ap.PAIR and line["seed_dependent"] and line["per_offset_grades"] == grades and line["n_ok"] == sum(g != "-" for g in grades)
    assert len(table) == 4


def test_a_moved_row_without_a_cause_keeps_its_anchor_and_a_cause_moves_it():
    pairs, offsets = _rows(offset0=3.0, spread=(3.0,) * 8)
    new, table = _run(pairs, offsets, causes={(KEY, "COMBAT"): "S2a (abc)"})
    assert new[KEY]["COMBAT"] == {"grade": "S", "score": pytest.approx(3.0)} and table[KEY, "COMBAT"]["change"] == ap.MOVED and table[KEY, "COMBAT"]["cause"] == "S2a (abc)"
    assert new[OTHER]["COMBAT"] == FIXTURE[OTHER]["COMBAT"] and table[OTHER, "COMBAT"]["change"] == ap.HELD
    assert (table[OTHER, "COMBAT"]["before_score"], table[OTHER, "COMBAT"]["after_score"]) == (1.0, pytest.approx(3.0))


def test_offsets_that_end_in_one_state_are_shown_not_refused():
    pairs, offsets = _rows()
    for runs in offsets.values():
        for row in runs.values():
            row["end_state_hash"] = "same"
    _, table = _run(pairs, offsets)
    assert table[KEY, "COMBAT"]["distinct_end_states"] == 1


@pytest.mark.parametrize("change, message", [
    (lambda f, p, o: p.pop(KEY), "needs 2 isolated audit_mode runs"),
    (lambda f, p, o: p[KEY][2]["pillars"]["SURVIVAL"].update(norm=1.5), "NOT identical"),
    (lambda f, p, o: o[KEY].pop(8), "exactly the offsets"),
    (lambda f, p, o: o[KEY][3].update(audit_mode=False, signals_zeroed=False), "audit"),
    (lambda f, p, o: o.update(other_seed1_200t=o[KEY]), "does not hold"),
    (lambda f, p, o: o[KEY][3]["pillars"].pop("SURVIVAL"), "has no SURVIVAL pillar"),
    (lambda f, p, o: f[KEY].update(ECONOMY={"grade": "A", "score": 1.0}), "has no ECONOMY pillar"),
    (lambda f, p, o: o[KEY][3].pop("end_state_hash"), "records no end_state_hash"),
    (lambda f, p, o: (o[KEY][3].update(sha="aaa"), p[KEY][1].update(sha="bbb")), "different shas"),
])
def test_each_refusal(change, message):
    fixture = copy.deepcopy(FIXTURE)
    pairs, offsets = _rows()
    change(fixture, pairs, offsets)
    with pytest.raises(ra.ReanchorRefused, match=message):
        ap.combined(fixture, pairs, offsets, THRESHOLDS, {})


def test_only_accepted_rulings_give_a_cause(tmp_path):
    path = tmp_path / "r.tsv"
    path.write_text("run_key\tpillar\tcommit\truling\tbasis\nk\tCOMBAT\tabc\taccepted\twhy\nk\tWORLD\t\theld\tlater\n", encoding="utf-8")
    assert ap.load_rulings([path]) == {("k", "COMBAT"): "why (abc)"}
    path.write_text("run_key\tpillar\n", encoding="utf-8")
    with pytest.raises(ra.ReanchorRefused, match="lacks column"):
        ap.load_rulings([path])


def test_the_overall_table_shows_a_key_that_loses_its_overall_grade():
    pillars = {f"P{i}": _cell(1.0) if i < 5 else _cell(0, "no-data") for i in range(10)}
    row = {"pillars": {**pillars, "SURVIVAL": _cell(0, "no-data")}, "overall": None}
    (line,) = ap.overall_presence({"w_seed42_200t": {}}, "SURVIVAL", {"w_seed42_200t": {1: row}})
    assert (line["scored_before"], line["overall_before"], line["scored_after"], line["overall_after"], line["changed"]) == (5, True, 5, False, True)


def test_the_cli_writes_the_fixture_and_the_table_and_returns_2_when_refused(tmp_path):
    pairs, offsets = _rows(offset0=3.0, spread=(3.0,) * 8)
    fixture, rows, spread = tmp_path / "f.json", tmp_path / "rows.jsonl", tmp_path / "spread.jsonl"
    fixture.write_text(ra.dump_fixture(FIXTURE), encoding="utf-8")
    rows.write_text("".join(json.dumps({**row, "rep": rep}) + "\n" for runs in pairs.values() for rep, row in runs.items()), encoding="utf-8")
    spread.write_text("".join(json.dumps({**row, "k": k}) + "\n" for runs in offsets.values() for k, row in runs.items()), encoding="utf-8")
    argv = ["--combined", "--rows", str(rows), "--spread-rows", str(spread), "--fixture", str(fixture), "--out", str(tmp_path / "new.json"), "--table", str(tmp_path / "t.tsv")]
    assert ra.main(argv) == 0
    assert "SURVIVAL" in (tmp_path / "new.json").read_text(encoding="utf-8") and ap.HELD in (tmp_path / "t.tsv").read_text(encoding="utf-8")
    spread.write_text("", encoding="utf-8")
    assert ra.main(argv) == 2
