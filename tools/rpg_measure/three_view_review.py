"""Three-view review of any saved replay: travel map, action timeline, decision ledger, goal-switch diagram, run survey.

    python -m tools.rpg_measure.three_view_review --replay <dir> --out <dir> (--bodies 12,20,30 | --auto N)
        [--state <canonical.json.gz>] [--decision-trace <decision_trace.jsonl>] [--label <name>]

TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY. Read-only; standard library only (nothing from ``src``).
Writes ``three_lives.html`` (map + timelines), ``ledger_<id>.html`` per body and ``survey.html`` into ``--out``.
Without ``--state`` the pages carry no regions or buildings and name no kind a replay does not itself hold; the page says so.
Output has no timestamps and no absolute paths: the same input gives the same bytes.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from tools.rpg_measure.replay_reader import ReplayError, collect_lives, busiest, kinds_from_state, load_decision_trace, load_state
from tools.rpg_measure.run_survey import render_survey, survey
from tools.rpg_measure.three_view_render import Names, render_ledger, render_three_lives


def _ids(text: str) -> List[int]:
    try:
        return sorted({int(x) for x in text.split(",") if x.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"--bodies wants comma-separated integers: {text!r}") from exc


def run(replay: Path, out: Path, bodies: Sequence[int], auto: int, state_path: Optional[Path], trace_path: Optional[Path], label: Optional[str]) -> List[Path]:
    state = load_state(state_path) if state_path else None
    if trace_path is None and (replay / "decision_trace.jsonl").is_file():
        trace_path = replay / "decision_trace.jsonl"
    trace = load_decision_trace(trace_path) if trace_path else None
    label = label or replay.name
    sv = survey(replay)
    ids = list(bodies) or busiest(sv["per_body"], auto)
    if not ids:
        raise ReplayError("no bodies to review: the replay has no entity updates")
    absent = [i for i in ids if i not in sv["per_body"]]
    lives, facts = collect_lives(replay, ids)
    kinds: Dict[int, str] = dict(facts.spawned_kinds)
    kinds.update(kinds_from_state(state))
    names = Names(kinds, have_state=state is not None)
    notes: List[str] = []
    if state is None:
        notes.append("No --state: regions and buildings are not drawn, the map is framed on the paths, and body kinds are shown only when the replay itself names them.")
    if trace is None:
        notes.append("No decision trace: rejected alternatives and their scores are not shown.")
    for i in absent:
        notes.append(f"Body {i} has no update in this replay.")
    last = facts.last_tick or 0
    ordered = [lives[i] for i in ids]
    out.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []

    def put(name: str, text: str) -> None:
        p = out / name
        p.write_text(text, encoding="utf-8")
        written.append(p)

    put("three_lives.html", render_three_lives(ordered, state, names, last, label, notes))
    for life in ordered:
        put(f"ledger_{life.id}.html", render_ledger(life, state, names, last, label, notes, (trace or {}).get(life.id), have_trace=trace is not None))
    put("survey.html", render_survey(sv, label, names=names))
    return written


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--replay", required=True, type=Path, help="directory of chunk_NNNN.json files")
    ap.add_argument("--out", required=True, type=Path, help="directory for the HTML pages (created)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--bodies", type=_ids, help="comma-separated body ids")
    g.add_argument("--auto", type=int, metavar="N", help="the N busiest bodies by update count (ties: lower id first)")
    ap.add_argument("--state", type=Path, help="the run's canonical state (<name>.canonical.json.gz) for regions, buildings and kinds")
    ap.add_argument("--decision-trace", type=Path, help="decision_trace.jsonl (default: <replay>/decision_trace.jsonl when it exists)")
    ap.add_argument("--label", help="name shown in the page titles (default: the replay directory name)")
    a = ap.parse_args(argv)
    try:
        for p in run(a.replay, a.out, a.bodies or [], a.auto or 0, a.state, a.decision_trace, a.label):
            print(p.name)
    except ReplayError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
