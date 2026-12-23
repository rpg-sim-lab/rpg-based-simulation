"""Fight events per arm, then per-tick path (compressed) of given bodies. fight.py BASE HEAD [ids...] (stdlib only)."""
import json, sys
from pathlib import Path
arms = [Path(p) for p in sys.argv[1:3]]; ids = sys.argv[3:]
W = ("combat_", "kill", "died", "near_death", "xp_granted", "divergence_detected", "trauma_delta", "route_selected", "gold_transaction", "quest_event", "level")
for a in arms:
    print("==", a.name)
    ev = [json.loads(l) for l in (Path((a / "run_dir.txt").read_text()) / "simulation_events.jsonl").open()]
    for e in ev:
        if any(w in e["event_type"] for w in W): print(" ", e.get("tick"), e.get("entity_id"), e["event_type"], json.dumps(e.get("payload"), sort_keys=True)[:260])
    rows = [json.loads(l) for l in (a / "ticks.jsonl").open()]
    for i in ids:
        print(" -- body", i); last = None
        for r in rows:
            b = r["bodies"].get(i)
            k = b and (b["kind"], b["alive"], i in map(str, r["joined"]))
            if k != last: print("   ", r["tick"], k, b and (b["occupation"], b["pos"], b["hp"], b["needs"], b["goal"] and b["goal"]["top"][:4]))
            last = k
        print("    end", b and (b["pos"], b["hp"], b["needs"]))
