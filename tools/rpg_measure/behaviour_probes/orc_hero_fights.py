"""Orc against trio (hero) fights from the 8d kit's cell files, base beside head. Read only, stdlib only.

usage: python -I -B orc_hero_fights.py <cells dir> [world] [pair]
"""
import json
import sys
from pathlib import Path
from statistics import median


def spy_record(node):
    """The town_council_counts record, wherever the cell file nests it."""
    if isinstance(node, dict):
        if "fights" in node and "strikes" in node:
            return node
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            found = spy_record(child)
            if found:
                return found
    return None


cells = Path(sys.argv[1])
world = sys.argv[2] if len(sys.argv) > 2 else "crowded_frontier"
pair = sys.argv[3] if len(sys.argv) > 3 else "orc|trio"
x, y = pair.split("|")
for path in sorted(cells.glob(f"cells_*_{world}_s*.json"), key=lambda p: (p.stem.rsplit("_s", 1)[1], p.stem)):
    rec = spy_record(json.loads(path.read_text()))
    fights = [f for f in rec["fights"] if f["pair"] == pair]
    first = {k: sum(f["first"] == k for f in fights) for k in (x, y, "mutual")}
    print(f"\n### {path.stem}: ticks {rec['ticks_seen']}, fights {len(fights)}, first striker {first}")
    print("strikes [all, hits, kills]", {k: v for k, v in rec["strikes"].items() if k in (f"{x}>{y}", f"{y}>{x}")})
    print("deaths", {k: v for k, v in rec["deaths"].items() if k.split("|")[0] in (x, y)})
    if fights:
        named = [f["target_distance"] for f in fights if f["target_distance"] is not None]
        print(f"first fight tick {fights[0]['tick']}; median strike distance {median(f['distance'] for f in fights)}; "
              f"target named before the strike in {len(named)} of {len(fights)}, median distance then {median(named) if named else None}")
        print("tick | first | strike distance | target distance")
        for f in fights:
            print(f"{f['tick']} | {f['first']} | {f['distance']} | {f['target_distance']}")
