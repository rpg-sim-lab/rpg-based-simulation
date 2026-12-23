"""Does any body score or win guild_join in one trace_run output, and what wins instead? trace_join.py DIR (stdlib only)."""
import collections, json, sys
from pathlib import Path

rows = [json.loads(line) for line in (Path(sys.argv[1]) / "ticks.jsonl").open()]
scored, won, winners, held = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
ranked_any = 0
for row in rows:
    for eid, body in row["bodies"].items():
        held[eid][str(body["kind"])] += 1
        goal = body["goal"]
        if goal is None:
            continue
        ranked_any += 1
        if goal["guild"].get("guild_join", 0) > 0:
            scored[eid] += 1
            winners[eid][str(goal["winner"])] += 1
            won[eid] += goal["winner"] == "guild_join"
print("ticks", len(rows), "ranked competitions", ranked_any, "memberships at end", rows[-1]["joined"])
print("flags of the run: see stdout.log")
for eid in sorted(scored, key=int):
    print(f"body {eid}: join scored {scored[eid]}, won {won[eid]}, winners when scored {dict(winners[eid])}, project held per tick {dict(held[eid])}")
if not scored:
    print("no body ever scored guild_join above 0" if ranked_any else "NO competition was recorded: the writer was never called, this trace answers nothing")
