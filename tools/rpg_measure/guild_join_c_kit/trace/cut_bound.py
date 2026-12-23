"""Longest run of cut due turns per body next to N, the living bodies with the same due tick (same id mod 20). cut_bound.py ARM_DIR (stdlib only). Bound with 1 slot: N - 1."""
import collections, json, sys
from pathlib import Path
d = Path(sys.argv[1])
alive = {r["tick"]: {int(i) for i, b in r["bodies"].items() if b["alive"]} for r in map(json.loads, (d / "ticks.jsonl").open())}
cur, best = collections.Counter(), {}
for r in map(json.loads, (d / "queue.jsonl").open()):
    live = alive.get(r["tick"]) or alive[r["tick"] + 1]
    for i in r["due"]:
        n = sum((j - i) % 20 == 0 for j in live)
        cur[i] = 0 if i in r["served"] else cur[i] + 1
        if cur[i] >= best.get(i, (0, 99))[0] and cur[i]: best[i] = (cur[i], min(n, best[i][1]) if i in best and best[i][0] == cur[i] else n)
over = {i: v for i, v in best.items() if v[0] > v[1] - 1}
print(d.name, "(longest run, N) -> bodies", {k: sorted(i for i, v in best.items() if v == k) for k in sorted(set(best.values()))}, "| never cut", len(set().union(*alive.values())) - len(best), "| OVER N-1:", over or "none")
