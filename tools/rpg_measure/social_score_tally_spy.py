"""One arm of the per-rule SOCIAL breakdown (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED).

Runs EXACTLY the path of ``tests/unit/worldassembly/test_corpus_diversity.py::test_urban_political_seed42_1000t_social_grade_stability``: one audit_mode engine run
through the frozen tree's own ``tools.calibrate_simq`` helpers, then a replay of its ``simulation_events.jsonl`` through a fresh hub. Before the replay, ``add`` of that
REPLAY hub's SOCIAL ``PillarAccumulator`` instance is wrapped (instance attribute only; no file of the tree is edited). The wrapper calls the real ``add`` and keeps a record
only when it returns True, i.e. exactly the records ``raw_score`` sums.

Usage (cwd = the frozen tree, PYTHONPATH = the tree)::

    PYTHONDONTWRITEBYTECODE=1 python -B social_score_tally_spy.py <world> <seed> <ticks> <out.json>

Prints ``SOCIAL TALLY OK`` when the positive control holds (summed deltas == raw_score, kept records == event_count, raw_score / D == normalized_score), else
``SOCIAL TALLY VOID: <why>`` and exits 1. The engine's ``data/runs`` is MOVED next to the out file, or under ``$SOCIAL_TALLY_KEEP_DIR/<tree name>`` when that is set (nothing is deleted), so the tree is left as it was.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import sys
import tempfile
import time
from collections import Counter
from typing import Any

PROFILE = "urban_political"
BIN = 100
# Every SOCIAL tag the scorer can emit (src/simulation_quality/scorers/social.py), so a tag at zero still gets its row; the two window rules included.
ALL_TAGS = (
    "cooperation_active", "cooperation_dormant", "group_forming", "group_enforcement", "negotiation_active", "contract_honored", "contract_complete",
    "contract_broken", "offer_dead", "reputation_shifting", "reputation_flat", "relationship_depth", "grief_urgency", "nemesis_relation",
)


class SocialTally:
    """The records the wrapped accumulator kept, and how many ``add`` calls it refused."""

    def __init__(self) -> None:
        self.records: list[tuple[str, str, float, int]] = []  # (tag, event_type, delta, tick)
        self.add_calls = 0
        self.add_false = 0
        self.untagged = 0

    def wrap(self, accumulator: Any) -> None:
        """Replace ``add`` on this accumulator instance with a wrapper that calls the real one and keeps what it kept."""
        real_add = accumulator.add

        def add(record: Any) -> bool:
            self.add_calls += 1
            kept = real_add(record)
            if not kept:
                self.add_false += 1
                return kept
            tags = tuple(record.tags) or ("<untagged>",)
            if not record.tags:
                self.untagged += 1
            for tag in tags[:1]:  # every SOCIAL record carries exactly one tag; a second would double-count the delta
                self.records.append((tag, record.event_type, float(record.delta), int(record.tick)))
            return kept

        accumulator.add = add

    def per_tag(self, raw_score: float) -> dict:
        """Per tag: count, summed delta, share of raw_score, first/last tick, source event types, and 100-tick bins; every scorer tag has a row."""
        rows: dict = {tag: _empty_row() for tag in ALL_TAGS}
        for tag, event_type, delta, tick in self.records:
            row = rows.setdefault(tag, _empty_row())
            row["count"] += 1
            row["sum_delta"] += delta
            row["by_event_type"][event_type] = row["by_event_type"].get(event_type, 0) + 1
            row["first_tick"] = tick if row["first_tick"] is None else min(row["first_tick"], tick)
            row["last_tick"] = tick if row["last_tick"] is None else max(row["last_tick"], tick)
            key = str((tick // BIN) * BIN)
            row["bins_count"][key] = row["bins_count"].get(key, 0) + 1
            row["bins_delta"][key] = row["bins_delta"].get(key, 0.0) + delta
        for row in rows.values():
            row["share_of_raw"] = (row["sum_delta"] / raw_score) if raw_score else None
        return rows


def _empty_row() -> dict:
    return {"count": 0, "sum_delta": 0.0, "share_of_raw": None, "first_tick": None, "last_tick": None, "by_event_type": {}, "bins_count": {}, "bins_delta": {}}


class ScorerErrorCount(logging.Handler):
    """Counts the hub's swallowed ``scorer_error`` warnings (a scorer that raises scores nothing, silently)."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.by_scorer: Counter = Counter()

    def emit(self, record: logging.LogRecord) -> None:
        """Count one warning per scorer when it is a ``scorer_error``."""
        if str(record.msg).startswith("scorer_error"):
            self.by_scorer[str(record.args[0]) if record.args else "?"] += 1


def event_histogram(run_dir: str) -> dict:
    """Every event_type in the run's jsonl under the engine's own name (scored or not)."""
    counts: Counter = Counter()
    with open(os.path.join(run_dir, "simulation_events.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    counts[json.loads(line).get("event_type", "<none>")] += 1
                except ValueError:
                    counts["<unparsed line>"] += 1
    return dict(sorted(counts.items()))


def tree_snapshot(tree: str) -> dict:
    """(size, mtime_ns) of every path outside data/runs: compared before and after, it shows any file the run wrote into the tree."""
    snap = {}
    for root, dirs, files in os.walk(tree):
        rel_root = os.path.relpath(root, tree)
        if rel_root == os.path.join("data", "runs") or rel_root.startswith(os.path.join("data", "runs") + os.sep):
            dirs[:] = []
            continue
        for name in files:
            path = os.path.join(root, name)
            st = os.lstat(path)
            snap[os.path.relpath(path, tree)] = (st.st_size, st.st_mtime_ns)
    return snap


def normaliser(tick: int, last_event_tick: int) -> int:
    """The denominator QualityReportBuilder.build uses (quality_report.py): max(tick // 4, last_event_tick), or the tick when nothing was scored."""
    effective_tick = max(1, tick)
    return max(max(1, effective_tick // 4), last_event_tick) if last_event_tick > 0 else effective_tick


def positive_control(tally: SocialTally, snap: Any, denominator: int) -> list[str]:
    """What breaks the claim that the tally IS the score: summed deltas, kept count, raw/D, untagged records. Empty when it holds."""
    problems = []
    summed = sum(delta for _, _, delta, _ in tally.records)
    if summed != snap.raw_score:
        problems.append(f"summed deltas {summed!r} != raw_score {snap.raw_score!r}")
    if len(tally.records) != snap.event_count:
        problems.append(f"kept records {len(tally.records)} != event_count {snap.event_count}")
    if snap.normalized_score is None:
        problems.append(f"normalized_score is None ({snap.event_count} SOCIAL events < min_events {snap.min_events}): raw/D cannot be checked")
    elif snap.raw_score / denominator != snap.normalized_score:
        problems.append(f"raw/D {snap.raw_score / denominator!r} != normalized_score {snap.normalized_score!r}")
    if tally.untagged:
        problems.append(f"{tally.untagged} kept record(s) without a tag")
    return problems


class Replay:
    """The replay hub the test scores with, its SOCIAL accumulator wrapped by ``SocialTally`` and its ``_translate`` counted, both as instance attributes only."""

    def __init__(self, cs: Any, pillar: Any, weights: Any, cal_dir: str, run_id: str) -> None:
        self.hub, self.persistence = cs._build_hub(weights, cal_dir, run_id)
        self.accumulator = self.hub._accumulators[pillar]
        self.tally = SocialTally()
        self.tally.wrap(self.accumulator)
        self.translated: Counter = Counter()
        real_translate = self.hub._translate

        def translate(envelope: Any) -> Any:  # counts what each envelope is scored as (e.g. lifecycle + action level_up -> level_up)
            out = real_translate(envelope)
            self.translated[out.event_type] += 1
            return out

        self.hub._translate = translate

    def run(self, cs: Any, engine_run_dir: str) -> tuple[Any, int]:
        """Replay the run's jsonl exactly as the test does; the report and the number of envelopes replayed."""
        replayed = cs._replay_jsonl_through_hub(engine_run_dir, self.hub)
        report = self.hub.get_quality_report()
        self.persistence.write_report(report)
        self.persistence.shutdown()
        return report, replayed


def move_runs_out(tree: str, engine_run_dir: str, runs_existed: bool, out_dir: str) -> str:
    """MOVE the engine's run (or the whole data/runs it created) out of the tree; nothing is deleted."""
    moved = os.path.join(out_dir, "engine_data_runs")
    if runs_existed:
        shutil.move(os.path.join(tree, engine_run_dir), os.path.join(moved, os.path.basename(engine_run_dir)))
    else:
        shutil.move(os.path.join(tree, "data", "runs"), moved)
    return moved


def social_block(snap: Any, replay: Replay, denominator: int) -> dict:
    """The normaliser inputs and the pillar's own result."""
    return {"raw_score": snap.raw_score, "event_count": snap.event_count, "negative_count": snap.negative_count, "last_event_tick": replay.accumulator.last_event_tick,
            "tick": replay.hub._tick, "denominator": denominator, "normalized_score": snap.normalized_score, "grade": snap.grade, "status": snap.status,
            "min_events": snap.min_events}


def main(argv: list[str]) -> int:
    """One arm: the engine run, the wrapped replay, the positive control, the out json; exit 1 on a VOID."""
    world, seed, ticks, out_path = argv[0], int(argv[1]), int(argv[2]), os.path.abspath(argv[3])
    tree = os.getcwd()
    sys.path[0] = tree  # the tree's code, never this kit's directory; imported only after this line
    import src  # noqa: PLC0415 -- the frozen tree's code, importable only after sys.path[0] = the tree
    import tools.calibrate_simq as cs  # noqa: PLC0415 -- the frozen tree's code, importable only after sys.path[0] = the tree
    from src.simulation_quality.pillars import PillarId  # noqa: PLC0415 -- the frozen tree's code, importable only after sys.path[0] = the tree

    code_roots = {"src": os.path.dirname(os.path.abspath(src.__file__)), "calibrate_simq": os.path.abspath(cs.__file__)}
    runs_existed = os.path.exists(os.path.join(tree, "data", "runs"))
    before = tree_snapshot(tree)
    # SOCIAL_TALLY_KEEP_DIR (the preflight's fixture run): kit_preflight removes its own temp out dir, so the evidence (a copy of the out json, the engine run, the
    # hub's calibration dir) goes to <keep>/<tree name> instead, and nothing the run made is lost.
    keep = os.environ.get("SOCIAL_TALLY_KEEP_DIR")
    out_dir = os.path.join(keep, os.path.basename(tree)) if keep else os.path.dirname(out_path)
    os.makedirs(out_dir, exist_ok=True)

    profile = cs._resolve_profile(PROFILE)
    t0 = time.perf_counter()
    engine_run_dir, engine_elapsed, run_id = cs._run_engine(world, seed, ticks, extra_flags=cs._load_profile_feature_flags(profile), audit_mode=True)
    errors = ScorerErrorCount()
    logging.getLogger("src.simulation_quality.quality_hub").addHandler(errors)
    replay = Replay(cs, PillarId.SOCIAL, cs._load_weights(profile), tempfile.mkdtemp(prefix="cal_", dir=out_dir), run_id or f"{PROFILE}_seed{seed}_{ticks}t_trial0")
    report, replayed = replay.run(cs, engine_run_dir)
    histogram = event_histogram(engine_run_dir)

    snap = report.pillars["SOCIAL"]
    social = social_block(snap, replay, normaliser(replay.hub._tick, replay.accumulator.last_event_tick))
    problems = positive_control(replay.tally, snap, social["denominator"])
    problems += [f"code not from the tree: {name}" for name, path in code_roots.items() if not path.startswith(tree + os.sep)]
    moved_runs = move_runs_out(tree, engine_run_dir, runs_existed, out_dir)
    after = tree_snapshot(tree)
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    if changed:
        problems.append(f"{len(changed)} tree path(s) changed by the run")

    doc = {
        "kit": "social_score_breakdown", "world": world, "seed": seed, "ticks": ticks, "profile": profile, "audit_mode": True, "tree": tree, "code_roots": code_roots,
        "run_id": run_id, "engine_elapsed_s": round(engine_elapsed, 2), "total_elapsed_s": round(time.perf_counter() - t0, 2),
        "wrapped_instance": f"QualityHub._accumulators[PillarId.SOCIAL] of the replay hub built by tools.calibrate_simq._build_hub (id {id(replay.accumulator):#x}), "
                            "replayed by _replay_jsonl_through_hub",
        "add_calls": replay.tally.add_calls, "add_returned_false": replay.tally.add_false, "scorer_errors": dict(errors.by_scorer), "replayed_envelopes": replayed,
        "social": social, "per_tag": replay.tally.per_tag(snap.raw_score), "hooks": {"social_add_kept": len(replay.tally.records)},
        "event_histogram": histogram, "translated_histogram": dict(sorted(replay.translated.items())),
        "tree_changed_paths": changed[:50], "tree_changed_count": len(changed), "engine_runs_moved_to": moved_runs,
        "positive_control": "PASS" if not problems else "FAIL", "problems": problems,
    }
    for path in [out_path] + ([os.path.join(out_dir, "social_tally.json")] if keep else []):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
    if problems:
        print("SOCIAL TALLY VOID: " + "; ".join(problems))
        return 1
    print(f"SOCIAL TALLY OK raw={snap.raw_score} D={social['denominator']} normalized={snap.normalized_score} kept={len(replay.tally.records)} "
          f"add_false={replay.tally.add_false}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
