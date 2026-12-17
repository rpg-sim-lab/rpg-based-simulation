"""The cells of the held-rows re-anchor measurement: the 103 held SIMQ rows (81 keys), the Scope 4 corpus guards, the five #1139 cells and the 11 at_the_line cells, each at offsets k0..k8.

Pure data and pure functions; nothing here runs a simulation. ``held_join.tsv`` and ``grade_anchors.json`` are read from the BASE commit (``git show``), never from a working tree, so the cell list
cannot drift from the frozen tree the runs use. ``row_key_map.tsv`` (tracked next to this file) is the kit's proof that every held row and every guard cell maps to planned runs; ``selfcheck``
re-derives it and compares.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

BASE = os.environ.get("HRR_BASE") or "f0d28e5561e5509cf531d27292c094c091d487da"   # R3a branch at its merge of origin/main f5eabfcb3 (planner dispatch 2026-12-17); re-fixed to the pushed R3a head after the GO
# HRR_BASE: a later arm of the measurement names its own full BASE sha (the CONTROL arm = origin/main, the R3A arm = R3a merged with it); unset = the sha above
KS: Tuple[int, ...] = tuple(range(0, 9))             # runtime seed = anchor + k; k = 0 is the plain anchor run (the "off0" of the report)
OFFSETS_ENV = "HRR_OFFSETS"   # e.g. HRR_OFFSETS=0 plans only the k0 cell of every key (81 runs); unset plans k0..k8 (729 runs)
ALL_KS = KS


def active_ks() -> Tuple[int, ...]:
    """The offsets the plan runs: all of ``KS``, or the comma list in ``HRR_OFFSETS`` (each must be one of ``KS``)."""
    raw = os.environ.get(OFFSETS_ENV, "").strip()
    if not raw:
        return ALL_KS
    chosen = tuple(sorted({int(part) for part in raw.split(",") if part.strip()}))
    assert chosen and set(chosen) <= set(ALL_KS), f"{OFFSETS_ENV}={raw!r}: every offset must be one of {ALL_KS}"
    return chosen
HELD_JOIN = "agent-working/stored_artifacts/TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS/held_join.tsv"
ANCHORS = "tests/simulation_quality/fixtures/grade_anchors.json"
AT_THE_LINE = "tests/simulation_quality/fixtures/at_the_line_cells.json"
GUARD_FILE = "tests/unit/worldassembly/test_corpus_diversity.py"
MAP_NAME = "row_key_map.tsv"
MIN_EVENTS = 3
EXPECTED = {"held_rows": 103, "keys": 81, "runs_planned": 729, "guard_cells": 8, "h1139_cells": 5, "at_the_line_cells": 13}   # asserted at run time by selfcheck

# Scope 4: (label, guard test function, anchor key, the pillars the test asserts). Same five tests as the corpus-guard flip kit; every key is one of the 81.
GUARDS: Tuple[Tuple[str, str, str, Tuple[str, ...]], ...] = (
    ("HG42", "test_hero_guild_routing_seed42_1000t_cognition_grade_stability", "hero_guild_routing_seed42_1000t", ("COGNITION",)),
    ("FE123", "test_frontier_extended_seed123_200t_combat_progression_narrative_grade_stability", "frontier_extended_seed123_200t", ("COMBAT", "PROGRESSION", "NARRATIVE")),
    ("FLW123", "test_frontier_living_world_seed123_200t_combat_narrative_grade_stability", "frontier_living_world_seed123_200t", ("COMBAT", "NARRATIVE")),
    ("FM42", "test_frontier_marches_seed42_200t_narrative_grade_stability", "frontier_marches_seed42_200t", ("NARRATIVE",)),
    ("URB42K", "test_urban_political_seed42_1000t_social_grade_stability", "urban_political_seed42_1000t", ("SOCIAL",)),
)

# The five #1139 cells with the action fixed by the ticket (#634 7753713461 item 4); the kit reports every one and proposes nothing else for them.
H1139: Tuple[Tuple[str, str, str, str], ...] = (
    ("urban_political_seed123_500t", "COMBAT", "RE-ANCHOR", "moved by #1139 release of held pursuits; one realization traced"),
    ("urban_political_seed123_500t", "PROGRESSION", "RE-ANCHOR", "moved by #1139 release of held pursuits; one realization traced"),
    ("crowded_frontier_seed123_200t", "COMBAT", "RE-ANCHOR", "intended effect: locked pairs now fight"),
    ("urban_political_seed42_1000t", "SURVIVAL", "HOLD", "no data"),
    ("urban_political_seed42_1000t", "ECONOMY", "HOLD", "cell 3; owner #1093 7753103306, option B"),
)

_KEY = re.compile(r"^(?P<profile>.+)_seed(?P<seed>\d+)_(?P<ticks>\d+)t$")


class Held(NamedTuple):
    """One row of held_join.tsv."""

    group: str
    key: str
    pillar: str


def git_show(repo: str, path: str, ref: str = BASE) -> str:
    """A tracked file at ``ref`` (read only)."""
    return subprocess.run(["git", "-C", repo, "show", f"{ref}:{path}"], capture_output=True, text=True, check=True).stdout


def parse_held(text: str) -> List[Held]:
    """The held rows, in file order (group, key, pillar)."""
    return [Held(r["group"], r["key"], r["pillar"]) for r in csv.DictReader(io.StringIO(text), delimiter="\t")]


def ticks_of(key: str) -> int:
    """The tick count a run key names."""
    match = _KEY.match(key)
    if not match:
        raise ValueError(f"not a run key: {key!r}")
    return int(match["ticks"])


def distinct_keys(held: Sequence[Held]) -> List[str]:
    """The distinct keys sorted by (ticks, key), so the plan, the pilot and the worker split are reproducible."""
    return sorted({h.key for h in held}, key=lambda k: (ticks_of(k), k))


FULL_KEYS_ENV = "HRR_FULL_KEYS"   # comma list of run keys that keep every offset k0..k8 when HRR_OFFSETS narrows the others


def full_keys() -> Tuple[str, ...]:
    """The run keys the offsets filter does not narrow."""
    return tuple(part.strip() for part in os.environ.get(FULL_KEYS_ENV, "").split(",") if part.strip())


def offsets_for(key: str) -> Tuple[int, ...]:
    """The offsets planned for one key: every one for a ``HRR_FULL_KEYS`` key, else the ``HRR_OFFSETS`` choice."""
    return ALL_KS if key in full_keys() else active_ks()


def all_cells(keys: Sequence[str]) -> List[Tuple[str, int]]:
    """Every (key, k) run, in plan order: key by key, k0..k8."""
    return [(key, k) for key in keys for k in offsets_for(key)]


def cell_id(key: str, k: int) -> str:
    """The name of one run (its out dir; the real data/runs id is recorded in its cell.json)."""
    return f"{key}__k{k}"


def pilot_cells(keys: Sequence[str]) -> List[Tuple[str, int]]:
    """The two pilot runs: k1 of the longest key and k1 of the shortest key. They are ordinary cells (kept, never rerun) and size disk and wall per tick."""
    ordered = sorted(keys, key=lambda k: (ticks_of(k), k))
    pilot_k = 1 if 1 in active_ks() else active_ks()[0]   # k1 in a full plan; the first chosen offset in a filtered one, so a pilot never runs an offset the plan excludes
    return [(ordered[-1], pilot_k), (ordered[0], pilot_k)]


def partition(cells: Sequence[Tuple[str, int]], workers: int) -> List[List[Tuple[str, int]]]:
    """Cell i goes to worker i % workers (every worker meets every tick size; the split is a function of the plan only)."""
    return [list(cells[i::workers]) for i in range(workers)]


def at_the_line_cells(text: str) -> List[Tuple[str, str]]:
    """The 11 cells owner ruling #1093 7695079193 allows to carry the at_the_line label."""
    return [(c[0], c[1]) for c in json.loads(text)["cells"]]


def row_key_map(held: Sequence[Held]) -> List[Dict[str, str]]:
    """One line per held row and one per guard cell: kind, group, key, pillar, guard test, the planned run names k0..k8 that measure it."""
    lines: List[Dict[str, str]] = []
    for h in held:
        lines.append({"kind": "held", "group": h.group, "key": h.key, "pillar": h.pillar, "guard_test": "", "runs": ",".join(cell_id(h.key, k) for k in KS)})
    for label, test, key, pillars in GUARDS:
        for pillar in pillars:
            lines.append({"kind": "guard", "group": label, "key": key, "pillar": pillar, "guard_test": test, "runs": ",".join(cell_id(key, k) for k in KS)})
    for key, pillar, action, _why in H1139:
        lines.append({"kind": "h1139", "group": action, "key": key, "pillar": pillar, "guard_test": "", "runs": ",".join(cell_id(key, k) for k in KS)})
    return lines


MAP_COLUMNS = ("kind", "group", "key", "pillar", "guard_test", "runs")


def render_map(lines: Sequence[Dict[str, str]]) -> str:
    """The text of row_key_map.tsv."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=MAP_COLUMNS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(lines)
    return out.getvalue()


GATE_TEST = "tests/simulation_quality/test_grade_regression.py"


def gate_keys(repo: str, ref: str = BASE) -> Dict[str, List[str]]:
    """The run keys the SimQ gate tests assert on at ``ref``, read from the tests themselves (FAST_ANCHOR_KEYS, SLOW_ANCHOR_KEYS and the corpus guards), never typed here."""
    import ast  # noqa: PLC0415

    found: Dict[str, List[str]] = {}
    for node in ast.parse(git_show(repo, GATE_TEST, ref)).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") in ("FAST_ANCHOR_KEYS", "SLOW_ANCHOR_KEYS"):
            found[node.targets[0].id] = list(ast.literal_eval(node.value))
    assert set(found) == {"FAST_ANCHOR_KEYS", "SLOW_ANCHOR_KEYS"}, f"gate key lists not found in {GATE_TEST}: {sorted(found)}"
    found["GUARDS"] = [key for _l, _t, key, _p in GUARDS]
    return found


def selfcheck(held: Sequence[Held], anchors: Dict[str, Any], at_the_line: Sequence[Tuple[str, str]], gates: Optional[Dict[str, List[str]]] = None) -> Dict[str, Any]:
    """Assert every held row, guard cell and #1139 cell maps to planned runs, and every key has an anchor; the counts. Raises AssertionError on any gap."""
    keys = distinct_keys(held)
    planned = {cell_id(key, off) for key in keys for off in ALL_KS}   # the tracked map names all nine offsets whatever the filter
    lines = row_key_map(held)
    for line in lines:
        runs = line["runs"].split(",")
        assert runs and all(r in planned for r in runs), f"{line['kind']} {line['key']} {line['pillar']}: not all of its runs are planned"
    for key in keys:
        assert key in anchors, f"{key}: no entry in grade_anchors.json"
    held_cells = {(h.key, h.pillar) for h in held}
    for _label, _test, key, pillars in GUARDS:
        for pillar in pillars:
            assert key in anchors and pillar in anchors[key], f"guard {key} {pillar}: no anchor pillar"
    for key, pillar, _action, _why in H1139:
        assert key in anchors and pillar in anchors[key], f"#1139 {key} {pillar}: no anchor pillar"
    off_held = sorted(c for c in at_the_line if c not in held_cells)
    counts = {
        "held_rows": len(held), "keys": len(keys), "runs_planned": len(planned), "rows_mapped": sum(1 for line in lines if line["kind"] == "held"),
        "guard_cells": sum(1 for line in lines if line["kind"] == "guard"), "h1139_cells": sum(1 for line in lines if line["kind"] == "h1139"),
        "at_the_line_cells": len(at_the_line), "at_the_line_not_held_rows": off_held,
        "active_offsets": list(active_ks()), "active_runs": len(all_cells(keys)), "full_keys": len(full_keys()),
        "ticks_total_per_offset": sum(ticks_of(k) for k in keys),
    }
    anchored = {k for k in anchors if not k.startswith("_")}
    counts["anchored_keys"] = len(anchored)
    counts["anchored_pillar_rows"] = sum(len(anchors[k]) for k in anchored)
    assert anchored == set(keys), f"measured keys differ from the keys grade_anchors.json holds: only anchored {sorted(anchored - set(keys))}, only measured {sorted(set(keys) - anchored)}"
    if gates is not None:
        asserted = {k for ks in gates.values() for k in ks}
        counts["gate_keys"] = len(asserted)
        assert asserted <= set(keys), f"gate tests assert keys the kit does not measure: {sorted(asserted - set(keys))}"
        assert asserted <= anchored, f"gate tests assert keys with no anchor: {sorted(asserted - anchored)}"
    assert set(full_keys()) <= set(keys), f"{FULL_KEYS_ENV} names keys outside the measured 81: {sorted(set(full_keys()) - set(keys))}"
    assert counts["active_runs"] == sum(len(offsets_for(k)) for k in keys), "the active plan is not the per-key offsets"
    wrong = {name: (counts[name], want) for name, want in EXPECTED.items() if counts[name] != want}
    assert not wrong, f"selfcheck counts differ from the ruled ones (got, expected): {wrong}"
    return counts


def load(repo: str, ref: str = BASE) -> Tuple[List[Held], Dict[str, Any], List[Tuple[str, str]]]:
    """held rows, anchors and the at_the_line list, all from ``ref`` in ``repo``."""
    return (parse_held(git_show(repo, HELD_JOIN, ref)), json.loads(git_show(repo, ANCHORS, ref)), at_the_line_cells(git_show(repo, AT_THE_LINE, ref)))


def write_map(repo: str, dest: Path, ref: str = BASE) -> Dict[str, Any]:
    """Regenerate row_key_map.tsv at ``dest`` from ``ref``; returns the selfcheck counts."""
    held, anchors, line = load(repo, ref)
    counts = selfcheck(held, anchors, line, gate_keys(repo, ref))
    dest.write_text(render_map(row_key_map(held)), encoding="utf-8")
    return counts


def main(argv: Optional[Sequence[str]] = None) -> int:
    """``cells.py selfcheck --repo R`` prints the counts and checks the tracked map is current; ``cells.py write-map --repo R`` rewrites it."""
    import argparse  # noqa: PLC0415

    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("selfcheck", "write-map"))
    ap.add_argument("--repo", required=True)
    args = ap.parse_args(argv)
    here = Path(__file__).resolve().parent / MAP_NAME
    if args.what == "write-map":
        print(json.dumps(write_map(args.repo, here), indent=1))
        return 0
    held, anchors, line = load(args.repo)
    try:
        counts = selfcheck(held, anchors, line, gate_keys(args.repo))
    except AssertionError as exc:
        print(f"SELFCHECK FAILED: {exc}")
        return 1
    current = here.exists() and here.read_text(encoding="utf-8") == render_map(row_key_map(held))
    print(json.dumps({**counts, "row_key_map_current": current}, indent=1))
    return 0 if current else 1


if __name__ == "__main__":
    raise SystemExit(main())
