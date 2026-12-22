"""The nightly batch's steps on GitHub: plan, shard configs, one summary from the shard documents, the reference lookup and the report.

``.github/workflows/nightly-batch.yml`` calls the subcommands; the rules are in ``nightly_batch_compare``. Every upload of a run's summary is named
``nightly-batch-summary`` for a batch (a scheduled run of main, or a dispatch accepted as one) and ``nightly-batch-other`` otherwise, so a repeat
or a search run is never picked up as the last good batch.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import yaml

from tools.test_architecture import nightly_batch_compare as compare

CONFIG = Path("tools/test_architecture/nightly_batch/config.yaml")
BATCH_ARTIFACT = "nightly-batch-summary"
OTHER_ARTIFACT = "nightly-batch-other"
SUMMARY_FILE = "summary.json"
SIM_PATHS = ("src", "data", "config")


class LookupFailed(RuntimeError):
    """A run or artifact that should be readable is not."""


class Github:
    """The two ``gh`` calls the lookup needs; tests replace this object."""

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


def load_settings(path: Path = CONFIG) -> Dict[str, Any]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    data["cleared_run_ids"] = {int(k): int(v) for k, v in (data.get("cleared_run_ids") or {}).items()}
    data["baseline_run_ids"] = [int(v) for v in data.get("baseline_run_ids") or []]
    data["ruled_person_pairs"] = {str(k): "" if v is None else str(v) for k, v in (data.get("ruled_person_pairs") or {}).items()}
    unsigned = sorted(pair for pair, comment in data["ruled_person_pairs"].items() if not comment.isdigit())
    if unsigned:
        raise ValueError(f"ruled_person_pairs without the id of the comment that ruled them: {unsigned}")
    return data


def parse_seeds(text: str, default: Sequence[int]) -> List[int]:
    seeds = [int(part) for part in text.replace(",", " ").split()] or list(default)
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"duplicate seed in {seeds}")
    return seeds


def all_measured(summary: Mapping[str, Any]) -> bool:
    return bool(summary["cells"]) and not any("error" in cell for cell in summary["cells"])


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
    """Two seed halves per world (the harness has no seed filter); an empty half is left out."""
    middle = (len(seeds) + 1) // 2
    return [{"world": world, "half": half, "seeds": " ".join(map(str, part))}
            for world in worlds for half, part in enumerate((seeds[:middle], seeds[middle:])) if part]


def _git_ok(*args: str) -> bool:
    return subprocess.run(["git", *args], capture_output=True).returncode == 0


def last_batch_sha(github: Any) -> Optional[str]:
    """The commit of the newest batch of main with every cell measured, alarmed or not."""
    for run_id in github.batch_run_ids():
        summary = github.summary(run_id)
        if all_measured(summary):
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
            previous = last_batch_sha(Github(args.repo))
            skip = previous is not None and _git_ok("diff", "--quiet", previous, args.sha, "--", *SIM_PATHS)
        except LookupFailed as exc:
            print(f"::warning::skip rule not applied, the batch runs: {exc}")
    print(f"sha={args.sha}")
    print(f"seeds={' '.join(map(str, seeds))}")
    print(f"batch={str(batch).lower()}")
    print(f"skip={str(skip).lower()}")
    print(f"matrix={json.dumps({'include': shard_matrix(settings['worlds'], seeds)})}")
    return 0


def cmd_shard_config(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    shard = {"worlds": [args.world], "seeds": parse_seeds(args.seeds, []), "ticks": args.ticks or settings["ticks"], "stale_after_days": settings["stale_after_days"]}
    args.out.write_text(yaml.safe_dump(shard), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- collect


def cell_of(docs: Path, world: str, seed: int, sha: str) -> Dict[str, Any]:
    """One cell from its harness document; anything short of an ok document of the asked-for commit is an ``error`` cell."""
    cell: Dict[str, Any] = {"world": world, "seed": seed}
    path = docs / f"{world}__s{seed}.json"
    if not path.is_file():
        return {**cell, "error": "no document (the shard did not run this cell)"}
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("sha") != sha:
        return {**cell, "error": f"document of commit {doc.get('sha')}, asked for {sha}"}
    if doc.get("status") != "ok" or len(doc.get("metrics") or []) != 1:
        return {**cell, "error": f"{doc.get('reason', 'no data')}: {doc.get('error', 'no metrics')}"}
    return {**cell, **doc["metrics"][0]}


def collect(docs: Path, worlds: Sequence[str], seeds: Sequence[int], sha: str, run_id: int, batch: bool) -> Dict[str, Any]:
    cells = [cell_of(docs, world, seed, sha) for world in worlds for seed in seeds]
    return {"schema": compare.SCHEMA, "sha": sha, "seeds": list(seeds), "run_id": run_id, "batch": batch, "alarm": False, "compared": False, "cells": cells}


def cmd_collect(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    summary = collect(args.docs, settings["worlds"], parse_seeds(args.seeds, settings["seeds"]), args.sha, args.run_id, args.batch == "true")
    args.out.write_text(json.dumps(summary, sort_keys=True), encoding="utf-8")
    return 0


# ---------------------------------------------------------------- references and report


def last_good(github: Any, cleared: Mapping[int, int], current: int) -> Optional[List[Dict[str, Any]]]:
    """The newest batch with every cell measured that was compared and did not alarm, or whose alarm was cleared (then with its fresh-seed run)."""
    for run_id in github.batch_run_ids():
        if run_id == current:
            continue
        summary = github.summary(run_id)
        if not all_measured(summary) or not summary.get("compared"):
            continue
        if run_id in cleared:
            return [summary, github.summary(cleared[run_id])]
        if not summary.get("alarm"):
            return [summary]
    return None


def find_references(github: Any, settings: Mapping[str, Any], current: int, given: Sequence[int]) -> Tuple[Dict[str, list], List[str]]:
    """Reference sides by name, and what should be there and could not be read."""
    wanted: Dict[str, Callable[[], Optional[list]]] = {}
    if given:
        wanted["the given runs"] = lambda: [github.summary(run_id) for run_id in given]
    else:
        wanted["last good batch"] = lambda: last_good(github, settings["cleared_run_ids"], current)
        if settings["baseline_run_ids"]:
            wanted["baseline"] = lambda: [github.summary(run_id) for run_id in settings["baseline_run_ids"]]
    found: Dict[str, list] = {}
    problems: List[str] = []
    for name, load in wanted.items():
        try:
            side = load()
        except LookupFailed as exc:
            problems.append(f"no reference ({name}): {exc}")
            continue
        if side:
            found[name] = side
    return found, problems


def cmd_report(args: argparse.Namespace) -> int:
    settings = load_settings(args.config)
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    given = [int(part) for part in args.reference_run_ids.replace(",", " ").split()]
    references, problems = find_references(Github(args.repo), settings, summary["run_id"], given)
    result = compare.report([summary], references, problems, settings.get("trial_text_figures", ""),
                            settings["ruled_person_pairs"])
    notes = []
    if not given and "last good batch" not in references and not problems:
        notes.append("No earlier good batch of main was found.")
    if not given and not settings["baseline_run_ids"]:
        notes.append("No baseline is set yet (baseline_run_ids in the config).")
    args.out_md.write_text(result["markdown"] + "".join(f"\n{note}\n" for note in notes), encoding="utf-8")
    summary.update(alarm=result["alarm"], compared=not problems)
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
    gather = add("collect", cmd_collect)
    gather.add_argument("--docs", type=Path, required=True)
    gather.add_argument("--sha", required=True)
    gather.add_argument("--seeds", default="")
    gather.add_argument("--run-id", type=int, required=True)
    gather.add_argument("--batch", default="false")
    gather.add_argument("--out", type=Path, required=True)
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
