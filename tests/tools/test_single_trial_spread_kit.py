"""Offline checks of the SINGLE-TRIAL-200T spread kit (evidence branch evidence/single-trial-spread-kit). No simulation tick runs here: the compile is real, the Kernel is not built."""
from __future__ import annotations

import dataclasses
import json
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


def _fake_cell(hashes):
    def fake(tree, out, key, k):
        return {"key": key, "k": k, "rep": k, "exit": 0, "wall_s": 1.0, "run_id": f"id{k}", "pillars": {}, "overall": None, "end_state_hash": hashes[k]}

    return fake


def test_positive_control_stops_when_the_end_states_are_equal(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({1: "a", 2: "a"}))
    assert driver.positive_control(tmp_path, tmp_path) is False


def test_positive_control_passes_when_the_end_states_differ_and_resumes(tmp_path, monkeypatch):
    monkeypatch.setattr(driver, "run_cell", _fake_cell({1: "a", 2: "b"}))
    assert driver.positive_control(tmp_path, tmp_path) is True
    monkeypatch.setattr(driver, "run_cell", lambda *a: pytest.fail("a finished cell must not run again"))
    assert driver.positive_control(tmp_path, tmp_path) is True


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


def test_summary_tolerances_agree_with_simq_pillar_compare():
    from tools.test_architecture import simq_pillar_compare as compare

    assert (summary.SCORE_ABS_FLOOR, summary.SCORE_REL_PCT) == (compare.SCORE_ABS_FLOOR, compare.SCORE_REL_PCT) and summary.GRADE_ORDER == compare.GRADE_ORDER
    for actual, anchor in (("A", "S"), ("B", "S"), ("F", "D")):
        assert summary.within_band(actual, anchor) == compare.within_band(actual, anchor)
    for actual, anchor in ((0.40, 0.36), (0.45, 0.36), (1.2, 1.0), (1.3, 1.0)):
        assert summary.within_score(actual, anchor) == compare.within_score(actual, anchor)
