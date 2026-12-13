"""Goal variety and cognition metrics in the daily rpg gate report: report only, posted when they change.

TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD. The gate's runs already write replay chunks under
`data/runs/<run_id>`; the harness deletes them unless `--keep-runs`. `shard` runs `tools.rpg_measure.cognition_metrics`
(called, never changed) on the lowest seed's replay. It is given no end state, so beliefs, known facts and the within-kind
spread read "not available". `diff` compares each world with a stored baseline and, with `--comment`, posts when the set
differs from the last posted one (from the baseline while nothing was posted). A world with no data is part of the set, so
it is posted once when it stops producing data and once when it comes back. Nothing is posted while any world has no baseline.

The posts live on a rolling issue of this tool's own (label `rpg-gate-cognition`), created on the first post and never closed
here: the gate's tracker is closed whenever the gate has nothing to track, which would drop a change.

It sets no band and never fails the job: every command exits 0.

    python -m tools.test_architecture.rpg_gate_cognition shard --config FILE --world W --out DIR
    python -m tools.test_architecture.rpg_gate_cognition diff --config FILE --metrics DIR [--comment --repo R --run-id N --sha S]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from tools.test_architecture.rpg_gate_baseline import load_config
from tools.test_architecture.rpg_gate_harness import RUNS_DIR
from tools.test_architecture.slow_regression_report import BOT_LOGIN, GhClient, TrackerError

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE_DIR = Path(__file__).with_name("rpg_gate_cognition_baseline")
METRICS_FILE = "cognition_metrics.json"
NO_DATA_FILE = "no_data.json"
MAX_CHANGES_PER_WORLD = 30
LABEL = "rpg-gate-cognition"
LABEL_DESCRIPTION = "rpg gate: goal variety changes (report only)"
TRACKER_MARKER = "<!-- rpg-gate-cognition-tracker -->"
TITLE = "rpg gate: goal variety and cognition changes on main"
DIGEST_RE = re.compile(r"<!-- rpg-gate-cognition-digest ([0-9a-f]{64}) -->")


def replay_problem(run_dir: Path) -> Optional[str]:
    """Why this run's replay cannot be measured, or None. A dropped event makes every number suspect."""
    try:
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        status, dropped = manifest["status"], manifest["metrics"]["dropped_events"]
    except (OSError, ValueError, KeyError, TypeError):
        return "no readable replay manifest"
    if status != "COMPLETED":
        return f"the replay's status is {status}"
    return f"the replay dropped {dropped} event(s)" if dropped else None


def measure_world(config_path: Path, world: str, out_dir: Path, root: Path = REPO_ROOT) -> Optional[str]:
    """Write the metrics of the world's lowest-seed run into ``out_dir/world``; return why not, when it cannot."""
    seed = min(load_config(config_path).seeds)
    runs = sorted((root / RUNS_DIR).glob(f"rpg-gate-{world}-s{seed}-*"))
    target = out_dir / world
    target.mkdir(parents=True, exist_ok=True)
    if len(runs) != 1:
        problem: Optional[str] = f"expected one kept run of seed {seed}, found {len(runs)}"
    else:
        problem = replay_problem(runs[0])
    if problem is None:
        done = subprocess.run(
            [sys.executable, "-m", "tools.rpg_measure.cognition_metrics", "--replay", str(runs[0]),
             "--out", str(target.resolve()), "--label", f"{world} seed {seed}"],
            cwd=REPO_ROOT, capture_output=True, text=True,
        )
        if done.returncode != 0:
            problem = f"cognition_metrics exit {done.returncode}: {done.stderr.strip()[-300:]}"
    if problem is not None:
        (target / NO_DATA_FILE).write_text(json.dumps({"reason": problem}) + "\n", encoding="utf-8")
    return problem


def leaves(value: Any, prefix: str = "") -> Dict[str, Any]:
    """``dotted.key -> scalar`` for every leaf of a metrics mapping."""
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        return {prefix: value}
    out: Dict[str, Any] = {}
    for key, child in items:
        out.update(leaves(child, f"{prefix}.{key}" if prefix else str(key)))
    return out


def read_metrics(folder: Path, worlds: Sequence[str], flat: bool = False) -> Dict[str, Optional[dict]]:
    """World -> metrics, or None. ``flat`` reads the baseline layout ``<world>.json``."""
    out: Dict[str, Optional[dict]] = {}
    for world in worlds:
        path = folder / f"{world}.json" if flat else folder / world / METRICS_FILE
        out[world] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    return out


def digest(metrics: Dict[str, Optional[dict]]) -> str:
    return hashlib.sha256(json.dumps(metrics, sort_keys=True).encode()).hexdigest()


def change_lines(current: dict, baseline: dict) -> List[str]:
    was, now = leaves(baseline), leaves(current)
    changed = sorted(key for key in set(was) | set(now) if was.get(key, "absent") != now.get(key, "absent"))
    lines = [f"- `{key}`: {was.get(key, 'absent')} -> {now.get(key, 'absent')}" for key in changed[:MAX_CHANGES_PER_WORLD]]
    if len(changed) > MAX_CHANGES_PER_WORLD:
        lines.append(f"- and {len(changed) - MAX_CHANGES_PER_WORLD} more (the run's artifact holds every number)")
    return lines


def render(current: Dict[str, Optional[dict]], baseline: Dict[str, Optional[dict]], reasons: Dict[str, str]) -> str:
    lines = ["### Goal variety and cognition (report only, lowest seed, against the stored baseline)"]
    for world, metrics in current.items():
        lines.append("")
        if metrics is None:
            lines.append(f"**{world}**: no data ({reasons.get(world, 'no metrics file')})")
        elif baseline[world] is None:
            lines.append(f"**{world}**: no stored baseline")
        else:
            changes = change_lines(metrics, baseline[world])
            lines.append(f"**{world}**: {'same as the baseline' if not changes else 'differs'}")
            lines += changes
    return "\n".join(lines) + "\n"


def post_decision(current: Dict[str, Optional[dict]], baseline: Dict[str, Optional[dict]], posted: Sequence[str]) -> bool:
    """True when the set differs from the last posted one in ``posted`` texts, or from the baseline while none was posted.
    A world with no data is ``None`` in the set."""
    if any(v is None for v in baseline.values()):
        return False  # nothing to compare a world with
    digests = [m.group(1) for text in posted for m in DIGEST_RE.finditer(text)]
    return digest(current) != (digests[-1] if digests else digest(baseline))


def select_issue(issues: Sequence[dict]) -> Optional[dict]:
    marked = [i for i in issues if i.get("user_login") == BOT_LOGIN and LABEL in (i.get("labels") or []) and TRACKER_MARKER in (i.get("body") or "")]
    if len(marked) > 1:
        raise TrackerError("more than one open goal variety issue carries the marker: " + ", ".join(f"#{i['number']}" for i in marked))
    return marked[0] if marked else None


def post(client, text: str, current: Dict[str, Optional[dict]], baseline: Dict[str, Optional[dict]],
         run_id: str, sha: str) -> str:
    """The first post is the new issue's body; each later one is a comment. The digests in them are the posting history."""
    issue = select_issue(client.list_issues())
    history = [issue["body"], *client.list_comment_bodies(issue["number"])] if issue else []
    if not post_decision(current, baseline, history):
        return "nothing new to post"
    entry = f"<!-- rpg-gate-cognition-digest {digest(current)} -->\n{text}\nRun {run_id}, head `{sha}`."
    if issue is None:
        client.create_issue(TITLE, f"{TRACKER_MARKER}\n{entry}")
        return "created the goal variety issue with the changed numbers"
    client.comment(issue["number"], entry)
    return "posted the changed numbers"


def main(argv: Optional[Sequence[str]] = None, client_factory=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    shard = sub.add_parser("shard")
    shard.add_argument("--world", required=True)
    shard.add_argument("--out", type=Path, required=True)
    diff = sub.add_parser("diff")
    diff.add_argument("--metrics", type=Path, required=True)
    diff.add_argument("--baseline", type=Path, default=BASELINE_DIR)
    diff.add_argument("--comment", action="store_true")
    for name in ("--repo", "--run-id", "--sha"):
        diff.add_argument(name, default="")
    for each in (shard, diff):
        each.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.cmd == "shard":
            problem = measure_world(args.config, args.world, args.out)
            print(f"rpg_gate_cognition: {args.world}: {problem or 'measured'}")
            return 0
        worlds = load_config(args.config).worlds
        current = read_metrics(args.metrics, worlds)
        baseline = read_metrics(args.baseline, worlds, flat=True)
        reasons = {w: json.loads((args.metrics / w / NO_DATA_FILE).read_text(encoding="utf-8"))["reason"]
                   for w in worlds if (args.metrics / w / NO_DATA_FILE).is_file()}
        text = render(current, baseline, reasons)
        print(text)
        if args.comment:
            client = (client_factory or (lambda repo: GhClient(repo, LABEL, LABEL_DESCRIPTION)))(args.repo)
            print(post(client, text, current, baseline, args.run_id, args.sha), file=sys.stderr)
    except Exception as exc:  # noqa: BLE001 - report only: a broken metric or a GitHub error is a warning, never a red job
        print(f"::warning title=rpg_gate_cognition::{type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
