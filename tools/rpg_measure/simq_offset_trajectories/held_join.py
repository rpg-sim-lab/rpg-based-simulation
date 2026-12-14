"""The 103 held SimQ cells beside what the eight runtime-seed offsets gave for each: how many distinct pillar outcomes, and how many offsets scored.

TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS. Stdlib only, no src import, no simulation.
``held_join.py <per_cell.tsv> <provenance.tsv> <held_22.tsv> <out tsv>``. Held = every FACTION row of provenance.tsv (81) and every row of held_22.tsv (22).
An "outcome" is a distinct (raw, events, status) of the pillar among k=1..8, as q13's analyse.py counted it. Writes only <out tsv>; prints the counts.
"""

import csv
import sys
from collections import Counter
from pathlib import Path


def table(path: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE))


def main() -> None:
    per_cell_path, provenance_path, flips_path, out = sys.argv[1:5]
    cells = {(r["key"], r["pillar"]): r for r in table(per_cell_path)}
    held = [("faction", r["run_key"], r["pillar"], r["change"], "") for r in table(provenance_path) if r["pillar"] == "FACTION"]
    faction = len(held)
    held += [("flip", r["run_key"], r["pillar"], r["before"], r["offset0"]) for r in table(flips_path)]
    if faction != 81 or len(held) - faction != 22 or len({(k, p) for _, k, p, _, _ in held}) != 103:
        raise SystemExit(f"STOP: expected 81 + 22 distinct held cells, got {faction} + {len(held) - faction}")
    columns = ("distinct_values", "body_trajectories", "scored_offsets", "body_trajectories_among_scored", "values_differ_inside_one_body_group")
    lines = ["\t".join(("group", "key", "pillar", "before_or_change", "offset0", *columns))]
    for group, key, pillar, before, offset0 in held:
        lines.append("\t".join((group, key, pillar, before, offset0, *(cells[key, pillar][c] for c in columns))))
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    for group in ("faction", "flip"):
        rows = [cells[key, pillar] for g, key, pillar, _, _ in held if g == group]
        print(f"{group}: cells={len(rows)} fewer_than_2_outcomes={sum(int(r['distinct_values']) < 2 for r in rows)}")
        print(f"  cells by distinct outcomes: {dict(sorted(Counter(int(r['distinct_values']) for r in rows).items()))}")
        print(f"  cells by scored offsets of 8: {dict(sorted(Counter(int(r['scored_offsets']) for r in rows).items()))}")
    if faction:
        print(f"changes on the FACTION rows: {dict(Counter(before for g, _, _, before, _ in held if g == 'faction'))}")


if __name__ == "__main__":
    main()
