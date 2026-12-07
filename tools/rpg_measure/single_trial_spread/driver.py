"""The spread run: negative control, captured-copy scan, positive control, then every (key, k) in its own process, one at a time.

Run from anywhere with ``--tree`` set to the scratch tree (the db574c48b archive). The runs' ``data/runs/<id>`` folders stay in ``<tree>/data/runs`` (never deleted here; the ids
are listed in ``run_ids.txt``). Stages: ``controls`` (compile only, no simulation), ``positive`` (the two-run positive control), ``runs`` (everything else), ``all``.

Output in ``--out``: ``controls.json``, ``rows.jsonl`` (one row per (key, k): the ``simq_audit_rows`` row + ``k`` + ``end_state_hash``), ``run_ids.txt``, ``<key>__k<k>/`` per run.
A (key, k) already in rows.jsonl with exit 0 is skipped, so an interrupted run resumes.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT))

import canon  # noqa: E402
import keys as keyset  # noqa: E402
import perturb  # noqa: E402


class ControlFailed(AssertionError):
    """A control did not hold; nothing may run."""


def negative_control(anchor: int, make_state: Callable[[int], Any], ks: Sequence[int] = keyset.KS) -> Dict[str, Any]:
    """``make_state(k)`` returns the perturbed state for offset ``k``. Holds when ``seed == anchor + k`` for every k and BOTH hashes are one value across all k: the engine's own
    (``fingerprint()["state_hash"]`` with the seed normalised to the anchor, the primary) and ``canon.state_hash`` (seed excluded). ``coverage`` (leaf and opaque-leaf counts of the
    canon dump) is reported, never a stop."""
    engine: Dict[int, str] = {}
    dump: Dict[int, str] = {}
    cover = None
    for k in ks:
        state = make_state(k)
        if state.seed != anchor + k:
            raise ControlFailed(f"k={k}: seed is {state.seed}, expected {anchor + k}")
        engine[k] = canon.engine_hash(state, anchor)
        dump[k] = canon.state_hash(state)
        cover = cover or canon.coverage(state)
    for name, hashes in (("engine fingerprint", engine), ("canon dump", dump)):
        if len(set(hashes.values())) != 1:
            raise ControlFailed(f"the {name} of the seed-excluded state differs across k: {hashes}")
    return {"fingerprint_hash": next(iter(engine.values())), "hash": next(iter(dump.values())), "coverage": cover, "ks": list(ks)}


def controls_for_key(key: str) -> Dict[str, Any]:
    """Compile once per k at the anchor seed (in this process), run the negative control and the captured-copy scan. Needs cwd = the tree."""
    from tools.calibrate_simq import _load_world_state  # noqa: PLC0415

    profile, anchor, ticks, world = keyset.resolve(key)
    keyset.assert_not_campaign(profile)
    compiled_by_k: Dict[int, Any] = {}

    def make_state(k: int) -> Any:
        state, _report = _load_world_state(world, anchor)
        if state is None:
            raise ControlFailed(f"{key}: world {world!r} did not compile at anchor seed {anchor}")
        compiled_by_k[k] = state
        return perturb.perturbed_state(state, anchor, k)

    result = negative_control(anchor, make_state)
    copies = canon.seed_copies(compiled_by_k[keyset.KS[0]], anchor)
    return {"key": key, "world": world, "profile": profile, "anchor": anchor, "ticks": ticks, "neg_control_fingerprint_hash": result["fingerprint_hash"], "neg_control_hash": result["hash"], "coverage": result["coverage"], "seed_copy_paths": copies}


def run_controls(out: Path) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for key in keyset.KEYS:
        results[key] = controls_for_key(key)
        print(f"[controls] {key}: neg-control ok fingerprint={results[key]['neg_control_fingerprint_hash'][:12]} dump={results[key]['neg_control_hash'][:12]} leaves={results[key]['coverage']['leaves']} opaque={results[key]['coverage']['opaque']} {results[key]['coverage']['opaque_types']} seed-copy paths={len(results[key]['seed_copy_paths'])}", flush=True)
    (out / "controls.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    return results


def run_id_of(stdout: str) -> Optional[str]:
    from tools.test_architecture.simq_audit_rows import run_id_from_stdout  # noqa: PLC0415

    return run_id_from_stdout(stdout)


def run_cell(tree: Path, out: Path, key: str, k: int, tag: str = "") -> Dict[str, Any]:
    """One (key, k) in its own process; returns its row. ``tag`` (e.g. ``_repeat``) names a separate output folder."""
    from tools.test_architecture.simq_audit_rows import build_row  # noqa: PLC0415
    from tools.test_architecture.simq_run_record import read_run_determinism  # noqa: PLC0415

    run_out = out / f"{key}__k{k}{tag}"
    run_out.mkdir(parents=True, exist_ok=True)
    started = time.time()
    proc = subprocess.run([sys.executable, "-B", str(KIT / "run_one.py"), "--key", key, "--k", str(k), "--out", str(run_out)], cwd=tree, capture_output=True, text=True)
    (run_out / "stdout.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    run_id = run_id_of(proc.stdout)
    determinism = read_run_determinism(tree / "data" / "runs" / run_id) if run_id else {"audit_mode": None, "signals_zeroed": None}
    report_path = run_out / "quality_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if proc.returncode == 0 and report_path.exists() else None
    row = build_row(key, k, proc.returncode, time.time() - started, run_id, determinism, report)
    end = run_out / "end_state.json"
    end_record = json.loads(end.read_text(encoding="utf-8")) if end.exists() else {}
    row["k"] = k
    row["end_state_hash"] = end_record.get("end_state_hash")
    row["fingerprint_hash"] = end_record.get("fingerprint_hash")
    row["coverage"] = end_record.get("coverage")
    return row


def load_rows(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def append_row(out: Path, row: Dict[str, Any]) -> None:
    with (out / "rows.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")
    with (out / "run_ids.txt").open("a", encoding="utf-8") as handle:
        handle.write(f"{row['key']}\tk={row['k']}\t{row['run_id']}\n")


def done_cells(rows: Sequence[Dict[str, Any]]) -> set:
    return {(r["key"], r["k"]) for r in rows if r["exit"] == 0}


def positive_control(tree: Path, out: Path) -> bool:
    """The first run step, three processes of FLW s42 200t: k=1, k=2, and k=1 again (the repeat; its row goes to ``repeat_rows.jsonl``, never rows.jsonl, so K stays 8).

    STOP (False) unless (1) the repeat equals k=1 on both hashes (else "hash not reproducible"), then (2) k=1 and k=2 differ on the fingerprint hash (else "runtime seed not reaching
    the trajectory"). A finished cell is not run again."""
    key = keyset.POSITIVE_CONTROL_KEY
    rows = load_rows(out / "rows.jsonl")
    cells: Dict[int, Dict[str, Any]] = {}
    for k in keyset.POSITIVE_CONTROL_KS:
        row = next((r for r in rows if r["key"] == key and r["k"] == k and r["exit"] == 0), None)
        if row is None:
            row = run_cell(tree, out, key, k)
            append_row(out, row)
            print(f"[positive] {key} k={k} exit={row['exit']} run_id={row['run_id']} fingerprint={row['fingerprint_hash']} dump={row['end_state_hash']}", flush=True)
        cells[k] = row
    repeat_path = out / "repeat_rows.jsonl"
    repeats = load_rows(repeat_path)
    repeat = next((r for r in repeats if r["exit"] == 0), None)
    if repeat is None:
        repeat = run_cell(tree, out, key, keyset.POSITIVE_CONTROL_KS[0], tag="_repeat")
        with repeat_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(repeat) + "\n")
        with (out / "run_ids.txt").open("a", encoding="utf-8") as handle:
            handle.write(f"{key}\tk={repeat['k']} (repeat)\t{repeat['run_id']}\n")
        print(f"[positive] {key} k={repeat['k']} REPEAT exit={repeat['exit']} run_id={repeat['run_id']}", flush=True)
    first, second = cells[keyset.POSITIVE_CONTROL_KS[0]], cells[keyset.POSITIVE_CONTROL_KS[1]]
    hashes = (first.get("fingerprint_hash"), first.get("end_state_hash"), repeat.get("fingerprint_hash"), repeat.get("end_state_hash"), second.get("fingerprint_hash"))
    if None in hashes or hashes[0] != hashes[2] or hashes[1] != hashes[3]:
        print(f"[positive] STOP: hash not reproducible (k=1 vs its repeat, or a hash missing): {hashes}; nothing more runs", flush=True)
        return False
    if hashes[0] == hashes[4]:
        print(f"[positive] STOP: runtime seed not reaching the trajectory (k=1 and k=2 have the same fingerprint {hashes[0]}); nothing more runs", flush=True)
        return False
    print("[positive] ok: the repeat reproduces k=1 on both hashes, and k=1 and k=2 differ", flush=True)
    return True


def run_all_cells(tree: Path, out: Path) -> int:
    failures = 0
    for key in keyset.KEYS:
        for k in keyset.KS:
            if (key, k) in done_cells(load_rows(out / "rows.jsonl")):
                continue
            row = run_cell(tree, out, key, k)
            append_row(out, row)
            failures += row["exit"] != 0
            print(f"[run] {key} k={k} exit={row['exit']} wall={row['wall_s']}s run_id={row['run_id']}", flush=True)
    return failures


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--stage", choices=("controls", "positive", "runs", "all"), default="all")
    args = parser.parse_args(argv)
    tree = args.tree.resolve()
    os.chdir(tree)
    sys.path.insert(0, str(tree))
    args.out.mkdir(parents=True, exist_ok=True)
    if args.stage in ("controls", "all"):
        run_controls(args.out)
    if args.stage in ("positive", "all") and not positive_control(tree, args.out):
        return 3
    if args.stage in ("runs", "all"):
        if not positive_control(tree, args.out):  # idempotent: skips the cells already done
            return 3
        return 1 if run_all_cells(tree, args.out) else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
