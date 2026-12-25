"""SimQ nightly comparator (TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE): fixture rows, a tmp git repo, no engine run."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tools.rpg_measure import simq_nightly as sn

KEY = "sandbox_world_seed42_200t"
PIN = {"AGENCY": {"grade": "B", "score": 0.60}, "COMBAT": {"grade": "C", "score": 0.50}}


def row(pillar, grade, score, key=KEY):
    return {"key": key, "pillar": pillar, "status": "ok", "grade": grade, "score": score, "min_events": None, "events": 9}


def doc(rows, sha="aaa", failures=()):
    return {"sha": sha, "rows": list(rows), "failures": list(failures)}


def run(tonight, previous, anchors=None):
    return sn.compare({KEY: PIN} if anchors is None else anchors, tonight, previous)


NIGHT0 = doc([row("AGENCY", "B", 0.60), row("COMBAT", "C", 0.50)], "n0")


def test_grade_beyond_band_is_a_pin_move_and_new_against_last_night():
    res = run(doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1"), NIGHT0)
    assert [c["pillar"] for c in res["new"]] == ["AGENCY"] and not res["red"]


def test_score_exactly_at_tolerance_is_not_a_move():
    tonight = doc([row("AGENCY", "B", 0.60 + 0.12), row("COMBAT", "C", 0.50 + 0.10)], "n1")  # 20% of the anchor, still inside the pin tolerance
    res = run(tonight, NIGHT0)
    assert not res["new"] and not res["red"]


def test_score_just_above_tolerance_is_a_move():
    res = run(doc([row("AGENCY", "B", 0.60 + 0.1201), row("COMBAT", "C", 0.50)], "n1"), NIGHT0)
    assert [c["id"] for c in res["new"]] == [f"{KEY}/AGENCY/score"]


def test_any_letter_change_against_last_night_is_new_even_inside_the_pins():
    res = run(doc([row("AGENCY", "A", 0.60), row("COMBAT", "C", 0.50)], "n1"), NIGHT0)  # B -> A is inside the +-1 band
    assert [(c["kind"]) for c in res["new"]] == ["drift"] and not res["red"]
    assert not sn.tracked_state(res)  # a move is listed, never tracked


def test_status_flip_has_its_own_section():
    flipped = {"key": KEY, "pillar": "COMBAT", "status": "no-data", "grade": None, "score": None, "min_events": 3, "events": 1}
    res = run(doc([row("AGENCY", "B", 0.60), flipped], "n1"), NIGHT0)
    assert [c["pillar"] for c in res["status_flips"]] == ["COMBAT"] and not res["new"]
    assert "Status flips" in sn.render_report(res, [])


def test_move_present_last_night_is_known():
    out = doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1")
    res = run(doc(out["rows"], "n2"), out)
    assert [c["pillar"] for c in res["known"]] == ["AGENCY"] and not res["new"] and not res["red"]


def test_move_new_tonight_is_new():
    res = run(doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1"), NIGHT0)
    assert res["new"] and not res["known"]


def test_move_back_into_the_pins_is_improved_not_a_regression():
    out = doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1")
    res = run(NIGHT0, out)
    assert [c["pillar"] for c in res["improved"]] == ["AGENCY"] and not res["red"]
    assert "not a regression" in sn.render_report(res, [])


def test_no_previous_rows_reports_against_the_pins_only_and_is_not_new():
    res = run(doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1"), None)
    assert [c["pillar"] for c in res["pins_only"]] == ["AGENCY"] and not res["new"] and res["red"] and not res["baseline"]
    assert "No baseline tonight" in sn.render_report(res, [])


def test_key_missing_or_failed_in_baseline_is_pins_only_not_a_move():
    tonight = doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1")
    for baseline in (doc([row("COMBAT", "C", 0.50)], "n0"),  # AGENCY row missing
                     doc([], "n0", [{"key": KEY, "reason": "shard 1 failure"}])):  # the whole key failed in the baseline
        res = run(tonight, baseline)
        assert not res["new"] and not res["red"]
        assert {c["pillar"] for c in res["no_baseline_row"]} >= {"AGENCY"}


def test_missing_shard_marks_its_planned_keys_as_run_failures(tmp_path):
    plan = {"sha": "s", "shards": [[KEY], ["other_seed1_200t"]]}
    (tmp_path / "rows-0.json").write_text(json.dumps(doc([row("AGENCY", "B", 0.6)], "s")))
    combined = sn.collect(plan, tmp_path, {0: "success", 1: "failure"})
    assert combined["failures"] == [{"key": "other_seed1_200t", "reason": "shard 1 failure"}]
    res = sn.compare({KEY: PIN, "other_seed1_200t": PIN}, combined, None)
    assert res["red"] and res["failures"][0]["key"] == "other_seed1_200t"


def test_a_failed_key_makes_the_night_red():
    res = run(doc([], "n1", [{"key": KEY, "reason": "calibrate_simq rc=1"}]), NIGHT0)
    assert res["red"] and res["failures"]


def test_a_new_move_and_a_known_one_are_both_listed_and_green():
    out = doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1")
    assert not run(doc(out["rows"], "n2"), out)["red"]
    res = run(out, NIGHT0)
    assert res["new"] and not res["red"]


def test_plan_shards_cover_every_anchor_key_once():
    anchors = json.loads(sn.ANCHORS.read_text(encoding="utf-8"))
    keys = sn.anchor_keys(anchors)
    shards = sn.plan_shards(keys, 4)
    assert sorted(k for s in shards for k in s) == sorted(keys) and len(keys) == 81
    assert sum(len(v) for k in keys for v in [anchors[k]]) == 891  # 11 pillars per key


def test_every_anchor_parses_with_the_comparator():
    anchors = json.loads(sn.ANCHORS.read_text(encoding="utf-8"))
    res = sn.compare(anchors, doc([], "x", []), None)
    assert res["cells"] == 891  # every pin parses; with no rows each cell is a run failure, which is the point of a nightly


def test_confirm_median_move():
    assert sn.median_move({"A": [0.5, 0.6, 0.7]}, {"A": [0.7, 0.8, 0.9]}) == {"A": 0.2}


# --- merge range ---------------------------------------------------------------------------------------------------------------------------------------


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True, text=True).stdout.strip()


def _merge(repo, name, path):
    _git(repo, "checkout", "-q", "-b", name)
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(name)
    _git(repo, "add", "-A"); _git(repo, "commit", "-qm", name)
    _git(repo, "checkout", "-q", "main"); _git(repo, "merge", "-q", "--no-ff", "-m", f"merge {name}", name)


def test_merge_range_drops_docs_only_and_flags_a_scorer(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "README").write_text("x"); _git(tmp_path, "add", "-A"); _git(tmp_path, "commit", "-qm", "init")
    old = _git(tmp_path, "rev-parse", "HEAD")
    _merge(tmp_path, "docs", "docs/a.md")
    _merge(tmp_path, "engine", "src/engine/x.py")
    _merge(tmp_path, "scorer", "src/simulation_quality/s.py")
    merges = sn.merge_range(tmp_path, old, "HEAD")
    assert [m["subject"] for m in merges] == ["merge scorer", "merge engine"]
    assert [m["own_cause"] for m in merges] == [True, False]


def test_report_lists_merges_only_when_something_moved():
    res = run(doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1"), NIGHT0)
    text = sn.render_report(res, [{"sha": "abcdef0123456789", "subject": "merge x", "own_cause": True, "files": 3}])
    assert "merge x" in text and "its own cause" in text


# --- keys without a pin (TCK-20261225-THE-SIMQ-NIGHTLY-ALSO-RUNS-THE-200-TICK-KEYS-AT-1000-TICKS-WITHOUT-PINS) -------------------------------------------

LONG = "sandbox_world_seed42_1000t"


def long_row(pillar, grade, score):
    return {**row(pillar, grade, score, key=LONG), "unpinned": True}


def test_long_keys_are_the_200_tick_keys_at_1000_ticks_and_never_an_anchored_one_twice():
    keys = ["a_seed1_200t", "b_seed1_200t", "b_seed1_1000t", "c_seed1_2000t"]
    assert sn.long_keys(keys) == ["a_seed1_1000t"]


def test_the_plan_runs_the_long_keys_and_names_them(tmp_path):
    out = tmp_path / "plan.json"
    assert sn.main(["plan", "--shards", "4", "--sha", "s", "--out", str(out)]) == 0
    plan = json.loads(out.read_text(encoding="utf-8"))
    planned = [k for shard in plan["shards"] for k in shard]
    anchored = sn.anchor_keys(json.loads(sn.ANCHORS.read_text(encoding="utf-8")))
    assert sorted(planned) == sorted(anchored + plan["unpinned"]) and len(planned) == len(set(planned))
    assert plan["unpinned"] == sn.long_keys(anchored) and plan["unpinned"]


def test_collect_marks_the_rows_and_failures_of_the_long_keys(tmp_path):
    (tmp_path / "rows-0.json").write_text(json.dumps(doc([row("AGENCY", "B", 0.6), row("AGENCY", "B", 0.6, key=LONG)])), encoding="utf-8")
    combined = sn.collect({"sha": "s", "shards": [[KEY, LONG], ["x_seed1_1000t"]], "unpinned": [LONG, "x_seed1_1000t"]}, tmp_path, {1: "failure"})
    assert [r.get("unpinned", False) for r in combined["rows"]] == [False, True]
    assert combined["failures"] == [{"key": "x_seed1_1000t", "reason": "shard 1 failure", "unpinned": True}]


def test_the_long_rows_change_neither_the_verdict_nor_the_pinned_lists():
    tonight = doc([row("AGENCY", "S", 0.60), row("COMBAT", "C", 0.50)], "n1")
    with_long = doc(tonight["rows"] + [long_row("AGENCY", "F", 0.0)], "n1", [{"key": "x_seed1_1000t", "reason": "rc=1", "unpinned": True}])
    plain, mixed = run(tonight, NIGHT0), run(with_long, NIGHT0)
    assert mixed.pop("long")["keys"] == 2
    assert mixed == plain


def test_a_moved_or_failed_key_without_a_pin_leaves_the_night_green_and_a_failed_pinned_key_does_not():
    last = doc(NIGHT0["rows"] + [long_row("AGENCY", "B", 0.60)], "n0")
    failure = {"key": "x_seed1_1000t", "reason": "rc=1", "unpinned": True}
    res = run(doc(NIGHT0["rows"] + [long_row("AGENCY", "F", 0.0)], "n1", [failure]), last)
    assert not res["red"] and not res["new"] and not res["failures"] and not sn.tracked_state(res)
    text = sn.render_report(res, [])
    assert "no alarm" in text and "| AGENCY | 1 | 1 |" in text and "`x_seed1_1000t`: rc=1" in text
    assert run(doc([], "n1", [{"key": KEY, "reason": "rc=1"}, failure]), last)["red"]


def test_a_key_without_a_pin_last_night_is_no_baseline_tonight():
    last = doc([{**row("AGENCY", "F", 0.0), "unpinned": True}, row("COMBAT", "C", 0.50)], "n0")
    res = run(doc(NIGHT0["rows"], "n1"), last)
    assert not res["new"] and not res["improved"] and not res["red"]


def test_the_injected_demo_move_skips_a_row_without_a_pin():
    moved = sn.inject_move(doc([long_row("AGENCY", "B", 0.6), row("AGENCY", "B", 0.6)]))
    assert [r["grade"] for r in moved["rows"]] == ["B", None]


# --- red only for a dramatic change (TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN) ----------------------------------


def _night(grades, sha="n"):
    """One AGENCY row per letter, each on its own pinned key; ``-`` is no data."""
    rows = []
    for i, grade in enumerate(grades):
        key = f"w_seed{i}_200t"
        rows.append(row("AGENCY", grade, 0.6, key=key) if grade != "-" else
                    {"key": key, "pillar": "AGENCY", "status": "no-data", "grade": None, "score": None, "min_events": 3, "events": 1})
    return doc(rows, sha)


def _judge(before, now, failed=()):
    anchors = {f"w_seed{i}_200t": {"AGENCY": {"grade": "B", "score": 0.6}} for i in range(len(before))}
    last = _night(before, "n0")
    last["failures"] = [{"key": k, "reason": "rc=1"} for k in failed]
    return sn.compare(anchors, _night(now, "n1"), last)


@pytest.mark.parametrize("before, now, fired", [
    ("B" * 10, "-" * 4 + "B" * 6, []),                          # just under half lost
    ("B" * 10, "-" * 5 + "B" * 5, [("data-lost", 5, 10)]),      # exactly half
    ("B" * 11, "-" * 5 + "B" * 6, []),
    ("B" * 11, "-" * 6 + "B" * 5, [("data-lost", 6, 11)]),
    ("B" * 9, "-" * 8 + "B", []),                               # fewer than 10 had data: all of them must have lost it
    ("B" * 9, "-" * 9, [("data-lost", 9, 9)]),
    ("B" * 9 + "-", "-" * 9 + "-", [("data-lost", 9, 9)]),      # a run without data before is not counted
    ("B" * 10, "A" * 4 + "B" * 6, []),
    ("B" * 10, "A" * 5 + "B" * 5, [("grade-up", 5, 10)]),
    ("B" * 10, "C" * 4 + "B" * 6, []),
    ("B" * 10, "C" * 3 + "D" * 2 + "B" * 5, [("grade-down", 5, 10)]),
    ("B" * 9, "C" * 9, []),                                     # grades need 10 runs
    ("B" * 10, "A" * 4 + "C" * 4 + "B" * 2, []),                # half moved, but not in one direction
])
def test_the_rule_at_its_limits(before, now, fired):
    res = _judge(before, now)
    assert [(d["rule"], d["count"], d["of"]) for d in res["dramatic"]] == fired
    assert res["red"] == bool(fired)


def test_many_moves_under_the_limits_stay_green_and_listed():
    res = _judge("B" * 10 + "-" * 3, "A" * 4 + "C" * 4 + "-" * 2 + "BBB")
    assert not res["red"] and len(res["new"]) == 8 and len(res["status_flips"]) == 5
    text = sn.render_report(res, [])
    assert "**GREEN**" in text and "raise no alarm" in text and "NEW moves against last night (8)" in text


def test_the_report_starts_with_the_reason_and_the_issue_tracks_it():
    res = _judge("B" * 10, "C" * 10)
    text = sn.render_report(res, [])
    assert text.index("AGENCY: grade-down, 10 of 10 runs") < text.index("raise no alarm")
    assert sn.tracked_state(res) == {"AGENCY/(all keys)/grade-down": "10 of 10 runs"}


def test_a_key_that_failed_last_night_is_not_counted():
    res = _judge("B" * 10, "C" * 5 + "B" * 5, failed=["w_seed0_200t"])
    assert not res["dramatic"] and not res["red"]


def test_no_earlier_night_is_red_with_its_own_reason_and_still_becomes_the_next_baseline():
    res = sn.compare({KEY: PIN}, NIGHT0, None)
    assert res["red"] and not res["baseline_failed"]  # the rows upload is held back only by a failed lookup
    assert "no earlier night to compare with: nothing was compared" in sn.render_report(res, [])
    assert sn.tracked_state(res) == {"baseline/(all)/no-earlier-night": "no earlier night to compare with"}
    workflow = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "simq-nightly.yml").read_text(encoding="utf-8")
    assert "if: ${{ always() && github.event_name == 'schedule' && steps.baseline.outputs.failed != 'true' }}" in workflow


def test_a_failed_run_without_a_pin_stays_green():
    assert not run(doc(NIGHT0["rows"], "n1", [{"key": LONG, "reason": "rc=1", "unpinned": True}]), NIGHT0)["red"]


@pytest.mark.parametrize("runs", [1, 9, 10, 24])
def test_the_injected_demo_fires_the_rule(runs):
    night = _night("B" * runs, "n1")
    anchors = {r["key"]: {"AGENCY": {"grade": "B", "score": 0.6}} for r in night["rows"]}
    res = sn.compare(anchors, sn.inject_move(night), _night("B" * runs, "n0"))
    assert res["red"] and [(d["rule"], d["count"]) for d in res["dramatic"]] == [("data-lost", runs)]
