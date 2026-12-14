"""Per anchor key: how many distinct trajectories its eight runtime-seed offsets give, where they first differ, and which seeded draws ran.

TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS. Stdlib only, no src import, no simulation.
``analyse.py <capture out dir> <kept offsets.jsonl>``. Reads <out>/<key>__k<k>/{ticks.tsv.gz,draws.json} and the kept rows; writes per_key.tsv, per_cell.tsv, draws.tsv into <out>.
A "trajectory" is the per-tick sequence of the bodies hash (positions, tasks, hp of every live body); needs and world are read beside it.
"""

import gzip
import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Mapping

KS = range(1, 9)
HASHES = ("bodies", "needs", "world")


def read_ticks(path: Path) -> list[list[str]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return [line.rstrip("\n").split("\t") for line in handle]


def groups(values: Mapping[int, object]) -> list[list[int]]:
    out: dict[str, list[int]] = defaultdict(list)
    for k, value in values.items():
        out[json.dumps(value)].append(k)
    return sorted(out.values())


def first_difference(runs: dict[int, list[list[str]]], column: int) -> object:
    for rows in zip(*runs.values()):
        if len({row[column] for row in rows}) > 1:
            return rows[0][0]
    return None


def main() -> None:
    out, kept = Path(sys.argv[1]), Path(sys.argv[2])
    rows: dict[str, dict[int, dict]] = defaultdict(dict)
    for line in kept.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[row["key"]][row["k"]] = row
    per_key = ["key\tbody_trajectories\tbody_groups\tfirst_body_diff\tneeds_trajectories\tfirst_needs_diff\tworld_trajectories\tfirst_world_diff\tend_hashes\tpillar_vectors\tdiverge_ticks_median_pair"]
    per_cell = ["key\tpillar\tdistinct_values\tbody_trajectories\tscored_offsets\tbody_trajectories_among_scored\tvalues_differ_inside_one_body_group"]
    draws: dict[str, list] = defaultdict(lambda: [0, set(), set(), None])  # calls, runs, keys, first tick
    for key in sorted(rows):
        runs = {k: read_ticks(out / f"{key}__k{k}" / "ticks.tsv.gz") for k in KS}
        if len({len(v) for v in runs.values()}) != 1:
            raise SystemExit(f"STOP: {key}: the eight runs have different tick counts {[len(v) for v in runs.values()]}")
        grouped = {name: groups({k: [row[i + 1] for row in runs[k]] for k in KS}) for i, name in enumerate(HASHES)}
        pair_ticks = sorted(
            next((int(a[0]) for a, b in zip(runs[x], runs[y]) if a[1] != b[1]), 0) for x, y in combinations(KS, 2) if any(a[1] != b[1] for a, b in zip(runs[x], runs[y]))
        )
        vector = {k: {p: [c["raw"], c["events"], c["status"]] for p, c in rows[key][k]["pillars"].items()} for k in KS}
        per_key.append("\t".join(str(v) for v in (
            key, len(grouped["bodies"]), grouped["bodies"], first_difference(runs, 1), len(grouped["needs"]), first_difference(runs, 2), len(grouped["world"]), first_difference(runs, 3),
            len({rows[key][k]["end_state_hash"] for k in KS}), len(groups(vector)), pair_ticks[len(pair_ticks) // 2] if pair_ticks else None,
        )))
        for pillar in sorted(vector[1]):
            values = {k: vector[k][pillar] for k in KS}
            scored = [k for k in KS if values[k][2] == "ok"]
            split = any(len({json.dumps(values[k]) for k in group}) > 1 for group in grouped["bodies"])
            among = sum(1 for group in grouped["bodies"] if set(group) & set(scored))
            per_cell.append(f"{key}\t{pillar}\t{len(groups(values))}\t{len(grouped['bodies'])}\t{len(scored)}\t{among}\t{split}")
        for k in KS:
            for site, (calls, tick) in json.loads((out / f"{key}__k{k}" / "draws.json").read_text(encoding="utf-8")).items():
                what, where, relation = site.split("|")
                entry = draws[f"{what}\t{where}\t{relation.split('(')[0]}"]
                entry[0] += calls
                entry[1].add((key, k))
                entry[2].add(key)
                entry[3] = tick if entry[3] is None else min(entry[3], tick)
    (out / "per_key.tsv").write_text("\n".join(per_key) + "\n", encoding="utf-8")
    (out / "per_cell.tsv").write_text("\n".join(per_cell) + "\n", encoding="utf-8")
    (out / "draws.tsv").write_text("draw\tsite\tseed\tcalls\truns\tkeys\tfirst_tick\n" + "".join(f"{site}\t{c}\t{len(r)}\t{len(n)}\t{t}\n" for site, (c, r, n, t) in sorted(draws.items())), encoding="utf-8")
    counts: dict[int, int] = defaultdict(int)
    for line in per_key[1:]:
        counts[int(line.split("\t")[1])] += 1
    print(f"keys={len(per_key) - 1} body trajectories per key {dict(sorted(counts.items()))} draw_sites={len(draws)}")


if __name__ == "__main__":
    main()
