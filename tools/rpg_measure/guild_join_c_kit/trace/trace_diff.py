"""First state difference and event differences of two trace_run outputs. trace_diff.py BASE_DIR HEAD_DIR (stdlib only)."""
import collections, json, sys
from pathlib import Path

base, head = map(Path, sys.argv[1:3])


def ticks(d):
    return [json.loads(line) for line in (d / "ticks.jsonl").open()]


def events(d):
    return [json.loads(line) for line in (Path((d / "run_dir.txt").read_text()) / "simulation_events.jsonl").open()]


b, h = ticks(base), ticks(head)
first = next((i for i, (x, y) in enumerate(zip(b, h)) if x["hash"] != y["hash"]), None)
print("ticks", len(b), len(h), "first differing tick", None if first is None else b[first]["tick"])
if first is not None:
    for eid in sorted(set(b[first]["bodies"]) | set(h[first]["bodies"]), key=int):
        x, y = b[first]["bodies"].get(eid), h[first]["bodies"].get(eid)
        if x != y:
            print(" body", eid, "\n  base", x, "\n  head", y)
print("== join projects on head: start tick, body, needs and ranked goals then")
held = {}
for row in h:
    for eid, body in row["bodies"].items():
        if body["kind"] == "guild_join" and held.get(eid) != "guild_join":
            print(" ", row["tick"], eid, body["occupation"], "hp", body["hp"], body["needs"], body["goal"])
        held[eid] = body["kind"]
print("== memberships at the end", b[-1]["joined"], h[-1]["joined"])
eb, eh = events(base), events(head)
cb, ch = (collections.Counter(e["event_type"] for e in x) for x in (eb, eh))
print("== event counts that differ (base, head)")
for t in sorted(set(cb) | set(ch)):
    if cb[t] != ch[t]:
        print(" ", t, cb[t], ch[t])
WATCH = ("combat", "kill", "damage", "death", "attack", "level", "xp", "progress", "belief", "lead_certainty", "self_model", "divergence", "strategic_goal", "knowledge", "faction")
for name, rows in (("base", eb), ("head", eh)):
    picked = [e for e in rows if any(w in e["event_type"] for w in WATCH)]
    print(f"== {name}: {len(picked)} fight, progression, cognition and faction events (first 80)")
    for e in picked[:80]:
        print(" ", e.get("tick"), e.get("entity_id"), e["event_type"], json.dumps(e.get("payload"), sort_keys=True)[:160])
