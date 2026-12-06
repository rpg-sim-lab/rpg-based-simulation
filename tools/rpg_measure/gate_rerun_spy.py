"""One arm of the gate re-run (TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD): impl-2's corpus tally spy, unchanged, for more tests.

The spy is ``corpus_test_tally_spy.py`` from commit 4f6acf795 (sha256 a7096e6d...; the version the r5 pass used), extracted next to this file by the launcher.
For the grade-stability labels this file adds five tests to the spy's ``TESTS`` table and calls the spy's own ``main``: the tree's own test function, one
quality report, one engine run, normalized == raw / D, the tree unchanged. Nothing about scoring lives here.

The one different arm is ``POP``, ``test_generated_frontier_3_42_extended_population_stability``: it drives the Kernel directly (3 trials of 1000 ticks, no
audit_mode, throttled), so the spy's one-report/one-run controls do not fit it. Its wrapper counts the Kernels the test builds and records the alive count at every
checkpoint the test reads, per trial, then reports each floor's margin. Floors only, no before/after delta: with the wall-clock throttle a one-trial difference cannot
be told from timing noise.

Usage (cwd = the frozen tree, PYTHONPATH = the tree)::

    PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 python -B gate_rerun_spy.py <LABEL> <out.json> [<ticks cap>]

The optional ticks cap is for kit_preflight's short fixture only (a grade label): it caps the ticks the test passes to ``tools.calibrate_simq._run_engine``.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_test_tally_spy as spy  # noqa: E402 -- impl-2's spy, extracted next to this file

GRADE_TESTS = {
    "FLW42": ("test_frontier_living_world_seed42_200t_social_grade_stability", "frontier_living_world_seed42_200t"),
    "FM42": ("test_frontier_marches_seed42_200t_narrative_grade_stability", "frontier_marches_seed42_200t"),
    "URB42K": ("test_urban_political_seed42_1000t_social_grade_stability", "urban_political_seed42_1000t"),
    "URB123C": ("test_urban_political_seed123_500t_cognition_grade_stability", "urban_political_seed123_500t"),
    "PROBE": ("test_urban_political_selfmodel_probe_seed42_200t_social_world_grade_stability", "urban_political_selfmodel_probe_seed42_200t"),
}
POP_FUNC = "test_generated_frontier_3_42_extended_population_stability"
EARLY = (100, 300, 500, 700, 800)   # the test's per-trial 60% floors
FLOORS = {"early_fraction": 0.6, "tick_900_fraction": 0.35, "tick_1000_fraction": 0.08}   # the in-test constants (test_corpus_diversity.py)
CHECKPOINTS = EARLY + (900, 1000)
N_TRIALS = 3


def cap_ticks(cap: int) -> None:
    """Preflight only: wrap the tree's ``_run_engine`` so the test's run is at most ``cap`` ticks (the spy then wraps this wrapper)."""
    import tools.calibrate_simq as cs  # noqa: PLC0415 -- the frozen tree's module (PYTHONPATH = the tree), patched before the spy imports it

    real = cs._run_engine

    def run_engine(name: str, seed: int, ticks: int, *args: Any, **kwargs: Any) -> Any:
        return real(name, seed, min(ticks, cap), *args, **kwargs)

    cs._run_engine = run_engine


def grade_arm(argv: list[str]) -> int:
    """A grade-stability label: the spy's own main, then ``ticks_cap`` added to its out json."""
    spy.TESTS.update(GRADE_TESTS)
    if len(argv) > 2:
        cap_ticks(int(argv[2]))
    rc = spy.main(argv[:2])
    out_path = os.path.abspath(argv[1])
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["ticks_cap"] = int(argv[2]) if len(argv) > 2 else None
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
    if rc == 0:
        print(f"GATE RERUN OK {argv[0]}")
    return rc


def margins(trials: list[dict]) -> dict:
    """Each floor's margin (alive minus the floor) from the per-trial alive counts, using the test's own constants and checkpoints."""
    out: dict = {"per_trial_early": [], "tick_900": None, "tick_1000": None, "min_alive_1000": None}
    for trial in trials:
        start = trial["starting"]
        out["per_trial_early"].append({str(t): round(trial["alive"].get(str(t), float("nan")) - FLOORS["early_fraction"] * start, 2) for t in EARLY})
    if trials and all("900" in t["alive"] and "1000" in t["alive"] for t in trials):
        start = trials[0]["starting"]
        mean_900 = sum(t["alive"]["900"] for t in trials) / len(trials)
        mean_1000 = sum(t["alive"]["1000"] for t in trials) / len(trials)
        out["tick_900"] = {"mean_alive": round(mean_900, 3), "floor": round(FLOORS["tick_900_fraction"] * start, 3), "margin": round(mean_900 - FLOORS["tick_900_fraction"] * start, 3)}
        out["tick_1000"] = {"mean_alive": round(mean_1000, 3), "floor": round(FLOORS["tick_1000_fraction"] * start, 3), "margin": round(mean_1000 - FLOORS["tick_1000_fraction"] * start, 3)}
        out["min_alive_1000"] = min(t["alive"]["1000"] for t in trials)
    return out


def population_arm(argv: list[str]) -> int:
    """The population test's own function under a counting Kernel subclass; floors only. Exit 1 on a VOID (a control failed)."""
    out_path = os.path.abspath(argv[1])
    tree = os.getcwd()
    sys.path[0] = tree  # the tree's code, never this kit's directory; imported only after this line
    import src.engine.kernel as kernel_module  # noqa: PLC0415 -- the frozen tree's code, importable only after sys.path[0] = the tree
    from tests.unit.worldassembly import test_corpus_diversity as module  # noqa: PLC0415 -- same reason

    out_dir = os.path.dirname(out_path)
    os.makedirs(out_dir, exist_ok=True)
    code_roots = {"kernel": os.path.abspath(kernel_module.__file__), "test_module": os.path.abspath(module.__file__)}
    runs_existed = os.path.exists(os.path.join(tree, "data", "runs"))
    before = spy.tree_snapshot(tree)
    kernels: list = []
    real_kernel = kernel_module.Kernel

    class CountingKernel(real_kernel):  # type: ignore[valid-type, misc]
        """The real Kernel, counting its ticks and reading the alive count at the test's checkpoints (the same count the test takes)."""

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self._gate_ticks = 0
            self._gate_start = len(self._state.entities)
            self._gate_alive: dict = {}
            kernels.append(self)

        def tick_once(self, *args: Any, **kwargs: Any) -> Any:
            result = super().tick_once(*args, **kwargs)
            self._gate_ticks += 1
            if self._gate_ticks in CHECKPOINTS:
                self._gate_alive[str(self._gate_ticks)] = sum(1 for e in self._state.entities.values() if e.combat.alive)
            return result

    kernel_module.Kernel = CountingKernel
    t0 = time.perf_counter()
    try:
        verdict, detail = spy.run_test(module, POP_FUNC)
    finally:
        kernel_module.Kernel = real_kernel
    elapsed = round(time.perf_counter() - t0, 2)

    trials = [{"starting": k._gate_start, "ticks_run": k._gate_ticks, "alive": k._gate_alive} for k in kernels]
    problems = [f"code not from the tree: {name}" for name, path in code_roots.items() if not path.startswith(tree + os.sep)]
    if verdict == "ERROR":
        problems.append("the test raised a non-assertion exception (see detail)")
    if verdict == "PASS" and (len(trials) != N_TRIALS or any(t["ticks_run"] != 1000 for t in trials)):
        problems.append(f"the test passed but {len(trials)} trial(s) ran, ticks {[t['ticks_run'] for t in trials]}; expected {N_TRIALS} x 1000")
    moved = spy.move_runs_out(tree, [], runs_existed, out_dir)
    after = spy.tree_snapshot(tree)
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    if changed:
        problems.append(f"{len(changed)} tree path(s) changed by the run")
    doc = {
        "kit": "gate_rerun", "test": "POP", "test_function": POP_FUNC, "tree": tree, "code_roots": code_roots, "elapsed_s": elapsed, "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "mode": "floors only (throttled kernel, no audit_mode, no before/after delta)", "in_test_constants": {"early_checkpoints": list(EARLY), **FLOORS, "n_trials": N_TRIALS},
        "verdict": verdict, "verdict_detail": detail, "trials": trials, "margins": margins(trials), "tree_changed_paths": changed[:50], "tree_changed_count": len(changed),
        "engine_runs_moved_to": moved, "hooks": {"kernels_built": len(kernels)}, "positive_control": "PASS" if not problems else "FAIL", "problems": problems,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
    if problems:
        print("GATE RERUN VOID: " + "; ".join(problems))
        return 1
    print(f"GATE RERUN OK POP {verdict} trials={len(trials)} elapsed={elapsed}s")
    return 0


def main(argv: list[str]) -> int:
    """POP runs the population wrapper; every other label is a grade-stability arm through the spy."""
    try:
        return population_arm(argv) if argv[0] == "POP" else grade_arm(argv)
    except Exception:  # noqa: BLE001 -- a crash is a VOID arm with its traceback, never a silent skip
        print("GATE RERUN VOID: " + traceback.format_exc().splitlines()[-1])
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
