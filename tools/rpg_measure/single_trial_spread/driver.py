"""The spread run: negative control, captured-copy scan, positive control, then every (key, k) in its own process, one at a time.

Run from anywhere with ``--tree`` set to the scratch tree (the db574c48b archive). The runs' ``data/runs/<id>`` folders stay in ``<tree>/data/runs`` (never deleted here; the ids
are listed in ``run_ids.txt``). Stages: ``controls`` (compile only, no simulation), ``positive`` (the two-run positive control), ``runs`` (everything else), ``all``.

Output in ``--out``: ``controls.json``, ``rows.jsonl`` (one row per (key, k): the ``simq_audit_rows`` row + ``k`` + ``end_state_hash``), ``run_ids.txt``, ``<key>__k<k>/`` per run.
A (key, k) already in rows.jsonl with exit 0 is skipped, so an interrupted run resumes.

``--keys KEY`` (repeatable; TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN) limits the negative controls and the (key, k) runs to the named keys, in
the kit's own key order; an unknown name is refused. The positive control is not a selected key: it always runs on FLW s42 (``keyset.POSITIVE_CONTROL_KEY``), and its k = 1, 2 rows
land in rows.jsonl whether or not that key is named (a named FLW s42 then skips those two cells).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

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


def select_keys(names: Optional[Sequence[str]]) -> Tuple[str, ...]:
    """The kit's keys named in ``names`` (all of them when ``names`` is None or empty), in the kit's own order; a name that is not a kit key is refused."""
    if not names:
        return tuple(keyset.KEYS)
    unknown = sorted(set(names) - set(keyset.KEYS))
    if unknown:
        raise ValueError(f"--keys names key(s) that are not in the kit: {unknown}")
    return tuple(k for k in keyset.KEYS if k in set(names))


def run_controls(out: Path, keys: Sequence[str] = keyset.KEYS) -> Dict[str, Any]:
    results: Dict[str, Any] = {}
    for key in keys:
        results[key] = controls_for_key(key)
        print(f"[controls] {key}: neg-control ok fingerprint={results[key]['neg_control_fingerprint_hash'][:12]} dump={results[key]['neg_control_hash'][:12]} leaves={results[key]['coverage']['leaves']} opaque={results[key]['coverage']['opaque']} {results[key]['coverage']['opaque_types']} seed-copy paths={len(results[key]['seed_copy_paths'])}", flush=True)
    (out / "controls.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    return results


def run_id_of(stdout: str) -> Optional[str]:
    from tools.test_architecture.simq_audit_rows import run_id_from_stdout  # noqa: PLC0415

    return run_id_from_stdout(stdout)


def load_controls(out: Path) -> Dict[str, Any]:
    path = out / "controls.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def signals(row: Dict[str, Any]) -> Dict[str, Any]:
    """The three things two runs are compared on; None for one a row does not have."""
    pillars = row.get("pillars")
    vector = None
    if pillars and row.get("overall") is not None:
        vector = ({name: (cell.get("raw"), cell.get("events")) for name, cell in pillars.items()}, list(row["overall"]))
    return {"engine_fingerprint": row.get("fingerprint_hash"), "pillar_vector": vector, "canon_dump": row.get("end_state_hash")}


def compare_signals(first: Dict[str, Any], second: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """(signals that differ, signals missing from either row)."""
    a, b = signals(first), signals(second)
    missing = [name for name in a if a[name] is None or b[name] is None]
    return [name for name in a if name not in missing and a[name] != b[name]], missing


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

    Compared on three signals (``signals``): the engine fingerprint, the pillar vector (raw and events per pillar, and overall) and the canon end-state dump (seed excluded).
    STOP (False) unless all three are present, (1) the repeat equals k=1 on ALL of them (else "not reproducible"), then (2) k=1 and k=2 differ on the fingerprint OR the pillar
    vector (else "runtime seed not reaching the trajectory"; a difference in the dump alone is recorded as ``dump-only`` and stops too). ``controls.json`` gets a
    ``positive_control`` entry naming what differed. A finished cell is not run again."""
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
    repeat_differed, repeat_missing = compare_signals(first, repeat)
    seed_differed, seed_missing = compare_signals(first, second)
    record = {"key": key, "repeat_differed": repeat_differed, "k1_vs_k2_differed": seed_differed, "dump_only": seed_differed == ["canon_dump"], "missing": sorted(set(repeat_missing + seed_missing))}
    controls = load_controls(out)
    controls["positive_control"] = record
    (out / "controls.json").write_text(json.dumps(controls, indent=1), encoding="utf-8")
    if repeat_differed or record["missing"]:
        print(f"[positive] STOP: not reproducible (k=1 vs its repeat differ on {repeat_differed}; missing signals {record['missing']}); nothing more runs", flush=True)
        return False
    if not set(seed_differed) & {"engine_fingerprint", "pillar_vector"}:
        seen = "dump-only difference" if record["dump_only"] else "identical on all three signals"
        print(f"[positive] STOP: runtime seed not reaching the trajectory (k=1 vs k=2: {seen}); nothing more runs", flush=True)
        return False
    print(f"[positive] ok: the repeat reproduces k=1 on all three signals, and k=1 and k=2 differ on {seed_differed}", flush=True)
    return True


def run_all_cells(tree: Path, out: Path, keys: Sequence[str] = keyset.KEYS) -> int:
    failures = 0
    for key in keys:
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
    parser.add_argument("--keys", action="append", metavar="KEY", help="run only this anchor key (repeatable); the positive control always runs on FLW s42")
    args = parser.parse_args(argv)
    try:
        keys = select_keys(args.keys)
    except ValueError as exc:
        parser.error(str(exc))
    tree = args.tree.resolve()
    os.chdir(tree)
    sys.path.insert(0, str(tree))
    args.out.mkdir(parents=True, exist_ok=True)
    if args.stage in ("controls", "all"):
        run_controls(args.out, keys)
    if args.stage in ("positive", "all") and not positive_control(tree, args.out):
        return 3
    if args.stage in ("runs", "all"):
        if not positive_control(tree, args.out):  # idempotent: skips the cells already done
            return 3
        return 1 if run_all_cells(tree, args.out, keys) else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
