"""The nightly batch's steps on GitHub: plan, shard configs, one summary from the shard documents, the reference lookup and the report.

``.github/workflows/nightly-batch.yml`` calls the subcommands; the rules are in ``nightly_batch_compare``. Every upload of a run's summary is named
``nightly-batch-summary`` for a batch (a scheduled run of main, or a dispatch accepted as one) and ``nightly-batch-other`` otherwise, so a repeat
or a search run is never picked up as the last good batch.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import yaml

from tools.test_architecture import (
    nightly_batch_checks,
    nightly_batch_record,
    nightly_batch_watch,
)
from tools.test_architecture import nightly_batch_compare as compare
from tools.test_architecture.rpg_gate_harness import RUN_MODULE, doc_name

CONFIG = Path("tools/test_architecture/nightly_batch/config.yaml")
BATCH_ARTIFACT = "nightly-batch-summary"
OTHER_ARTIFACT = "nightly-batch-other"
SUMMARY_FILE = "summary.json"
SIM_PATHS = ("src", "data", "config")
METRICS_MODULE = "tools.test_architecture.nightly_batch_metrics"
ROOT = Path(__file__).resolve().parents[2]
HASH_TIMEOUT_S = 3000


class LookupFailed(RuntimeError):
    """A run or artifact that should be readable is not."""


class Github:
    """The three ``gh`` calls the lookup and the watch list need; tests replace this object."""

    def __init__(self, repo: str) -> None:
        self.repo = repo

    def batch_run_ids(self) -> List[int]:
        """Runs of main that uploaded a batch summary, newest first."""
        done = subprocess.run(["gh", "api", f"repos/{self.repo}/actions/artifacts?name={BATCH_ARTIFACT}&per_page=100"], capture_output=True, text=True)
        if done.returncode != 0:
            raise LookupFailed(f"listing artifacts failed: {done.stderr.strip()}")
        rows = [a for a in json.loads(done.stdout)["artifacts"] if not a["expired"] and a["workflow_run"]["head_branch"] == "main"]
        return [a["workflow_run"]["id"] for a in sorted(rows, key=lambda a: a["created_at"], reverse=True)]

    def summary(self, run_id: int) -> Dict[str, Any]:
        for name in (BATCH_ARTIFACT, OTHER_ARTIFACT):
            with tempfile.TemporaryDirectory() as out:
                done = subprocess.run(["gh", "run", "download", str(run_id), "-R", self.repo, "-n", name, "-D", out], capture_output=True, text=True)
                if done.returncode == 0:
                    return json.loads((Path(out) / SUMMARY_FILE).read_text(encoding="utf-8"))
        raise LookupFailed(f"run {run_id}: no readable batch summary (expired or never uploaded)")

    def pull_body(self, number: int) -> str:
        done = subprocess.run(["gh", "api", f"repos/{self.repo}/pulls/{number}"], capture_output=True, text=True)
        if done.returncode != 0:
            raise LookupFailed(f"PR {number}: {done.stderr.strip()}")
        return json.loads(done.stdout)["body"] or ""


def load_settings(path: Path = CONFIG) -> Dict[str, Any]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    data["known_losses"] = data.get("known_losses") or {}
    data["known_rule_breaks"] = data.get("known_rule_breaks") or {}
    for world, entries in data["known_rule_breaks"].items():
        if any(rule not in nightly_batch_checks.RULES or not ticket for rule, ticket in entries.items()):
            raise ValueError(f"known_rule_breaks.{world}: each entry is one of {sorted(nightly_batch_checks.RULES)} with its ticket")
    return data


def parse_seeds(text: str, default: Sequence[int]) -> List[int]:
    seeds = [int(part) for part in text.replace(",", " ").split()] or list(default)
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"duplicate seed in {seeds}")
    return seeds


def all_measured(summary: Mapping[str, Any]) -> bool:
    return bool(summary["cells"]) and not any("error" in cell for cell in summary["cells"])


def same_cells(summary: Mapping[str, Any], cells: set) -> bool:
    """A batch of another world or seed set is neither a comparison nor a reason to skip."""
    return compare.cell_keys([summary]) == cells


def configured_cells(worlds: Sequence[str], seeds: Sequence[int]) -> set:
    return {(world, seed) for world in worlds for seed in seeds}


# ---------------------------------------------------------------- plan


def is_batch(event: str, ref_name: str, asked: bool, seeds: Sequence[int], default: Sequence[int], on_main: bool) -> bool:
    """A scheduled run of main is a batch; a dispatch is one only when asked, on a commit of main, with the config's own seeds."""
    if event == "schedule":
        return ref_name == "main"
    if not asked:
        return False
    if event != "workflow_dispatch" or ref_name != "main" or not on_main or list(seeds) != list(default):
        raise ValueError("a dispatch counts as a batch only from main, on a commit of main, with the config's own seeds")
    return True


def shard_matrix(worlds: Sequence[str], seeds: Sequence[int]) -> List[Dict[str, Any]]:
    """One job per world with all its seeds, so the job's two workers each have a cell."""
    return [{"world": world, "seeds": " ".join(map(str, seeds))} for world in worlds]


def _git_ok(*args: str) -> bool:
    return subprocess.run(["git", *args], capture_output=True).returncode == 0


def last_batch_sha(github: Any, cells: set) -> Optional[str]:
    """The commit of the newest batch of main with every cell of today's set measured, alarmed or not."""
    for run_id in github.batch_run_ids():
        summary = github.summary(run_id)
        if all_measured(summary) and same_cells(summary, cells):
            return summary["sha"]
    return None


def cmd_plan(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    if args.batch == "true" and args.reference_run_ids.strip():
        raise ValueError("a batch takes no reference_run_ids: it would skip the last-good and baseline comparison and could still become last good")
    seeds = parse_seeds(args.seeds, settings["seeds"])
    batch = is_batch(args.event, args.ref_name, args.batch == "true", seeds, settings["seeds"], _git_ok("merge-base", "--is-ancestor", args.sha, "origin/main"))
    skip = False
    if args.event == "schedule":
        try:
            previous = last_batch_sha(Github(args.repo), configured_cells(settings["worlds"], seeds))
            skip = previous is not None and _git_ok("diff", "--quiet", previous, args.sha, "--", *SIM_PATHS)
        except LookupFailed as exc:
            print(f"::warning::skip rule not applied, the batch runs: {exc}")
    print(f"sha={args.sha}")
    print(f"seeds={' '.join(map(str, seeds))}")
    print(f"batch={str(batch).lower()}")
    print(f"skip={str(skip).lower()}")
    print(f"hash={str(settings['hash_pair']['seed'] in seeds).lower()}")  # no first run to compare with without the pair's seed
    print(f"matrix={json.dumps({'include': shard_matrix(settings['worlds'], seeds)})}")
    return 0


def cmd_shard_config(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    shard = {"worlds": [args.world], "seeds": parse_seeds(args.seeds, []), "ticks": args.ticks or settings["ticks"], "stale_after_days": settings["stale_after_days"]}
    args.out.write_text(yaml.safe_dump(shard), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- the hash-seed pair


def cmd_hash_cell(args: argparse.Namespace) -> int:
    """The config's pair cell in its own child under the other hash seed. The harness pins hash seed 0, so it is not used here."""
    settings = load_settings(args.config)
    pair = settings["hash_pair"]
    world, seed = pair["world"], pair["seed"]
    target = args.out.resolve() / doc_name(world, seed)
    target.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONHASHSEED": str(pair["hash_seed"]), "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH")]))}
    command = [sys.executable, "-m", RUN_MODULE, "run", "--world", world, "--seed", str(seed), "--ticks", str(settings["ticks"]),
               "--metrics-module", METRICS_MODULE, "--sha", args.sha, "--harness-hash", "nightly-batch-hash-pair",
               "--run-id", f"nightly-batch-hash-{world}-s{seed}-{args.sha[:8]}", "--out", str(target), "--seeds", *map(str, settings["seeds"])]
    started = time.monotonic()
    done = subprocess.run(command, cwd=ROOT, env=env, timeout=HASH_TIMEOUT_S)
    cost = {"wall_seconds": round(time.monotonic() - started, 3)}  # replaces the child's own cost file, which has no wall time
    target.with_name(target.name + ".cost.json").write_text(json.dumps(cost), encoding="utf-8")
    return done.returncode


# ---------------------------------------------------------------- collect


def cell_of(docs: Path, world: str, seed: int, sha: str) -> Dict[str, Any]:
    """One cell from its harness document; anything short of an ok document of the asked-for commit is an ``error`` cell."""
    cell: Dict[str, Any] = {"world": world, "seed": seed}
    path = docs / f"{world}__s{seed}.json"
    cell["review_record"] = nightly_batch_record.status_of(docs, world, seed)
    summed = cell["review_record"].pop("activity", None)
    if not path.is_file():
        return {**cell, "error": "no document (the shard did not run this cell)"}
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("sha") != sha:
        return {**cell, "error": f"document of commit {doc.get('sha')}, asked for {sha}"}
    cost = path.with_name(path.name + ".cost.json")
    if cost.is_file():
        cell["wall_seconds"] = json.loads(cost.read_text(encoding="utf-8"))["wall_seconds"]
    if doc.get("status") != "ok" or len(doc.get("metrics") or []) != 1:
        return {**cell, "crashed": doc.get("reason") or "metric_error", "error": doc.get("error") or "no metrics"}
    cell.update(doc["metrics"][0])
    if summed and summed["last_tick"] >= cell.get("ticks", 0):  # a whole record that stops before the run's end is "not measured"
        cell["activity"] = summed
    return cell


def collect(docs: Path, worlds: Sequence[str], seeds: Sequence[int], sha: str, run_id: int, batch: bool) -> Dict[str, Any]:
    cells = [cell_of(docs, world, seed, sha) for world in worlds for seed in seeds]
    return {"schema": compare.SCHEMA, "sha": sha, "seeds": list(seeds), "run_id": run_id, "batch": batch, "alarm": False, "compared": False, "cells": cells}


def cmd_keep_records(args: argparse.Namespace) -> int:
    nightly_batch_record.keep(args.runs, args.world, parse_seeds(args.seeds, []), args.out, args.docs)
    return 0


def cmd_collect(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    summary = collect(args.docs, settings["worlds"], parse_seeds(args.seeds, settings["seeds"]), args.sha, args.run_id, args.batch == "true")
    pair = settings["hash_pair"]
    summary["hash_pair"] = cell_of(args.hash_docs, pair["world"], pair["seed"], args.sha)
    args.out.write_text(json.dumps(summary, sort_keys=True), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- references and report


def last_good(github: Any, cells: set, current: int) -> Optional[List[Dict[str, Any]]]:
    """The newest batch of the same cells, every one measured, that was compared and did not alarm."""
    for run_id in github.batch_run_ids():
        if run_id == current:
            continue
        summary = github.summary(run_id)
        if all_measured(summary) and same_cells(summary, cells) and summary.get("compared") and not summary.get("alarm"):
            return [summary]
    return None


def find_references(github: Any, cells: set, current: int, given: Sequence[int]) -> Tuple[Dict[str, list], List[str]]:
    """Reference sides by name, and what should be there and could not be read."""
    name = "the given runs" if given else "last good batch"
    try:
        side = [github.summary(run_id) for run_id in given] if given else last_good(github, cells, current)
    except LookupFailed as exc:
        return {}, [f"no reference ({name}): {exc}"]
    return ({name: side} if side else {}), []


def merge_range(repo: Path, old: str, new: str, scope: Tuple[str, ...]) -> List[Dict[str, Any]]:
    """The SimQ nightly's merge walk, imported on use: its module imports ``src``, which the plan and collect steps do not need."""
    from tools.rpg_measure.simq_nightly import merge_range as walk

    return walk(repo, old, new, scope)


def previous_watch(github: Any, current: int) -> Tuple[Optional[Mapping[str, Any]], List[str]]:
    """(the state of the newest earlier batch that holds one, what could not be read). Red batches count: the last good one stands still while batches
    are red. The state is None when none was found and something could not be read, so that this batch writes none and a later one finds the older one."""
    errors: List[str] = []
    try:
        run_ids = github.batch_run_ids()
    except (LookupFailed, OSError, ValueError) as exc:
        return None, [str(exc)]
    for run_id in run_ids:
        if run_id == current:
            continue
        try:
            state = github.summary(run_id).get("watch")
        except (LookupFailed, OSError, ValueError) as exc:
            errors.append(str(exc))
            continue
        if state is not None:
            return state, errors
    return (None if errors else {}), errors


def watch_section(github: Any, summary: Mapping[str, Any], references: Mapping[str, list], root: Path = ROOT) -> Tuple[List[str], Optional[Mapping[str, Any]]]:
    """The merges since the reference batch and their watch lines. Whatever cannot be read is said; it never changes the verdict. A None state is not
    written to the summary (``previous_watch``)."""
    previous, errors = previous_watch(github, summary["run_id"])
    notes = [f"- an earlier batch's watch lines not read: {nightly_batch_watch.safe(error)}" for error in errors[:3]]
    try:
        side = next(iter(references.values()), None)
        if side is None:
            notes.append("- no reference batch: merges not listed")
        merges = merge_range(root, side[0]["sha"], summary["sha"], nightly_batch_watch.SCOPE) if side else []
        basis = nightly_batch_watch.Basis(nightly_batch_watch.string_literals(root), side[0].get("cells") if side else None)
        section, state = nightly_batch_watch.evaluate(merges, github.pull_body, previous or {}, summary["cells"], basis)
        return section + notes + nightly_batch_watch.lost_event_lines(summary["cells"]), None if previous is None else state
    except Exception as exc:  # noqa: BLE001 - the list is information; the batch's verdict and summary must still be written
        return ["### Merged since the reference batch", f"- not read: {nightly_batch_watch.safe(f'{type(exc).__name__}: {exc}')}"] + notes, previous


def cmd_report(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    given = [int(part) for part in args.reference_run_ids.replace(",", " ").split()]
    github = Github(args.repo)
    references, problems = find_references(github, compare.cell_keys([summary]), summary["run_id"], given)
    result = compare.report([summary], references, problems, settings["known_losses"], settings["known_rule_breaks"])
    notes = []
    if "last good batch" in references:
        notes.append(f"Merges since the last good batch: https://github.com/{args.repo}/compare/{references['last good batch'][0]['sha']}...{summary['sha']}")
    section, watch = watch_section(github, summary, references)
    args.out_md.write_text(result["markdown"] + "\n".join(section) + "\n" + "".join(f"\n{note}\n" for note in notes), encoding="utf-8")
    summary.update(alarm=result["alarm"], compared=not problems, **({} if watch is None else {"watch": watch}))
    args.summary.write_text(json.dumps(summary, sort_keys=True), encoding="utf-8")
    return 1 if result["red"] else 0


def cmd_repeat(args: argparse.Namespace) -> int:
    differences = compare.repeat_differences(*(json.loads(p.read_text(encoding="utf-8")) for p in (args.first, args.second)))
    print("\n".join(differences) or "every cell equal")
    return 1 if differences else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, handler: Callable[[argparse.Namespace], int]) -> argparse.ArgumentParser:
        command = sub.add_parser(name)
        command.set_defaults(handler=handler)
        command.add_argument("--config", type=Path, default=CONFIG)
        return command

    plan = add("plan", cmd_plan)
    for flag in ("--event", "--ref-name", "--sha", "--repo"):
        plan.add_argument(flag, required=True)
    plan.add_argument("--seeds", default="")
    plan.add_argument("--batch", default="false")
    plan.add_argument("--reference-run-ids", default="")
    shard = add("shard-config", cmd_shard_config)
    shard.add_argument("--world", required=True)
    shard.add_argument("--seeds", required=True)
    shard.add_argument("--ticks", type=int)
    shard.add_argument("--out", type=Path, required=True)
    records = add("keep-records", cmd_keep_records)
    records.add_argument("--world", required=True)
    records.add_argument("--seeds", required=True)
    records.add_argument("--runs", type=Path, default=Path("data/runs"))
    records.add_argument("--out", type=Path, required=True)
    records.add_argument("--docs", type=Path, required=True)
    gather = add("collect", cmd_collect)
    gather.add_argument("--docs", type=Path, required=True)
    gather.add_argument("--hash-docs", type=Path, required=True)
    gather.add_argument("--sha", required=True)
    gather.add_argument("--seeds", default="")
    gather.add_argument("--run-id", type=int, required=True)
    gather.add_argument("--batch", default="false")
    gather.add_argument("--out", type=Path, required=True)
    hash_cell = add("hash-cell", cmd_hash_cell)
    hash_cell.add_argument("--sha", required=True)
    hash_cell.add_argument("--out", type=Path, required=True)
    report = add("report", cmd_report)
    report.add_argument("--summary", type=Path, required=True)
    report.add_argument("--repo", required=True)
    report.add_argument("--reference-run-ids", default="")
    report.add_argument("--out-md", type=Path, required=True)
    repeat = add("repeat", cmd_repeat)
    repeat.add_argument("first", type=Path)
    repeat.add_argument("second", type=Path)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
