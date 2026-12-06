"""One arm of the GF123 / FE42 attribution read (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B).

Runs ONE corpus grade-stability test by calling the frozen tree's own test function (as pytest would), so the world, seed, ticks, anchors, band and
tolerance are that commit's own. The test's verdict is its own: the function returns (PASS) or raises AssertionError (FAIL, with its text); any other
exception is ERROR and the arm is VOID. Two in-memory wraps, no file of the tree edited: ``tools.calibrate_simq._build_hub`` (the test imports it inside
its body, at call time) wraps ``get_quality_report`` on the hub instance it returns, recording every pillar of the report; ``_run_engine`` records the run dir.

Usage (cwd = the frozen tree, PYTHONPATH = the tree)::

    PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 python -B corpus_test_tally_spy.py <GF123|FE42|FE123|URB42|FLW123|URB123|HERO> <out.json>

Prints ``CORPUS TALLY OK <test> <PASS|FAIL>`` when the positive control holds (one report per trial; every scored pillar's normalized_score == raw_score / D
with D as QualityReportBuilder.build computes it; code from the tree; the tree unchanged), else ``CORPUS TALLY VOID: <why>`` and exit 1. The engine's
``data/runs`` is MOVED next to the out file, or under ``$CORPUS_TALLY_KEEP_DIR/<tree name>`` when set (nothing is deleted).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time
import traceback
from collections import Counter
from typing import Any, Callable

TESTS = {
    "GF123": ("test_generated_frontier_3_42_seed123_200t_combat_narrative_grade_stability", "generated_frontier_3_42_seed123_200t"),
    "FE42": ("test_frontier_extended_seed42_200t_narrative_grade_stability", "frontier_extended_seed42_200t"),
    "FE123": ("test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability", "frontier_extended_seed123_200t"),
    "URB42": ("test_urban_political_seed42_200t_social_grade_stability", "urban_political_seed42_200t"),
    "FLW123": ("test_frontier_living_world_seed123_200t_combat_narrative_grade_stability", "frontier_living_world_seed123_200t"),
    "URB123": ("test_urban_political_seed123_1000t_social_economy_grade_stability", "urban_political_seed123_1000t"),
    "HERO": ("test_hero_guild_routing_seed42_1000t_cognition_grade_stability", "hero_guild_routing_seed42_1000t"),
}
FIXTURE = os.path.join("tests", "simulation_quality", "fixtures", "grade_anchors.json")
DROPPED = ("event_id", "run_id")  # fresh per process, so not part of the stream's content


def event_digest(path: str) -> tuple[str, dict]:
    """sha256 over the run's events in file order with ``event_id`` and ``run_id`` dropped, and the event-type histogram."""
    digest = hashlib.sha256()
    counts: Counter = Counter()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            counts[row.get("event_type", "<none>")] += 1
            for key in DROPPED:
                row.pop(key, None)
            digest.update(json.dumps(row, sort_keys=True).encode("utf-8") + b"\n")
    return digest.hexdigest(), dict(sorted(counts.items()))


def normaliser(tick: int, last_event_tick: int) -> int:
    """The denominator QualityReportBuilder.build uses: max(tick // 4, last_event_tick), or the tick when nothing was scored."""
    effective_tick = max(1, tick)
    return max(max(1, effective_tick // 4), last_event_tick) if last_event_tick > 0 else effective_tick


def tree_snapshot(tree: str) -> dict:
    """(size, mtime_ns) of every path outside data/runs, compared before and after the run."""
    snap = {}
    runs = os.path.join("data", "runs")
    for root, dirs, files in os.walk(tree):
        rel_root = os.path.relpath(root, tree)
        if rel_root == runs or rel_root.startswith(runs + os.sep):
            dirs[:] = []
            continue
        for name in files:
            path = os.path.join(root, name)
            st = os.lstat(path)
            snap[os.path.relpath(path, tree)] = (st.st_size, st.st_mtime_ns)
    return snap


class Capture:
    """What the two wraps saw: every report the test's hub returned (with its accumulators' last_event_tick and the hub's tick) and every engine run dir."""

    def __init__(self) -> None:
        self.reports: list[dict] = []
        self.run_dirs: list[str] = []

    def wrap_build_hub(self, real: Callable) -> Callable:
        """A ``_build_hub`` that returns the real hub with ``get_quality_report`` wrapped on that instance."""
        def build_hub(*args: Any, **kwargs: Any) -> Any:
            hub, persistence = real(*args, **kwargs)
            real_report = hub.get_quality_report

            def get_quality_report() -> Any:
                report = real_report()
                self.reports.append(self.pillars_of(hub, report))
                return report

            hub.get_quality_report = get_quality_report
            return hub, persistence
        return build_hub

    def wrap_run_engine(self, real: Callable) -> Callable:
        """A ``_run_engine`` that records the run dir it returns."""
        def run_engine(*args: Any, **kwargs: Any) -> Any:
            result = real(*args, **kwargs)
            self.run_dirs.append(result[0])
            return result
        return run_engine

    @staticmethod
    def pillars_of(hub: Any, report: Any) -> dict:
        """Every pillar of the report, with the normaliser inputs from the hub."""
        tick = hub._tick
        out = {}
        for pid, acc in hub._accumulators.items():
            snap = report.pillars[pid.value]
            last = acc.last_event_tick
            out[pid.value] = {"raw_score": snap.raw_score, "event_count": snap.event_count, "normalized_score": snap.normalized_score, "grade": snap.grade,
                              "status": snap.status, "min_events": snap.min_events, "last_event_tick": last, "tick": tick, "denominator": normaliser(tick, last)}
        return {"tick": tick, "pillars": out}


def positive_control(capture: Capture) -> list[str]:
    """What breaks the claim that the recorded values ARE the test's: report count, and normalized == raw / D for every scored pillar."""
    problems = []
    if len(capture.reports) != 1:
        problems.append(f"{len(capture.reports)} quality report(s) captured, expected 1 (n_trials = 1)")
    for report in capture.reports:
        for name, p in report["pillars"].items():
            if p["normalized_score"] is not None and p["raw_score"] / p["denominator"] != p["normalized_score"]:
                problems.append(f"{name}: raw/D {p['raw_score'] / p['denominator']!r} != normalized {p['normalized_score']!r}")
    return problems


def run_test(module: Any, func_name: str) -> tuple[str, str]:
    """The test's own verdict: PASS (returns), FAIL (AssertionError, with its text) or ERROR (anything else, with the traceback)."""
    try:
        getattr(module, func_name)()
        return "PASS", ""
    except AssertionError as exc:
        return "FAIL", str(exc)
    except Exception:  # noqa: BLE001 -- any other exception is an ERROR verdict, recorded whole, and voids the arm
        return "ERROR", traceback.format_exc()


def move_runs_out(tree: str, run_dirs: list[str], runs_existed: bool, out_dir: str) -> str:
    """MOVE the engine's run(s), or the whole data/runs the run created, out of the tree; nothing is deleted."""
    moved = os.path.join(out_dir, "engine_data_runs")
    if runs_existed:
        os.makedirs(moved, exist_ok=True)
        for run_dir in run_dirs:
            shutil.move(os.path.join(tree, run_dir), os.path.join(moved, os.path.basename(run_dir)))
    elif os.path.exists(os.path.join(tree, "data", "runs")):
        shutil.move(os.path.join(tree, "data", "runs"), moved)
    return moved


def main(argv: list[str]) -> int:
    """One arm: the tree's own test, the captured report, the positive control, the out json; exit 1 on a VOID."""
    label, out_path = argv[0], os.path.abspath(argv[1])
    func_name, run_key = TESTS[label]
    tree = os.getcwd()
    sys.path[0] = tree  # the tree's code, never this kit's directory; imported only after this line
    import tools.calibrate_simq as cs  # noqa: PLC0415 -- the frozen tree's code, importable only after sys.path[0] = the tree
    from tests.unit.worldassembly import test_corpus_diversity as module  # noqa: PLC0415 -- same reason

    keep = os.environ.get("CORPUS_TALLY_KEEP_DIR")
    out_dir = os.path.join(keep, os.path.basename(tree)) if keep else os.path.dirname(out_path)
    os.makedirs(out_dir, exist_ok=True)
    code_roots = {"calibrate_simq": os.path.abspath(cs.__file__), "test_module": os.path.abspath(module.__file__)}
    with open(os.path.join(tree, FIXTURE), encoding="utf-8") as fh:
        anchors = json.load(fh).get(run_key)
    runs_existed = os.path.exists(os.path.join(tree, "data", "runs"))
    before = tree_snapshot(tree)

    capture = Capture()
    real_build_hub, real_run_engine = cs._build_hub, cs._run_engine
    cs._build_hub, cs._run_engine = capture.wrap_build_hub(real_build_hub), capture.wrap_run_engine(real_run_engine)
    t0 = time.perf_counter()
    try:
        verdict, detail = run_test(module, func_name)
    finally:
        cs._build_hub, cs._run_engine = real_build_hub, real_run_engine
    elapsed = round(time.perf_counter() - t0, 2)

    digests = [event_digest(os.path.join(tree, d, "simulation_events.jsonl")) for d in capture.run_dirs]
    problems = positive_control(capture)
    problems += [f"code not from the tree: {name}" for name, path in code_roots.items() if not path.startswith(tree + os.sep)]
    if verdict == "ERROR":
        problems.append("the test raised a non-assertion exception (see detail)")
    if len(capture.run_dirs) != 1:
        problems.append(f"{len(capture.run_dirs)} engine run(s) captured, expected 1")
    moved = move_runs_out(tree, capture.run_dirs, runs_existed, out_dir)
    after = tree_snapshot(tree)
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    if changed:
        problems.append(f"{len(changed)} tree path(s) changed by the run")

    doc = {
        "kit": "corpus_attribution", "test": label, "test_function": func_name, "run_key": run_key, "tree": tree, "code_roots": code_roots,
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "rpg_measure_cache": os.environ.get("RPG_MEASURE_CACHE"), "elapsed_s": elapsed,
        "verdict": verdict, "verdict_detail": detail, "anchors": anchors, "reports": capture.reports,
        "event_digest": digests[0][0] if digests else None, "event_histogram": digests[0][1] if digests else {},
        "hooks": {"reports_captured": len(capture.reports), "runs_captured": len(capture.run_dirs)},
        "tree_changed_paths": changed[:50], "tree_changed_count": len(changed), "engine_runs_moved_to": moved,
        "positive_control": "PASS" if not problems else "FAIL", "problems": problems,
    }
    for path in [out_path] + ([os.path.join(out_dir, "corpus_tally.json")] if keep else []):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
    if problems:
        print("CORPUS TALLY VOID: " + "; ".join(problems))
        return 1
    print(f"CORPUS TALLY OK {label} {verdict} digest={doc['event_digest'][:16]} elapsed={elapsed}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
