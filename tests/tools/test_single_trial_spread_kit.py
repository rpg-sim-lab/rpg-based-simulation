"""Offline checks of the SINGLE-TRIAL-200T spread kit (evidence branch evidence/single-trial-spread-kit). No simulation tick runs here: the compile is real, the Kernel is not built."""
from __future__ import annotations

import dataclasses
import json
import re
import sys
from pathlib import Path

import pytest

KIT = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure" / "single_trial_spread"
sys.path.insert(0, str(KIT))

import canon  # noqa: E402
import driver  # noqa: E402
import keys as keyset  # noqa: E402
import perturb  # noqa: E402
import summary  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests" / "simulation_quality" / "fixtures" / "grade_anchors.json"
FLW = "frontier_living_world_seed42_200t"


@pytest.fixture(scope="module")
def flw_compiled():
    from tools.calibrate_simq import _load_world_state

    profile, anchor, ticks, world = keyset.resolve(FLW)
    state, _report = _load_world_state(world, anchor)
    assert state is not None
    return anchor, world, state


def test_keys_are_the_eleven_anchor_keys_with_the_dispatch_tick_mix():
    ticks = sorted(keyset.resolve(k)[2] for k in keyset.KEYS)
    assert len(set(keyset.KEYS)) == 11 and ticks == [200] * 8 + [500] + [1000] * 2
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert [k for k in keyset.KEYS if k not in fixture] == []


@pytest.mark.parametrize("key", keyset.KEYS)
def test_no_key_is_campaign_mode(key):
    keyset.assert_not_campaign(keyset.resolve(key)[0])


def test_negative_control_holds_on_the_real_compiled_state(flw_compiled):
    anchor, _world, state = flw_compiled
    result = driver.negative_control(anchor, lambda k: perturb.perturbed_state(state, anchor, k))
    assert result["ks"] == list(range(1, 9)) and len(result["hash"]) == 64


def test_negative_control_fails_when_the_replace_changes_one_more_field(flw_compiled):
    anchor, _world, state = flw_compiled

    def mutant(k):
        out = perturb.perturbed_state(state, anchor, k)
        return dataclasses.replace(out, tick=out.tick + 1) if k == 3 else out

    with pytest.raises(driver.ControlFailed, match="differs across k"):
        driver.negative_control(anchor, mutant)


def test_negative_control_fails_when_the_seed_is_not_anchor_plus_k(flw_compiled):
    anchor, _world, state = flw_compiled
    with pytest.raises(driver.ControlFailed, match="expected"):
        driver.negative_control(anchor, lambda k: dataclasses.replace(state, seed=anchor + k + 1))


def test_state_hash_ignores_only_the_top_level_seed(flw_compiled):
    anchor, _world, state = flw_compiled
    assert canon.state_hash(dataclasses.replace(state, seed=anchor + 5)) == canon.state_hash(state)
    assert canon.state_hash(dataclasses.replace(state, tick=state.tick + 1)) != canon.state_hash(state)


def test_seed_copy_scan_lists_paths_and_never_the_top_level_seed(flw_compiled):
    anchor, _world, state = flw_compiled
    paths = canon.seed_copies(state, anchor)
    assert isinstance(paths, list) and all(p != "seed" for p in paths)


def test_the_patched_loader_compiles_at_the_anchor_and_sets_only_the_seed(flw_compiled):
    anchor, world, state = flw_compiled
    asked = []

    def original(name, seed):
        asked.append(seed)
        return state, {"report": True}

    loader = perturb.make_load_world_state(original, anchor)
    out, report = loader(world, anchor + 4)
    assert asked == [anchor] and out.seed == anchor + 4 and report == {"report": True}
    assert canon.state_hash(out) == canon.state_hash(state)


def test_the_patched_loader_refuses_the_generic_fallback():
    loader = perturb.make_load_world_state(lambda name, seed: (None, None), 42)
    with pytest.raises(RuntimeError, match="did not compile"):
        loader("w", 43)


# The real k=1 / k=2 pair of the stopped AC2 run (FLW s42 200t, ac2_out/rows.jsonl): same engine fingerprint, SOCIAL moved. Only the values the tests need.
REAL_FINGERPRINT = "c41f8df84a7a6ac771adbdc01a4cce8c"
REAL_K1 = {"raw": 15299.0, "events": 4093, "overall": ["S", 12.018856822090186]}
REAL_K2 = {"raw": 15303.0, "events": 4094, "overall": ["S", 12.021713964947327]}


def _cell(values, fingerprint=REAL_FINGERPRINT, dump="d1"):
    return {"pillars": {"SOCIAL": {"raw": values["raw"], "events": values["events"]}}, "overall": values["overall"],
            "fingerprint_hash": fingerprint, "end_state_hash": dump}


def _fake_cell(cells):
    """``cells[(k, call)]`` -> row fields; a repeat call is the second call for k=1."""
    calls = {}

    def fake(tree, out, key, k, tag=""):
        calls[k] = calls.get(k, 0) + 1
        return {"key": key, "k": k, "rep": k, "exit": 0, "wall_s": 1.0, "run_id": f"id{k}{tag}", **cells[(k, calls[k])]}

    return fake


GOOD = {(1, 1): _cell(REAL_K1), (2, 1): _cell(REAL_K2), (1, 2): _cell(REAL_K1)}


def _positive_record(out):
    return json.loads((out / "controls.json").read_text(encoding="utf-8"))["positive_control"]


def test_positive_control_passes_on_the_real_pair_whose_fingerprint_is_identical(tmp_path, monkeypatch):
    (tmp_path / "controls.json").write_text(json.dumps({FLW: {"seed_copy_paths": []}}), encoding="utf-8")
    monkeypatch.setattr(driver, "run_cell", _fake_cell(GOOD))
    assert driver.positive_control(tmp_path, tmp_path) is True
    assert _positive_record(tmp_path)["k1_vs_k2_differed"] == ["pillar_vector"] and _positive_record(tmp_path)["repeat_differed"] == []
    assert FLW in driver.load_controls(tmp_path)  # the negative control records are kept
    assert len(driver.load_rows(tmp_path / "rows.jsonl")) == 2 and len(driver.load_rows(tmp_path / "repeat_rows.jsonl")) == 1  # the repeat never reaches rows.jsonl
    monkeypatch.setattr(driver, "run_cell", lambda *a, **k: pytest.fail("a finished cell must not run again"))
    assert driver.positive_control(tmp_path, tmp_path) is True


@pytest.mark.parametrize("bad_repeat,signal", [
    (_cell(REAL_K1, fingerprint="fX"), "engine_fingerprint"),
    (_cell(REAL_K2), "pillar_vector"),
    (_cell(REAL_K1, dump="dX"), "canon_dump"),
])
def test_positive_control_stops_when_the_repeat_differs_on_any_signal(tmp_path, monkeypatch, capsys, bad_repeat, signal):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({**GOOD, (1, 2): bad_repeat}))
    assert driver.positive_control(tmp_path, tmp_path) is False
    assert "not reproducible" in capsys.readouterr().out and _positive_record(tmp_path)["repeat_differed"] == [signal]


def test_positive_control_stops_when_k1_and_k2_are_identical_on_all_three(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({**GOOD, (2, 1): _cell(REAL_K1)}))
    assert driver.positive_control(tmp_path, tmp_path) is False
    assert "runtime seed not reaching the trajectory" in capsys.readouterr().out


def test_positive_control_stops_on_a_dump_only_difference(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({**GOOD, (2, 1): _cell(REAL_K1, dump="d2")}))
    assert driver.positive_control(tmp_path, tmp_path) is False
    assert "dump-only difference" in capsys.readouterr().out and _positive_record(tmp_path)["dump_only"] is True


def test_positive_control_passes_on_a_fingerprint_difference_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({**GOOD, (2, 1): _cell(REAL_K1, fingerprint="f2")}))
    assert driver.positive_control(tmp_path, tmp_path) is True


def test_positive_control_stops_when_a_signal_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({**GOOD, (2, 1): _cell(REAL_K2, dump=None)}))
    assert driver.positive_control(tmp_path, tmp_path) is False
    assert _positive_record(tmp_path)["missing"] == ["canon_dump"]


def test_install_writes_the_end_state_once_and_calls_the_original_shutdown(tmp_path, monkeypatch, flw_compiled):
    import inspect
    import types

    import tools.calibrate_simq as calibrate
    from src.engine.kernel import Kernel

    assert "kernel.shutdown()" in inspect.getsource(calibrate._run_engine)  # the audit path shuts the Kernel down, so the wrapper's file gets written
    anchor, _world, state = flw_compiled
    calls = []
    monkeypatch.setattr(Kernel, "shutdown", lambda self, *a, **k: calls.append("original"))
    monkeypatch.setattr(calibrate, "_load_world_state", calibrate._load_world_state)  # restored at teardown
    perturb.install(anchor, tmp_path / "end.json")
    fake = types.SimpleNamespace(_state=state)
    Kernel.shutdown(fake)
    Kernel.shutdown(fake)
    record = json.loads((tmp_path / "end.json").read_text(encoding="utf-8"))
    assert calls == ["original", "original"]
    assert record["fingerprint_hash"] == canon.engine_hash(state, anchor) and record["end_state_hash"] == canon.state_hash(state) and record["coverage"]["leaves"] > 0


def test_coverage_reports_the_dump_size_and_its_opaque_types(flw_compiled):
    _anchor, _world, state = flw_compiled
    cover = canon.coverage(state)
    assert cover["leaves"] > 0 and cover["opaque"] == sum(cover["opaque_types"].values())


def test_engine_hash_removes_only_the_seed(flw_compiled):
    anchor, _world, state = flw_compiled
    assert canon.engine_hash(dataclasses.replace(state, seed=anchor + 3), anchor) == canon.engine_hash(state, anchor)
    assert canon.engine_hash(dataclasses.replace(state, tick=state.tick + 1), anchor) != canon.engine_hash(state, anchor)


def test_guarded_pillars_match_the_corpus_test_functions():
    import ast
    import re

    source = (REPO / "tests" / "unit" / "worldassembly" / "test_corpus_diversity.py").read_text(encoding="utf-8")
    functions = {n.name: ast.get_source_segment(source, n) for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}
    assert sorted(keyset.GUARDED) == sorted(keyset.KEYS)
    for key, (name, pillars) in keyset.GUARDED.items():
        assert name in functions, f"{name} is not in test_corpus_diversity.py"
        asserted = re.findall(r'_anchor\(\s*"([^"]+)",\s*"([A-Z]+)"\s*\)', functions[name])
        assert sorted(set(asserted)) == sorted((key, p) for p in pillars), f"{name}: {asserted}"


def test_the_corpus_tests_use_the_shared_tolerance_and_the_fixture_anchors():
    """No corpus test keeps its own floor or anchor: ``_anchor`` reads grade_anchors.json with abs_floor 0.05; the score rule and the band are the shared ones."""
    import ast

    corpus = (REPO / "tests" / "unit" / "worldassembly" / "test_corpus_diversity.py").read_text(encoding="utf-8")
    tree = ast.parse(corpus)
    anchor_fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_anchor")
    assert ast.get_source_segment(corpus, anchor_fn).count('"abs_floor": 0.05}') == 2 and "FIXTURE_PATH.read_text" in ast.get_source_segment(corpus, anchor_fn)  # the two returns of _anchor
    floors = [
        ast.get_source_segment(corpus, kw.value)
        for call in ast.walk(tree) if isinstance(call, ast.Call) and getattr(call.func, "id", None) == "_within_score_tolerance"
        for kw in call.keywords if kw.arg == "abs_floor"
    ]
    assert floors and set(floors) <= {'target["abs_floor"]', 'anchor["abs_floor"]'}, floors  # no call passes its own floor
    regression = ast.parse((REPO / "tests" / "simulation_quality" / "test_grade_regression.py").read_text(encoding="utf-8"))
    constants = {}
    for node in regression.body:  # SCORE_TOLERANCE_OVERRIDES is an annotated assignment, the two numbers are plain ones
        target = node.target if isinstance(node, ast.AnnAssign) else node.targets[0] if isinstance(node, ast.Assign) else None
        if isinstance(target, ast.Name) and target.id.startswith("SCORE_TOLERANCE"):
            constants[target.id] = ast.literal_eval(node.value)
    assert constants["SCORE_TOLERANCE_ABS_FLOOR"] == summary.SCORE_ABS_FLOOR == 0.05 and constants["SCORE_TOLERANCE_REL_PCT"] == summary.SCORE_REL_PCT == 0.20
    assert constants["SCORE_TOLERANCE_OVERRIDES"] == {}


def _ac1_rows():
    rows = [json.loads(line) for line in (KIT / "ac1_rows.jsonl").read_text(encoding="utf-8").splitlines()]
    for row in rows:
        row["k"] = row["rep"]
    third = json.loads(json.dumps(rows[0]))
    third["k"] = 3
    third["pillars"]["COMBAT"]["norm"] = 0.5  # one drifted value: anchor B 0.3264 -> out of the 20% score tolerance
    return rows + [third]


def test_summary_maths_on_the_ac1_rows():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    result = summary.summarize(_ac1_rows(), fixture)[FLW]
    combat = result["pillars"]["COMBAT"]
    assert result["n"] == 3 and combat["min"] == pytest.approx(0.32989690721649484) and combat["max"] == 0.5
    assert combat["mean"] == pytest.approx((0.32989690721649484 * 2 + 0.5) / 3) and combat["sd"] == pytest.approx(0.0983, abs=1e-3)
    assert combat["in_band"] == 2 and combat["of"] == 3 and combat["anchor_grade"] == "B"
    progression = result["pillars"]["PROGRESSION"]
    assert progression["sd"] == 0.0 and progression["in_band"] == 0  # live S 2.13 against an anchor of A 0.63: outside the score tolerance
    cognition = result["pillars"]["COGNITION"]  # the AC1 live run left COGNITION no-data; the anchor is graded
    assert cognition["no_data_k"] == [1, 2, 3] and cognition["in_band"] == 0 and "min" not in cognition
    assert result["guarded"] == ["SOCIAL"] and result["pillars"]["SOCIAL"]["guarded"] and not progression["guarded"]
    social = result["pillars"]["SOCIAL"]  # live 76.48 against anchor 57.315: 33% off, outside max(0.05, 20%) = 11.46
    assert social["in_band"] == 0 and result["guarded_k_in_band"] == 0  # SOCIAL is this key's only guarded pillar, so no k passes its corpus test; PROGRESSION (unguarded) is out of band too


def test_summary_tolerances_agree_with_simq_pillar_compare():
    from tools.test_architecture import simq_pillar_compare as compare

    assert (summary.SCORE_ABS_FLOOR, summary.SCORE_REL_PCT) == (compare.SCORE_ABS_FLOOR, compare.SCORE_REL_PCT) and summary.GRADE_ORDER == compare.GRADE_ORDER
    for actual, anchor in (("A", "S"), ("B", "S"), ("F", "D")):
        assert summary.within_band(actual, anchor) == compare.within_band(actual, anchor)
    for actual, anchor in ((0.40, 0.36), (0.45, 0.36), (1.2, 1.0), (1.3, 1.0)):
        assert summary.within_score(actual, anchor) == compare.within_score(actual, anchor)


# --- --keys: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN ---

SIX = ("frontier_living_world_seed42_200t", "frontier_marches_seed42_200t", "frontier_living_world_seed123_200t", "frontier_extended_seed42_200t",
       "urban_political_seed42_1000t", "urban_political_seed123_1000t")


def test_select_keys_keeps_the_kit_order_defaults_to_all_and_refuses_an_unknown_name():
    assert driver.select_keys(None) == driver.select_keys([]) == tuple(keyset.KEYS)
    picked = driver.select_keys(list(reversed(SIX)))
    assert list(picked) == [k for k in keyset.KEYS if k in SIX] and len(picked) == 6
    with pytest.raises(ValueError, match="not in the kit"):
        driver.select_keys([FLW, "no_such_key"])


def _real_shape_row(key, k, exit_code):
    """A row with the top-level keys of a real AC2 v2 row (/mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/rows.jsonl line 1; pillars and coverage left out, they do not matter for skipping).

    The run id has the real form <world>_<seed>_<ticks>_<pid>_<hash8>, the seed being the key's seed plus k (the real row of FLW s42 k=1 has seed 43)."""
    world, seed, ticks = re.fullmatch(r"(.+)_seed(\d+)_(\d+)t", key).groups()
    return {"key": key, "k": k, "rep": 1, "exit": exit_code, "wall_s": 15.6, "run_id": f"{world}_{int(seed) + k}_{ticks}_333944_3376e804",
            "audit_mode": True, "signals_zeroed": True, "overall": ["S", 12.018856822090186], "end_state_hash": "a" * 64, "fingerprint_hash": "c41f8df84a7a6ac771adbdc01a4cce8c"}


def test_the_runs_stage_runs_only_the_named_keys_eight_offsets_skips_finished_cells_and_reruns_failed_ones(tmp_path, monkeypatch):
    ran = []

    def fake(tree, out, key, k, tag=""):
        ran.append((key, k))
        return _real_shape_row(key, k, 0)

    monkeypatch.setattr(driver, "run_cell", fake)
    driver.append_row(tmp_path, _real_shape_row(SIX[1], 3, 0))  # finished before: not run again
    driver.append_row(tmp_path, _real_shape_row(SIX[2], 5, 1))  # failed before (exit 1): run again
    assert driver.run_all_cells(tmp_path, tmp_path, driver.select_keys(SIX)) == 0
    assert sorted(set(key for key, _ in ran)) == sorted(SIX) and len(ran) == 6 * 8 - 1
    assert (SIX[1], 3) not in ran and (SIX[2], 5) in ran


def test_keys_leave_the_controls_to_the_named_keys_and_the_positive_control_still_runs_on_flw(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(driver, "controls_for_key", lambda key: seen.append(key) or {
        "neg_control_fingerprint_hash": "f" * 12, "neg_control_hash": "h" * 12, "coverage": {"leaves": 1, "opaque": 0, "opaque_types": []}, "seed_copy_paths": []})
    other = [k for k in keyset.KEYS if k != FLW][:2]
    driver.run_controls(tmp_path, driver.select_keys(other))
    assert seen == other and set(json.loads((tmp_path / "controls.json").read_text(encoding="utf-8"))) == set(other)
    monkeypatch.setattr(driver, "run_cell", _fake_cell(GOOD))
    assert driver.positive_control(tmp_path, tmp_path) is True  # FLW s42 is not among the named keys, and the control does not need it to be
    assert {r["key"] for r in driver.load_rows(tmp_path / "rows.jsonl")} == {FLW}
    assert set(driver.load_controls(tmp_path)) == set(other) | {"positive_control"}


def test_main_refuses_an_unknown_key_before_anything_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "run_cell", lambda *a, **k: pytest.fail("nothing may run"))
    with pytest.raises(SystemExit):
        driver.main(["--tree", str(tmp_path), "--out", str(tmp_path / "o"), "--keys", "no_such_key"])
