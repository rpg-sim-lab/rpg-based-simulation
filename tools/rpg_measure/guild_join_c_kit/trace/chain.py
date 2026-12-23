"""First tick each body's record differs between arms, then both arms' rows for given bodies in a tick window. chain.py BASE HEAD FROM TO ids... (stdlib only)."""
import json, sys
from pathlib import Path
b, h = ([json.loads(l) for l in (Path(p) / "ticks.jsonl").open()] for p in sys.argv[1:3])
lo, hi = map(int, sys.argv[3:5]); first = {}
for x, y in zip(b, h):
    for i in set(x["bodies"]) | set(y["bodies"]):
        p, q = x["bodies"].get(i), y["bodies"].get(i)
        if p != q and i not in first: first[i] = (x["tick"], p and (p["occupation"], p["kind"], p["pos"], p["hp"]), q and (q["kind"], q["pos"], q["hp"]))
print("== first difference per body (base | head)")
for i, v in sorted(first.items(), key=lambda t: t[1][0]): print(" ", i, *v)
for i in sys.argv[5:]:
    print("== body", i); last = None
    for x, y in zip(b, h):
        if lo <= x["tick"] <= hi:
            c = [(r["bodies"][i]["kind"], r["bodies"][i]["pos"], r["bodies"][i]["hp"]) if i in r["bodies"] else None for r in (x, y)]
            g = [r["bodies"][i]["goal"] and r["bodies"][i]["goal"]["top"][:3] if i in r["bodies"] else None for r in (x, y)]
            if c != last or any(g): print("  ", x["tick"], c[0], "|", c[1], "|| goals", g[0], "|", g[1])
            last = c
