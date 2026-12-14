"""How often each SimQ pillar sits near the no-data line, per anchor key, over offset 0 and the eight runtime-seed offsets.

TCK-20261214-A-PILLAR-STOPS-FLIPPING-TO-NO-SCORE-ON-TWO-VERSUS-THREE-EVENTS, scope 1. Stdlib only, no src import, no simulation.
``counts.py <pairs rows.jsonl> <offsets.jsonl> <provenance.tsv> <held_22.tsv> <out tsv>``. A cell is (anchor key, pillar); its samples are the pillar's event count at offset 0
(pair rep 1) and at k=1..8. "Straddles N" = some of the nine samples are below N and some are not, so a score/no-score verdict depends on which run is taken.
Writes only <out tsv> (one row per cell with any event); prints the tables.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

LINES = (1, 2, 3, 4, 5)
BUCKETS = ("0", "1", "2", "3", "4", "5-9", "10+")


def bucket(n: int) -> str:
    return str(n) if n < 5 else ("5-9" if n < 10 else "10+")


def rows_of(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def table(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def main() -> None:
    pairs_path, offsets_path, provenance_path, flips_path, out = sys.argv[1:6]
    samples: dict[tuple[str, str], dict[int, int]] = {}
    floors: dict[str, set] = {}
    for k, row in [(0, r) for r in rows_of(pairs_path) if r["rep"] == 1] + [(r["k"], r) for r in rows_of(offsets_path)]:
        if row["exit"] != 0:
            raise SystemExit(f"STOP: a run did not exit 0: {row['key']} k={k}")
        for pillar, cell in row["pillars"].items():
            samples.setdefault((row["key"], pillar), {})[k] = cell["events"]
            floors.setdefault(pillar, set()).add(cell.get("min_events"))
    if any(sorted(v) != list(range(9)) for v in samples.values()):
        raise SystemExit("STOP: a cell does not have offset 0 and k=1..8")
    held = {(r["run_key"], r["pillar"]): "faction" for r in table(provenance_path) if r["pillar"] == "FACTION"}
    held.update({(r["run_key"], r["pillar"]): "flip" for r in table(flips_path)})
    pillars = sorted({p for _, p in samples})
    keys = len({k for k, _ in samples})
    print(f"keys={keys} pillars={len(pillars)} cells={len(samples)} held={len(held)}")
    print(f"min_events in the rows: { {p: sorted(floors[p], key=str) for p in pillars} }")
    print("\nevent count of every sample (cells x 9), by pillar")
    print("pillar\t" + "\t".join(BUCKETS))
    for p in pillars:
        c = Counter(bucket(n) for (_, q), v in samples.items() if q == p for n in v.values())
        print(p + "\t" + "\t".join(str(c[b]) for b in BUCKETS))
    print("\ncells that straddle a line of N events, by pillar")
    print("pillar\t" + "\t".join(f"N={n}" for n in LINES))
    total: Counter[int] = Counter()
    for p in pillars:
        row = []
        for n in LINES:
            count = sum(1 for (_, q), v in samples.items() if q == p and min(v.values()) < n <= max(v.values()))
            total[n] += count
            row.append(str(count))
        print(p + "\t" + "\t".join(row))
    print("all\t" + "\t".join(str(total[n]) for n in LINES))
    print("\ncells scored in all nine / in none / in some, by line")
    for n in LINES:
        print(f"N={n}\tall={sum(min(v.values()) >= n for v in samples.values())}\tnone={sum(max(v.values()) < n for v in samples.values())}\tsome={total[n]}")
    near = {c: v for c, v in samples.items() if min(v.values()) < 3 <= max(v.values())}
    median_scored = sum(sorted(v.values())[4] >= 3 for v in near.values())
    print(f"\nat N=3: straddling cells={len(near)}, of them held={sum(c in held for c in near)} {dict(Counter(held[c] for c in near if c in held))}")
    print(f"  of them: median of the nine >= 3 (scored by a pooled-median rule) = {median_scored}; offset 0 disagrees with that = {sum((v[0] >= 3) != (sorted(v.values())[4] >= 3) for v in near.values())}")
    print(f"  of them: max - min events = {dict(sorted(Counter(max(v.values()) - min(v.values()) for v in near.values()).items()))}")
    lines = ["key\tpillar\theld\t" + "\t".join(f"k{k}" for k in range(9))]
    for (key, p), v in sorted(samples.items()):
        if any(v.values()):
            lines.append(f"{key}\t{p}\t{held.get((key, p), '')}\t" + "\t".join(str(v[k]) for k in range(9)))
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
