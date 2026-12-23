"""Why each due body missed its goal competition. queue_read.py ARM_DIR [ids...] (stdlib only). Queue ticks are state.tick; the per-tick record is one later."""
import collections, json, sys
from pathlib import Path
d = Path(sys.argv[1]); named = [int(x) for x in sys.argv[2:]]
load = lambda n: [json.loads(l) for l in (d / n).open()]
queue = [r for r in load("queue.jsonl") if r["caller"] == "fused_strategic_pass"]
print(d.name, "callers", collections.Counter(r["caller"] for r in load("queue.jsonl")), "passes", len(queue), "budget/sweep", collections.Counter((r["budget"], r["sweep"]) for r in queue), "full scans", sum(r["full_scan"] for r in queue))
ev = collections.defaultdict(list)
for r in load("evals.jsonl"): ev[r["tick"], r["id"]].append(r["line"])
comp = {(r["tick"] - 1, int(i)) for r in load("ticks.jsonl") for i, b in r["bodies"].items() if b["goal"]}
urg = lambda r: len({i for t, v in r["tiers"].items() if t != "tier7" for i in v})
served7 = lambda r: len(set(r["served"]) & set(r["tiers"].get("tier7", [])))
sl = [r for r in queue if not r["full_scan"]]
if sl: print("urgent min/mean/max", min(map(urg, sl)), round(sum(map(urg, sl)) / len(sl), 1), max(map(urg, sl)), "| tier7 size mean", round(sum(len(r["tiers"]["tier7"]) for r in sl) / len(sl), 1), "| served of tier7", sorted(collections.Counter(map(served7, sl)).items()))
out, seen = collections.Counter(), []
bodies = {r["tick"] - 1: r["bodies"] for r in load("ticks.jsonl")}
for r in queue:
    for i in (int(x) for x in bodies.get(r["tick"], {})):
        if (r["tick"] + i) % 20 == 0 and i not in r["due"]:
            out["NOT ELIGIBLE " + ("dead" if not bodies[r["tick"]][str(i)]["alive"] else "inactive, frozen or stunned")] += 1
    for i in r["due"]:
        tier = "scan" if r["full_scan"] else next((t for t in r["tiers"] if i in r["tiers"][t]), "none")
        adm, lines, ok = i in r["served"], ev.get((r["tick"], i), []), (r["tick"], i) in comp
        cut = tier == "tier7" and not adm and len(r["served"]) >= max(r["budget"], urg(r))
        why = "competed" if ok else "tier7 cut by slot limit" if cut else f"NOT ADMITTED tier={tier}" if not adm else f"admitted, returned at line {lines}"
        out[why] += 1
        if i in named: seen.append((i, r["tick"] + 1, tier, f"urgent {urg(r)}/{r['budget']}", f"tier7 {served7(r)}/{len(r['tiers'].get('tier7', []))}", why))
for w, n in out.most_common(): print(f"  {n:4} {w}")
for s in sorted(seen): print("  ", *s)
