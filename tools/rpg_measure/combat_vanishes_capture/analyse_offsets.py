"""Which offsets of the two keys are distinct trajectories, and the first tick where two of them differ.

TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE, step 1.
Stdlib only, no src import, no simulation. Reads the q7 captures (k1..k7) and the kept offsets.jsonl end-state hashes (k1..k8); prints, writes nothing.
The tick is the first whose lines (tick, bodies, decisions, combat updates) are not identical.
"""

import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path("/mnt/data2/rpg-measure/combat-trace/1214-134525")
KEPT = Path("/mnt/data2/rpg-measure/simq-reanchor-kit")
STAMPS = {"before": "1213-002920", "after": "1214-101356"}
KEYS = ("sandbox_world_seed42_1000t", "unit_faction_tension_seed42_1000t")


def per_tick(side, key, k):
    """{tick: sha256 of that tick's lines}; the hostile_pairs tail line carries no tick and is left out."""
    out = {}
    with gzip.open(ROOT / side / f"{key}__k{k}" / "capture.jsonl.gz", "rt", encoding="utf-8") as handle:
        for line in handle:
            tick = json.loads(line).get("tick")
            if tick is not None:
                out.setdefault(tick, hashlib.sha256()).update(line.encode())
    return {tick: digest.hexdigest() for tick, digest in out.items()}


def groups(values):
    out = {}
    for k, value in values.items():
        out.setdefault(value, []).append(k)
    return sorted(out.values())


def main():
    for key in KEYS:
        print(f"######## {key}")
        for side, stamp in STAMPS.items():
            rows = [json.loads(line) for line in (KEPT / stamp / "offsets.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            ends = {r["k"]: r["end_state_hash"] for r in rows if r["key"] == key}
            print(f"  {side}: kept end_state_hash groups, k1..k8: {groups(dict(sorted(ends.items())))}")
            ticks = {k: per_tick(side, key, k) for k in range(1, 8)}
            distinct = groups({k: tuple(sorted(v.items())) for k, v in ticks.items()})
            print(f"  {side}: capture groups, k1..k7: {distinct}")
            leads = [g[0] for g in distinct]
            for i, a in enumerate(leads):
                for b in leads[i + 1:]:
                    first = next((t for t in sorted(set(ticks[a]) | set(ticks[b])) if ticks[a].get(t) != ticks[b].get(t)), None)
                    print(f"    k{a} vs k{b}: first differing tick {first}")


if __name__ == "__main__":
    main()
