"""Bodies near a victim, and named bodies, at given ticks on both arms. who_fought.py BASE HEAD (stdlib only)."""
import json, sys
from pathlib import Path
R = {n: {r["tick"]: r for r in map(json.loads, open(p + "/ticks.jsonl"))} for n, p in zip(("base", "head"), sys.argv[1:3])}
E = {n: [json.loads(l) for l in (Path((Path(p) / "run_dir.txt").read_text()) / "simulation_events.jsonl").open()] for n, p in zip(("base", "head"), sys.argv[1:3])}
def show(n, t, i):
    b = R[n][t]["bodies"][str(i)]
    return f"{i}:{b['occupation'][:6]} {b['kind']}@{b['pos'][0]},{b['pos'][1]} hp{b['hp']}{'' if b['alive'] else ' DEAD'}"
def near(n, t, i, d=6):
    B = R[n][t]["bodies"]; p = B[str(i)]["pos"]
    return [int(j) for j, b in B.items() if b["alive"] and int(j) != i and max(abs(b["pos"][0] - p[0]), abs(b["pos"][1] - p[1])) <= d]
print("== 17's hp losses and fights")
for n in R:
    last = None; o = []
    for t, r in R[n].items():
        h = r["bodies"]["17"]["hp"]
        if last is not None and h < last: o.append(f"{t}:{last}->{h}")
        last = h
    print(n, " ".join(o)); print("  events", [(e["tick"], e["event_type"][7:], e["entity_id"], e["payload"].get("attacker_id") or e["payload"].get("outcome")) for e in E[n] if e["event_type"].startswith("combat_") and (e["entity_id"] == 17 or e["payload"].get("attacker_id") == 17)][:30])
print("== base around 17's death; the same bodies and ticks on head")
for t in (140, 152, 165, 180, 190, 198):
    ids = near("base", t, 17)
    print(t, "17 base", show("base", t, 17), "| head", show("head", t, 17))
    for i in ids: print("     ", show("base", t, i), "| head", show("head", t, i))
print("== head: each extra death, near bodies, and 23 and 24 on both arms")
for t, i in ((179, 8), (194, 13), (234, 28), (278, 3), (386, 18)):
    print(t, show("head", t - 1, i), "| base", show("base", t - 1, i)); print("    near on head", [show("head", t - 1, j) for j in near("head", t - 1, i)])
    print("    joiners head", show("head", t - 1, 23), show("head", t - 1, 24), "| base", show("base", t - 1, 23), show("base", t - 1, 24))
