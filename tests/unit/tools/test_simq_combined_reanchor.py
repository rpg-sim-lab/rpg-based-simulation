"""``simq_reanchor --combined`` (TCK-20261212-ONE-COMBINED-SIMQ-RE-ANCHOR-OF-ALL-PILLARS-WITH-SURVIVAL): one rule for every pillar, what it writes, holds and refuses."""
from __future__ import annotations

import copy
import json

import pytest

from tools.test_architecture import simq_combined_reanchor as ap
from tools.test_architecture import simq_reanchor as ra

THRESHOLDS = {"S": 2.0, "A": 0.5, "B": 0.0, "C": -0.5, "D": -1.0}
FIXTURE = {"_note": "meta", "w_seed42_200t": {"COMBAT": {"grade": "A", "score": 1.0}}, "w_seed7_200t": {"COMBAT": {"grade": "A", "score": 1.0}}}
KEY, OTHER = "w_seed7_200t", "w_seed42_200t"
SHA = "a" * 40
STEADY = (1.0, 1.01, 0.99, 1.0, 1.0, 1.02, 0.98, 1.0)


def _cell(score, status="ok", min_events=3):
    if status != "ok":
        return {"status": "no-data", "grade": None, "norm": None, "events": 0, "min_events": min_events}
    return {"grade": "S" if score > 2.0 else "A" if score > 0.5 else "B" if score > 0.0 else "C", "norm": score, "raw": score * 100, "events": 30}


def _row(key, combat, survival, end="x", **over):
    return {"sha": SHA, "key": key, "exit": 0, "audit_mode": True, "signals_zeroed": True, "run_id": "r", "end_state_hash": end,
            "pillars": {"COMBAT": combat, "SURVIVAL": survival}, "overall": ["A", 1.0], **over}


def _cells(scores):
    return [_cell(0, "no-data") if v is None else _cell(v) for v in scores]


def _rows(offset0=1.0, spread=STEADY, survival0=0.2, survival=(0.2,) * 8):
    """Both keys alike; ``None`` as a score is a no-data pillar."""
    pairs = {k: {rep: _row(k, *_cells((offset0, survival0))) for rep in (1, 2)} for k in (OTHER, KEY)}
    offsets = {key: {k: _row(key, *_cells((c, s)), end=f"h{k}") for k, (c, s) in enumerate(zip(spread, survival), start=1)} for key in (OTHER, KEY)}
    return pairs, offsets


@pytest.fixture(autouse=True)
def _committed_at_sha(monkeypatch):
    monkeypatch.setattr(ap, "fixture_at_sha", lambda sha: copy.deepcopy(FIXTURE))


def _ruled(causes, score):
    """A ruling over ``causes``, made when both keys' offset-0 pillars read ``score``."""
    return (causes, {key: {1: _row(key, _cell(score), _cell(score))} for key in (KEY, OTHER)})


ALL_LISTED = frozenset((key, pillar) for key in (KEY, OTHER) for pillar in ("COMBAT", "SURVIVAL"))


def _run(pairs, offsets, causes=None, fixture=FIXTURE, ruled_at=None, listed=ALL_LISTED):
    rulings = [] if causes is None else [_ruled(causes, pairs[KEY][1]["pillars"]["COMBAT"]["norm"] if ruled_at is None else ruled_at)]
    new, table = ap.combined(fixture, pairs, offsets, THRESHOLDS, rulings, SHA, listed)
    return new, {(line["run_key"], line["pillar"]): line for line in table}


def test_the_mean_case_writes_the_mean_and_appends_the_new_pillar_last():
    new, table = _run(*_rows())
    assert list(new[KEY]) == ["COMBAT", "SURVIVAL"] and "SURVIVAL" not in FIXTURE[KEY]
    assert new[KEY]["COMBAT"] == {"grade": "A", "score": pytest.approx(1.0)} and new[KEY]["SURVIVAL"] == {"grade": "B", "score": pytest.approx(0.2)}
    assert (table[KEY, "COMBAT"]["basis"], table[KEY, "COMBAT"]["change"], table[KEY, "SURVIVAL"]["change"]) == (ap.MEAN, ap.IN_BAND, ap.ADDED)
    assert table[KEY, "COMBAT"]["distinct_end_states"] == 8 and not table[KEY, "COMBAT"]["seed_dependent"]


def test_all_no_data_writes_the_no_data_anchor():
    new, table = _run(*_rows(survival0=None, survival=(None,) * 8))
    assert new[KEY]["SURVIVAL"] == {"status": "no-data", "reason": "below_min_events", "min_events": 3}
    assert table[KEY, "SURVIVAL"]["basis"] == ap.ALL_NO_DATA and table[KEY, "SURVIVAL"]["per_offset_grades"] == "--------"


@pytest.mark.parametrize("kwargs, pillar, anchor, grades", [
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


def test_a_key_whose_offsets_end_in_one_state_takes_the_pair_value_and_says_so():
    pairs, offsets = _rows(spread=(1.1,) * 8)
    for row in offsets[KEY].values():
        row["end_state_hash"] = "same"
    new, table = _run(pairs, offsets)
    assert new[KEY]["COMBAT"] == {"grade": "A", "score": 1.0} and table[KEY, "COMBAT"]["basis"] == ap.PAIR and table[KEY, "COMBAT"]["note"] == ap.ONE_END_STATE
    assert new[OTHER]["COMBAT"]["score"] == pytest.approx(1.1)


def test_no_key_with_more_than_one_end_state_refuses_the_write():
    pairs, offsets = _rows()
    for runs in offsets.values():
        for row in runs.values():
            row["end_state_hash"] = "same"
    with pytest.raises(ra.ReanchorRefused, match="runtime seed did not work"):
        _run(pairs, offsets)


def test_a_ruling_on_another_value_does_not_cover_the_new_move():
    pairs, offsets = _rows(offset0=3.0, spread=(3.0,) * 8)
    new, table = _run(pairs, offsets, causes={(KEY, "COMBAT"): "S2a"}, ruled_at=2.0)
    assert new[KEY]["COMBAT"] == FIXTURE[KEY]["COMBAT"] and table[KEY, "COMBAT"]["change"] == ap.HELD_SINCE_RULING
    assert table[KEY, "COMBAT"]["cause"] == "moved since ruling: S2a" and table[OTHER, "COMBAT"]["change"] == ap.HELD


def test_a_mean_that_leaves_the_band_is_a_move_even_when_offset0_passes():
    pairs, offsets = _rows(offset0=1.18, spread=(1.35,) * 8)
    new, table = _run(pairs, offsets)
    assert table[KEY, "COMBAT"]["basis"] == ap.MEAN and table[KEY, "COMBAT"]["change"] == ap.HELD and new[KEY]["COMBAT"] == FIXTURE[KEY]["COMBAT"]
    assert table[KEY, "COMBAT"]["pct_change"] == pytest.approx(35.0)


def test_a_fixture_that_is_not_the_one_at_the_sha_is_refused():
    moved = copy.deepcopy(FIXTURE)
    moved[KEY]["COMBAT"]["score"] = 1.5
    with pytest.raises(ra.ReanchorRefused, match="differs from the one committed"):
        _run(*_rows(), fixture=moved)


def test_the_written_note_states_the_combined_method():
    new, _ = _run(*_rows())
    assert new["_note"] == ap.COMBINED_NOTE

@pytest.mark.parametrize("change, message", [
    (lambda f, p, o: p.pop(KEY), "needs 2 isolated audit_mode runs"),
    (lambda f, p, o: p[KEY][2]["pillars"]["SURVIVAL"].update(norm=1.5), "NOT identical"),
    (lambda f, p, o: o[KEY].pop(8), "exactly the offsets"),
    (lambda f, p, o: o[KEY][3].update(audit_mode=False, signals_zeroed=False), "audit"),
    (lambda f, p, o: o.update(other_seed1_200t=o[KEY]), "does not hold"),
    (lambda f, p, o: o[KEY][3]["pillars"].pop("SURVIVAL"), "has no SURVIVAL pillar"),
    (lambda f, p, o: f[KEY].update(ECONOMY={"grade": "A", "score": 1.0}), "has no ECONOMY pillar"),
    (lambda f, p, o: o[KEY][3].pop("end_state_hash"), "records no end_state_hash"),
    (lambda f, p, o: o[KEY][3].update(sha="aaa"), "every row must carry sha"),
    (lambda f, p, o: p[KEY][1].pop("sha"), "every row must carry sha"),
])
def test_each_refusal(change, message, monkeypatch):
    fixture = copy.deepcopy(FIXTURE)
    pairs, offsets = _rows()
    change(fixture, pairs, offsets)
    monkeypatch.setattr(ap, "fixture_at_sha", lambda sha: copy.deepcopy(fixture))   # the sha check has its own test
    with pytest.raises(ra.ReanchorRefused, match=message):
        ap.combined(fixture, pairs, offsets, THRESHOLDS, [], SHA)


def test_only_accepted_rulings_give_a_cause(tmp_path):
    path = tmp_path / "r.tsv"
    path.write_text("run_key\tpillar\tcommit\truling\tbasis\nk\tCOMBAT\tabc\taccepted\twhy\nk\tWORLD\t\theld\tlater\n", encoding="utf-8")
    assert ap.load_rulings(path) == {("k", "COMBAT"): "why (abc)"}
    path.write_text("run_key\tpillar\n", encoding="utf-8")
    with pytest.raises(ra.ReanchorRefused, match="lacks column"):
        ap.load_rulings(path)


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
    argv = ["--combined", "--rows", str(rows), "--spread-rows", str(spread), "--fixture", str(fixture), "--out", str(tmp_path / "new.json"), "--table", str(tmp_path / "t.tsv"),
            "--sha", SHA]
    assert ra.main(argv) == 0
    assert "SURVIVAL" in (tmp_path / "new.json").read_text(encoding="utf-8") and ap.HELD in (tmp_path / "t.tsv").read_text(encoding="utf-8")
    spread.write_text("", encoding="utf-8")
    assert ra.main(argv) == 2


def test_the_cli_moves_a_row_that_a_ruling_and_its_ruled_rows_cover(tmp_path):
    pairs, offsets = _rows(offset0=3.0, spread=(3.0,) * 8)
    fixture, rows, spread, table = tmp_path / "f.json", tmp_path / "rows.jsonl", tmp_path / "spread.jsonl", tmp_path / "ruling.tsv"
    fixture.write_text(ra.dump_fixture(FIXTURE), encoding="utf-8")
    rows.write_text("".join(json.dumps({**row, "rep": rep}) + "\n" for runs in pairs.values() for rep, row in runs.items()), encoding="utf-8")   # also the ruled rows
    spread.write_text("".join(json.dumps({**row, "k": k}) + "\n" for runs in offsets.values() for k, row in runs.items()), encoding="utf-8")
    table.write_text(f"run_key\tpillar\truling\tbasis\n{KEY}\tCOMBAT\taccepted\twhy\n", encoding="utf-8")
    argv = ["--combined", "--sha", SHA, "--rows", str(rows), "--spread-rows", str(spread), "--ruling", str(table), str(rows), "--fixture", str(fixture),
            "--out", str(tmp_path / "new.json"), "--table", str(tmp_path / "t.tsv")]
    assert ra.main(argv) == 0
    written = json.loads((tmp_path / "new.json").read_text(encoding="utf-8"))
    assert written[KEY]["COMBAT"] == {"grade": "S", "score": pytest.approx(3.0)} and written[OTHER]["COMBAT"] == FIXTURE[OTHER]["COMBAT"]
    head, *lines = [line.split("\t") for line in (tmp_path / "t.tsv").read_text(encoding="utf-8").splitlines()]
    moved = [dict(zip(head, line)) for line in lines if dict(zip(head, line))["change"] == ap.MOVED]
    assert [(line["run_key"], line["pillar"], line["cause"]) for line in moved] == [(KEY, "COMBAT", "why")]


def _line(grade, score, low, high):
    return {"status": "at_the_line", "grade": grade, "score": pytest.approx(score), "min_events": 3, "events_min": low, "events_max": high}


@pytest.mark.parametrize("kwargs, score, grades", [
    ({"survival": (0.2,) * 7 + (None,)}, 0.2, "BBBBBBB-"),
    ({"survival0": None, "survival": (0.2,) * 8}, 0.2, "BBBBBBBB"),
    ({"survival0": 0.3, "survival": (None,) * 8}, 0.3, "--------"),  # only offset 0 is scored: its own value
])
def test_a_cell_whose_nine_runs_straddle_the_line_is_written_at_the_line_and_never_held(kwargs, score, grades):
    new, table = _run(*_rows(**kwargs), causes={})
    assert new[KEY]["SURVIVAL"] == _line("B", score, 0, 30)
    line = table[KEY, "SURVIVAL"]
    assert (line["basis"], line["change"], line["per_offset_grades"]) == ("at_the_line", ap.AT_LINE, grades)
    assert "7695079193" in line["cause"] and (line["events_min"], line["events_max"]) == (0, 30)


def test_the_grade_is_the_grade_of_the_mean_score_not_an_average_of_grades():
    pairs, offsets = _rows(offset0=1.9, spread=(2.4, 1.9, 1.9, None, None, None, None, None))  # grades S, A, A: mean 2.067 is S
    new, _ = _run(pairs, offsets)
    assert new[KEY]["COMBAT"] == _line("S", 6.2 / 3, 0, 30)


def test_offset0_failing_the_mean_keeps_offset0_value_in_the_at_the_line_anchor():
    pairs, offsets = _rows(offset0=1.0, spread=(2.5,) * 7 + (None,))
    new, table = _run(pairs, offsets)
    assert new[KEY]["COMBAT"] == _line("A", 1.0, 0, 30)
    assert "offset 0 fails the mean" in table[KEY, "COMBAT"]["note"]


def test_a_committed_at_the_line_cell_that_no_longer_straddles_goes_back_to_the_normal_rule(monkeypatch):
    fixture = copy.deepcopy(FIXTURE)
    fixture[KEY]["COMBAT"] = {"status": "at_the_line", "grade": "A", "score": 1.0, "min_events": 3, "events_min": 1, "events_max": 5}
    monkeypatch.setattr(ap, "fixture_at_sha", lambda sha: copy.deepcopy(fixture))
    new, table = _run(*_rows(), fixture=fixture)
    assert new[KEY]["COMBAT"] == {"grade": "A", "score": pytest.approx(1.0)} and table[KEY, "COMBAT"]["change"] == ap.IN_BAND


def test_a_committed_at_the_line_cell_lost_in_every_run_is_held_unless_a_cause_is_ruled(monkeypatch):
    fixture = copy.deepcopy(FIXTURE)
    fixture[KEY]["COMBAT"] = {"status": "at_the_line", "grade": "A", "score": 1.0, "min_events": 3, "events_min": 1, "events_max": 5}
    monkeypatch.setattr(ap, "fixture_at_sha", lambda sha: copy.deepcopy(fixture))
    new, table = _run(*_rows(offset0=None, spread=(None,) * 8), fixture=fixture)
    assert new[KEY]["COMBAT"] == fixture[KEY]["COMBAT"] and table[KEY, "COMBAT"]["change"] == ap.HELD


def test_a_straddling_cell_off_the_list_is_held_and_a_listed_one_is_written_at_the_line():
    pairs, offsets = _rows(offset0=3.0, spread=(3.0,) * 7 + (None,))  # both keys straddle; offset 0 is outside the old anchor (A, 1.0)
    new, table = _run(pairs, offsets, listed={(KEY, "COMBAT")})
    assert new[KEY]["COMBAT"]["status"] == "at_the_line" and table[KEY, "COMBAT"]["change"] == ap.AT_LINE
    assert new[OTHER]["COMBAT"] == FIXTURE[OTHER]["COMBAT"] and table[OTHER, "COMBAT"]["change"] == ap.HELD


def test_nothing_is_written_at_the_line_without_a_list():
    new, table = _run(*_rows(offset0=3.0, spread=(3.0,) * 7 + (None,)), listed=())
    assert [line["change"] for line in table.values() if line["pillar"] == "COMBAT"] == [ap.HELD, ap.HELD]


def test_the_committed_list_holds_the_thirteen_approved_cells_and_every_at_the_line_anchor_is_on_it():
    cells = ap.load_at_the_line_cells()
    fixture = json.loads((ap.ROOT / ap.FIXTURE_PATH).read_text(encoding="utf-8"))
    assert len(cells) == 13 and all(pillar in fixture[run_key] for run_key, pillar in cells)
    anchored = {(k, p) for k, v in fixture.items() if not k.startswith("_") for p, a in v.items() if a.get("status") == "at_the_line"}
    assert anchored <= cells
