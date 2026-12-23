"""Cut due turns by tier, and the longest run of them in a row per body. cut_runs.py ARM_DIR (stdlib only). Ticks printed as state.tick + 1, like the per-tick record."""
import collections, json, sys
from pathlib import Path
d = Path(sys.argv[1])
T = ("tier1", "tier2", "tier3", "tier4", "tier5", "tier6", "tier6b", "tier7")
cuts, cur, runs, slots = collections.Counter(), collections.defaultdict(list), [], collections.Counter()
for r in map(json.loads, (d / "queue.jsonl").open()):
    served = set(r["served"])
    for i in r["due"]:
        t = next((t for t in T if i in r["tiers"][t]), "none")
        if i in served:
            if cur[i]: runs.append((i, cur.pop(i)))
        else:
            cuts[t] += 1
            cur[i].append((r["tick"] + 1, r["eligible"], len(r["due"]), len(served & set(r["tiers"]["tier7"]))))
runs += [(i, v) for i, v in cur.items() if v]
print(d.name, "cut due turns by tier", dict(cuts), "| run lengths", sorted(collections.Counter(len(v) for _, v in runs).items()))
for i, v in sorted(runs, key=lambda x: (-len(x[1]), x[0]))[:6]:
    print(f"  body {i}: {len(v)} in a row, (tick, eligible bodies, due bodies, sweep slots)", v[:12])
