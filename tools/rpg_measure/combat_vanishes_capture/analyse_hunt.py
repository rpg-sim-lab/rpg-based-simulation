"""Second read of the q7 captures: who fought whom, and whether a hungry body ever had game in reach.

TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE, step 1.
Stdlib only, no src import, no simulation. Reads captures of the sandbox key (analyse.py showed the other key reports the same numbers); prints, writes nothing.
HUNT_HUNGER (40, src/engine/appraisal.py) and HUNT_RADIUS (10, src/ai/goals/opening_steps.py) are the lines a hunt needs.
"""

import collections
import gzip
import hashlib
import json
import math
from pathlib import Path

ROOT = Path("/mnt/data2/rpg-measure/combat-trace/1214-134525")
KEY = "sandbox_world_seed42_1000t"
HUNGER, RADIUS, GAME = 40.0, 10.0, "wild_fauna"
SAMPLE = (1, 200, 400, 600, 700, 800, 900, 1000)


def load(side, k):
    ticks, hits, raw = collections.defaultdict(dict), [], hashlib.sha256()
    with gzip.open(ROOT / side / f"{KEY}__k{k}" / "capture.jsonl.gz", "rb") as handle:
        for line in handle:
            raw.update(line)
            r = json.loads(line)
            if r["kind"] == "body":
                ticks[r["tick"]][r["id"]] = r
            elif r["kind"] == "hit":
                hits.append(r)
    return ticks, hits, raw.hexdigest()


def faction_of(ticks, eid, tick):
    for t in (tick, tick - 1, tick - 2):
        if eid in ticks.get(t, {}):
            return ticks[t][eid]["faction"]
    return "?"


def report(side, ks, cell):
    ticks, hits, _ = cell
    print(f"--- {side} k{','.join(map(str, ks))}")
    damage = [h for h in hits if h["hp_delta"] < 0 and h["attacker"] is not None]
    pairs = collections.Counter((faction_of(ticks, h["attacker"], h["tick"]), faction_of(ticks, h["id"], h["tick"])) for h in damage)
    print(f"  damaging hits by (attacker faction, target faction): {dict(pairs)}")
    for h in damage:
        attacker = ticks.get(h["tick"] - 1, {}).get(h["attacker"])
        print(f"    t{h['tick']} e{h['attacker']}({faction_of(ticks, h['attacker'], h['tick'])}) -> e{h['id']}({faction_of(ticks, h['id'], h['tick'])}) attacker hunger {attacker['hunger'] if attacker else '?'}")
    hungry = near = adjacent = hungry_game_near = 0
    hunger_bands = collections.defaultdict(lambda: [0, 0, 0, 0, math.inf])  # non-game body-ticks, hungry, game alive body-ticks, hungry pair-ticks within RADIUS, min hungry distance
    for tick, bodies in ticks.items():
        band = hunger_bands[(tick - 1) // 100 * 100]
        game = [b for b in bodies.values() if b["faction"] == GAME]
        band[2] += len(game)
        for body in bodies.values():
            if body["faction"] in (GAME, "wild_beast_pack"):
                continue
            band[0] += 1
            is_hungry = body["hunger"] >= HUNGER and not body["asleep"]
            hungry += is_hungry
            band[1] += is_hungry
            for prey in game:
                distance = math.dist(body["pos"], prey["pos"])
                near += distance <= RADIUS
                adjacent += distance <= 1.5
                if is_hungry:
                    band[4] = min(band[4], distance)
                    if distance <= RADIUS:
                        hungry_game_near += 1
                        band[3] += 1
    print(f"  town-game pair-ticks: within {RADIUS:g} {near}, within 1.5 {adjacent}; awake hungry body-ticks {hungry}; hungry pair-ticks within {RADIUS:g} {hungry_game_near}")
    print("  band: hungry% of town body-ticks | game alive | hungry pair-ticks near | min hungry distance")
    for start in sorted(hunger_bands):
        b = hunger_bands[start]
        print(f"    t{start:4d} {100 * b[1] / max(b[0], 1):3.0f}% | {b[2] / 100:5.1f} | {b[3]:5d} | {b[4]:6.1f}")
    print("  game positions (id:x,y/target): ")
    for tick in SAMPLE:
        print(f"    t{tick:4d} " + " ".join(f"e{b['id']}:{b['pos'][0]:.0f},{b['pos'][1]:.0f}/{b['target']}" for b in sorted(ticks.get(tick, {}).values(), key=lambda b: b["id"]) if b["faction"] == GAME))


def first_divergence(before, after):
    fields = ("pos", "hp", "asleep", "work", "reason", "target")
    for tick in sorted(before):
        a, b = before[tick], after.get(tick, {})
        differing = [(eid, f) for eid in sorted(set(a) | set(b)) for f in fields if (a.get(eid) or {}).get(f) != (b.get(eid) or {}).get(f)]
        if differing:
            return tick, differing
    return None, []


def main():
    cells = {(side, k): load(side, k) for side in ("before", "after") for k in range(1, 8)}
    for side in ("before", "after"):
        groups = collections.defaultdict(list)
        for k in range(1, 8):
            groups[cells[(side, k)][2]].append(k)
        print(f"== {side}: {len(groups)} distinct runs among k1..k7: {sorted(groups.values())}")
        for ks in sorted(groups.values()):
            report(side, ks, cells[(side, ks[0])])
    print("== first tick where before and after differ, same k (bodies' pos hp asleep work reason target)")
    for k in (1, 2, 7):
        before, after = cells[("before", k)][0], cells[("after", k)][0]
        tick, differing = first_divergence(before, after)
        print(f"  k{k}: t{tick}, {len(differing)} differing fields")
        for eid, field in differing[:8]:
            print(f"    e{eid} {field}: before={(before[tick].get(eid) or {}).get(field)} after={(after[tick].get(eid) or {}).get(field)} faction={(before[tick].get(eid) or after[tick].get(eid))['faction']}")
    print("== the game animal of the old first hunt (before k2's first damaging target): pos/reason/target per 50 ticks, k2")
    hits = [h for h in cells[("before", 2)][1] if h["hp_delta"] < 0 and h["attacker"] is not None]
    for eid in (hits[0]["id"],):
        for side in ("before", "after"):
            ticks = cells[(side, 2)][0]
            print(f"  {side} e{eid}: " + " ".join(f"t{t}:{b['pos'][0]:.0f},{b['pos'][1]:.0f}:{b['reason']}:{b['target']}" for t in range(50, 1001, 50) if (b := ticks.get(t, {}).get(eid))))


if __name__ == "__main__":
    main()
