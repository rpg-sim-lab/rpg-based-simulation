"""Read the q7 captures and say, per run, whether hostiles never met, met without engaging, or hit without an emission.

TCK-20261214-COMBAT-VANISHES-FROM-SANDBOX-AND-FACTION-TENSION-WORLDS-AFTER-THE-DAY-NIGHT-CHANGE, step 1.
Stdlib only, no src import, no simulation. Reads <run>/{before,after}/<key>__k<k>/capture.jsonl.gz; prints, writes nothing.
"""

import collections
import gzip
import hashlib
import json
import math
from pathlib import Path

ROOT = Path("/mnt/data2/rpg-measure/combat-trace/1214-134525")
KEYS = ("sandbox_world_seed42_1000t", "unit_faction_tension_seed42_1000t")
SIDES = ("before", "after")
KS = range(1, 8)
BEAST = "wild_beast_pack"
NEAR = 10.0  # CombatEngagementPhase's candidate radius
ADJACENT = 1.5
BAND = 100


def path(side, key, k):
    return ROOT / side / f"{key}__k{k}" / "capture.jsonl.gz"


def digest(side, key, k):
    with gzip.open(path(side, key, k), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def load(side, key, k):
    ticks = collections.defaultdict(dict)
    hits, decisions, hostile = [], [], set()
    with gzip.open(path(side, key, k), "rt", encoding="utf-8") as handle:
        for line in handle:
            r = json.loads(line)
            if r["kind"] == "body":
                ticks[r["tick"]][r["id"]] = r
            elif r["kind"] == "hit":
                hits.append(r)
            elif r["kind"] == "decision":
                decisions.append(r)
            elif r["kind"] == "hostile_pairs":
                hostile = {tuple(p) for p in r["pairs"]}
    return ticks, hits, decisions, hostile


def pairs_at(bodies, hostile):
    beasts = [b for b in bodies.values() if b["faction"] == BEAST]
    others = [b for b in bodies.values() if (BEAST, b["faction"]) in hostile or (b["faction"], BEAST) in hostile]
    for beast in beasts:
        for other in others:
            yield beast, other, math.dist(beast["pos"], other["pos"])


def state_of(beast, other):
    def one(b):
        return "lodged" if b["lodged"] else "asleep" if b["asleep"] else "awake"

    return f"beast {one(beast)} / other {one(other)}"


def describe(body):
    if body is None:
        return "absent"
    return f"{body['faction']} pos={body['pos']} hp={body['hp']}/{body['max_hp']} asleep={body['asleep']} work={body['work']} reason={body['reason']} target={body['target']}"


def report(side, k, cell):
    ticks, hits, decisions, hostile = cell
    print(f"--- {side} k{k}")
    damage = [h for h in hits if h["hp_delta"] < 0 and h["attacker"] is not None]
    silent = [h for h in damage if "combat_initiated" not in h["emitted"] and h["prior_hp"] == h["max_hp"]]
    emitted = collections.Counter(tuple(h["emitted"]) for h in damage)
    outcomes = collections.Counter((h["outcome"], h["hp_delta"] < 0, h["attacker"] is not None) for h in hits)
    print(f"  hit rows={len(hits)} damaging-with-attacker={len(damage)} full-hp-hit-without-combat_initiated={len(silent)}")
    print(f"  outcomes (outcome, damages, has attacker): {dict(outcomes)}")
    print(f"  emitted on damaging hits: {dict(emitted)}")
    print("  first damaging hits: " + "; ".join(f"t{h['tick']} e{h['attacker']}->e{h['id']} {h['hp_delta']} from {h['prior_hp']}/{h['max_hp']}" for h in damage[:8]))

    near = collections.Counter()
    adjacent = collections.Counter()
    bands = collections.defaultdict(lambda: [0, 0, 0, 0, math.inf, 0])  # beast body-ticks, asleep, other body-ticks, asleep, min distance, near pair-ticks
    for tick, bodies in ticks.items():
        band = bands[(tick - 1) // BAND * BAND]
        for body in bodies.values():
            offset = 0 if body["faction"] == BEAST else 2
            band[offset] += 1
            band[offset + 1] += body["asleep"]
        for beast, other, distance in pairs_at(bodies, hostile):
            band[4] = min(band[4], distance)
            if distance <= NEAR:
                band[5] += 1
                near[state_of(beast, other)] += 1
            if distance <= ADJACENT:
                adjacent[state_of(beast, other)] += 1
    print(f"  hostile pair-ticks within {NEAR:g}: {sum(near.values())} {dict(near)}")
    print(f"  hostile pair-ticks within {ADJACENT:g}: {sum(adjacent.values())} {dict(adjacent)}")
    print("  decisions (actor faction, posture): " + str(dict(collections.Counter(
        (ticks[d["tick"]].get(d["actor"], {}).get("faction", "?"), d["posture"]) for d in decisions if d["tick"] in ticks))))
    print("  band: beasts alive/asleep% | others alive/asleep% | min hostile distance | near pair-ticks")
    for start in sorted(bands):
        b = bands[start]
        print(f"    t{start:4d} {b[0] / BAND:5.1f}/{100 * b[1] / max(b[0], 1):3.0f}% | {b[2] / BAND:5.1f}/{100 * b[3] / max(b[2], 1):3.0f}% | {b[4]:6.1f} | {b[5]}")
    return damage


def main():
    print("== are the two keys the same run? sha256 of the decompressed captures")
    same = True
    for side in SIDES:
        for k in KS:
            a, b = (digest(side, key, k) for key in KEYS)
            same &= a == b
            print(f"  {side} k{k} {'equal' if a == b else 'DIFFER'} {a[:12]} {b[:12]}")
    for key in KEYS[:1] if same else KEYS:
        print(f"######## {key}")
        for k in KS:
            before, after = load("before", key, k), load("after", key, k)
            damage = report("before", k, before)
            report("after", k, after)
            if damage:
                first = damage[0]
                print(f"  == the before run's first damaging hit t{first['tick']} e{first['attacker']}->e{first['id']}: the same ids in both runs")
                for tick in (first["tick"] - 200, first["tick"] - 50, first["tick"] - 1, first["tick"]):
                    for label, cell in (("before", before), ("after", after)):
                        bodies = cell[0].get(tick, {})
                        a, t = bodies.get(first["attacker"]), bodies.get(first["id"])
                        gap = f"{math.dist(a['pos'], t['pos']):.1f}" if a and t else "-"
                        print(f"    t{tick} {label:6} gap={gap} | attacker {describe(a)} | target {describe(t)}")


if __name__ == "__main__":
    main()
