"""STOP gates around ``simq_reanchor`` for the Brief A re-anchor (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT; owner YES #1045 7441616415).

The owner's yes covers exactly three rows at exactly these values. This tool decides nothing else: it stops the route when the measurement is not what was approved.

Modes (stdlib only)::

    reanchor_brief_a_check.py exclude --fixture F --out exclude.tsv
        every pillar of the two keys except the three approved rows, one ``run_key<TAB>pillar`` per line
    reanchor_brief_a_check.py kept --rows rows.jsonl --keep-dir <keep>/engine_runs --tree <tree>
        positive control of the delete-to-move wrap: the keep dir holds exactly the run ids rows.jsonl names (2 per key) and the tree's data/runs none of them
    reanchor_brief_a_check.py pre --rows rows.jsonl --fixture F [--r1 <R1 out dir>]
        before simq_reanchor: the fixture still holds the three committed values; each key has two rows, both recorded audit_mode and signals_zeroed True, exit 0,
        identical on every pillar and overall; the three measured values equal the approved ones exactly (and, with --r1, R1's main runs equal them too)
    reanchor_brief_a_check.py post --fixture F --new new.json --table table.tsv --exclude exclude.tsv
        after simq_reanchor: the new fixture differs from the committed one in exactly the three rows, at the approved values; every other byte of the JSON is equal;
        the table has exactly three non-excluded rows (the three approved ones). The table's ``moved`` column is NOT the count: an excluded pillar that misses its
        anchor is ``moved`` True and stays at the committed anchor, and GF123 NARRATIVE (inside its tolerance) is written with ``moved`` False. Those excluded-and-outside
        rows are listed in the OK line

Each mode prints ``REANCHOR CHECK <mode> OK`` (exit 0) or ``REANCHOR STOP <mode>: <reasons>`` (exit 1).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from typing import Any

FE42, GF123 = "frontier_extended_seed42_200t", "generated_frontier_3_42_seed123_200t"
KEYS = (FE42, GF123)
COMMITTED = {(FE42, "NARRATIVE"): ("S", 2.2777777777777777), (GF123, "COMBAT"): ("B", 0.3402061855670103), (GF123, "NARRATIVE"): ("A", 1.7035175879396984)}
APPROVED = {(FE42, "NARRATIVE"): ("A", 1.4314720812182742), (GF123, "COMBAT"): ("B", 0.20707070707070707), (GF123, "NARRATIVE"): ("A", 1.865)}
R1_ARMS = {FE42: "FE42_main", GF123: "GF123_main"}  # R1's sealed arms <test>_main1 and <test>_main2 (corpus_tally.json)


def load_json(path: str) -> Any:
    """The parsed JSON at ``path``."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def exclusions(fixture: dict) -> list[tuple[str, str]]:
    """Every (run_key, pillar) of the two keys except the three approved rows, in fixture order."""
    return [(key, pillar) for key in KEYS for pillar in fixture[key] if (key, pillar) not in APPROVED]


def committed_problems(fixture: dict) -> list[str]:
    """The three rows must still hold the committed values the owner ask was made against."""
    out = []
    for (key, pillar), (grade, score) in COMMITTED.items():
        anchor = fixture.get(key, {}).get(pillar, {})
        if (anchor.get("grade"), anchor.get("score")) != (grade, score):
            out.append(f"fixture {key} {pillar} is {anchor}, not the committed {grade} {score!r} the ask was made against")
    return out


def rows_by_key(path: str) -> dict[str, dict[int, dict]]:
    """``rows.jsonl`` as {key: {rep: row}}."""
    by_key: dict[str, dict[int, dict]] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                by_key.setdefault(row["key"], {})[row["rep"]] = row
    return by_key


def pair_problems(key: str, runs: dict[int, dict]) -> list[str]:
    """Two complete runs, both recorded audit_mode and signals_zeroed True, identical on every pillar and overall."""
    if sorted(runs) != [1, 2]:
        return [f"{key}: runs {sorted(runs)}, expected reps [1, 2]"]
    out = []
    for rep, row in sorted(runs.items()):
        if row.get("exit") != 0 or not row.get("pillars"):
            out.append(f"{key} run {rep}: exit {row.get('exit')}, no report")
        if row.get("audit_mode") is not True or row.get("signals_zeroed") is not True:
            out.append(f"{key} run {rep}: audit_mode={row.get('audit_mode')!r} signals_zeroed={row.get('signals_zeroed')!r} (both must be recorded True)")
    if runs[1].get("pillars") != runs[2].get("pillars") or runs[1].get("overall") != runs[2].get("overall"):
        differing = sorted(p for p in runs[1].get("pillars", {}) if runs[1]["pillars"][p] != runs[2].get("pillars", {}).get(p))
        out.append(f"{key}: the pair is NOT identical (pillars {differing or 'overall'}): a determinism finding, not an anchor")
    return out


def value_problems(rows: dict[str, dict[int, dict]]) -> list[str]:
    """The three measured values (grade and normalized score, exact) equal the approved ones."""
    out = []
    for (key, pillar), (grade, score) in APPROVED.items():
        got = rows.get(key, {}).get(1, {}).get("pillars", {}).get(pillar, {})
        if (got.get("grade"), got.get("norm")) != (grade, score):
            out.append(f"{key} {pillar} measured {got.get('grade')} {got.get('norm')!r}, approved {grade} {score!r}: a fresh owner ask, not this one")
    return out


def r1_problems(r1_out: str) -> list[str]:
    """R1's sealed main runs (both) equal the approved values (read only)."""
    out = []
    for (key, pillar), (grade, score) in APPROVED.items():
        for rep in (1, 2):
            doc = load_json(os.path.join(r1_out, f"{R1_ARMS[key]}{rep}", "corpus_tally.json"))
            got = doc["reports"][0]["pillars"][pillar]
            if (got["grade"], got["normalized_score"]) != (grade, score):
                out.append(f"R1 {R1_ARMS[key]}{rep} {pillar} is {got['grade']} {got['normalized_score']!r}, approved {grade} {score!r}")
    return out


def kept_problems(args: argparse.Namespace) -> list[str]:
    """Positive control of the delete-to-move wrap: keep/engine_runs holds exactly the run ids named in rows.jsonl (2 per key) and the tree's data/runs none of them."""
    rows = rows_by_key(args.rows)
    named = sorted(row.get("run_id") or "<none>" for runs in rows.values() for row in runs.values())
    problems = [] if len(named) == 2 * len(KEYS) and len(set(named)) == len(named) and "<none>" not in named else [f"rows name run ids {named}, expected {2 * len(KEYS)} distinct"]
    kept = sorted(os.listdir(args.keep_dir)) if os.path.isdir(args.keep_dir) else []
    if kept != named:
        problems.append(f"{args.keep_dir} holds {kept}, rows name {named}: the wrap did not catch every delete")
    runs = os.path.join(args.tree, "data", "runs")
    left = sorted(set(os.listdir(runs)) & set(named)) if os.path.isdir(runs) else []
    if left:
        problems.append(f"the tree's data/runs still holds {left}")
    return problems


def pre(args: argparse.Namespace) -> list[str]:
    """Everything checked before simq_reanchor runs."""
    fixture = load_json(args.fixture)
    rows = rows_by_key(args.rows)
    problems = committed_problems(fixture)
    for key in KEYS:
        problems += pair_problems(key, rows.get(key, {}))
    problems += [f"rows for a key outside this ask: {k}" for k in sorted(rows) if k not in KEYS]
    if not problems:
        problems += value_problems(rows)
    if args.r1:
        problems += r1_problems(args.r1)
    return problems


def fixture_problems(old: dict, new: dict) -> list[str]:
    """The new fixture differs from the committed one in exactly the three approved rows, at the approved values."""
    problems = [] if list(old) == list(new) else ["the new fixture's keys or key order differ from the committed one"]
    for key in old:
        if key not in KEYS:
            problems += [] if new.get(key) == old[key] else [f"{key} changed, and it is not one of the two named keys"]
            continue
        if list(old[key]) != list(new.get(key, {})):
            problems.append(f"{key}: pillars or pillar order differ")
        for pillar, anchor in old[key].items():
            got = new.get(key, {}).get(pillar)
            want = {"grade": APPROVED[(key, pillar)][0], "score": APPROVED[(key, pillar)][1]} if (key, pillar) in APPROVED else anchor
            if got != want:
                problems.append(f"{key} {pillar} written as {got}, approved {want['grade']} {want['score']!r}" if (key, pillar) in APPROVED
                                else f"{key} {pillar} changed ({anchor} -> {got}), and it is not an approved row")
    return problems


def post(args: argparse.Namespace) -> list[str]:
    """Everything checked after simq_reanchor wrote the new fixture and the table (both in the out dir only)."""
    old = load_json(args.fixture)
    problems = fixture_problems(old, load_json(args.new))
    with open(args.exclude, encoding="utf-8") as fh:
        excluded = {tuple(line.rstrip("\n").split("\t")[:2]) for line in fh if line.strip() and not line.startswith("#")}
    if excluded != set(exclusions(old)):
        problems.append("the exclusion list is not every other pillar of the two keys")
    with open(args.table, encoding="utf-8", newline="") as fh:
        table = list(csv.DictReader(fh, delimiter="\t"))
    kept = sorted((r["run_key"], r["pillar"]) for r in table if r["excluded"] != "True")
    if kept != sorted(APPROVED):
        problems.append(f"the table's non-excluded rows are {kept}, not the three approved rows")
    args.held = [f"{r['run_key'].split('_seed')[0]}/{r['pillar']}" for r in table if r["excluded"] == "True" and r["moved"] == "True"]
    return problems


def main(argv: list[str]) -> int:
    """CLI: exclude | pre | post; exit 1 on a STOP."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    ex = sub.add_parser("exclude")
    ex.add_argument("--fixture", required=True)
    ex.add_argument("--out", required=True)
    kp = sub.add_parser("kept")
    for name in ("--rows", "--keep-dir", "--tree"):
        kp.add_argument(name, required=True)
    pr = sub.add_parser("pre")
    pr.add_argument("--rows", required=True)
    pr.add_argument("--fixture", required=True)
    pr.add_argument("--r1")
    po = sub.add_parser("post")
    for name in ("--fixture", "--new", "--table", "--exclude"):
        po.add_argument(name, required=True)
    args = parser.parse_args(argv)
    if args.mode == "exclude":
        fixture = load_json(args.fixture)
        problems = committed_problems(fixture)
        if not problems:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write("# every pillar of the two keys except the three approved rows (#1045 7441616415)\n")
                fh.writelines(f"{key}\t{pillar}\n" for key, pillar in exclusions(fixture))
    else:
        problems = {"kept": kept_problems, "pre": pre, "post": post}[args.mode](args)
    if problems:
        print(f"REANCHOR STOP {args.mode}: " + "; ".join(problems))
        return 1
    held = getattr(args, "held", None)
    print(f"REANCHOR CHECK {args.mode} OK" + (f" (excluded, kept at the committed anchor though outside it: {', '.join(held)})" if held else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
