"""One arm of the known-places twin-hash proof (M1 item 4 S1, TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES). cwd = the frozen tree. NOT RUN by its author.

Usage: python -B known_places_twin_spy.py <world> <seed> <ticks> <out.json> [--mask known_places|none] [--mutant reader] [--every N]
Builds the pinned kernel (tools.test_architecture.rpg_gate_run.build_kernel, the build the gate worlds use: the CLASSIC compiler path), runs `ticks` ticks and records:
  per tick  : sha256 of the sorted (entity id, position, navigation target, hp, alive) rows ("tick_rows": the positions-and-actions trail);
  every N   : the canonical state hash with the MASK applied ("masked_hash"; N default 100) and the final one;
  at the end: the canonical data with the mask applied, gzip-json beside the out file (for the field-level diff), and the mask report.
THE MASK: the canonical data (CanonicalStateHasher.to_canonical_data) with every dict key named `known_places` removed. The mask report lists the distinct PATH SHAPES it removed (entity id and
digits replaced by `*`) and how many keys; control 2 requires exactly one shape. On a tree without the field (BASE) the mask removes nothing and the shape list is empty.
--mask none: no masking (the unmasked hash, for control 1: the mask must be real).
--mutant reader (FIX tree only): after each tick, an entity holding >= 1 known place and an id divisible by 7 is stepped one tile east: a decision that READS known_places. Control 3 requires this to
break the twin comparison.
Reads only; the kernel's run directory is moved by the launcher.
"""
import argparse
import dataclasses
import gzip
import hashlib
import json
import os
import re
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())  # the tree's own src/, never an installed copy
ap = argparse.ArgumentParser()
ap.add_argument("world")
ap.add_argument("seed", type=int)
ap.add_argument("ticks", type=int)
ap.add_argument("out")
ap.add_argument("--mask", choices=("known_places", "none"), default="known_places")
ap.add_argument("--mutant", choices=("reader",), default=None)
ap.add_argument("--every", type=int, default=100)
ap.add_argument("--run-root", default=None)
args = ap.parse_args()
from src.engine.checkpoint import CanonicalStateHasher  # noqa: E402
from tools.test_architecture.rpg_gate_run import build_kernel  # noqa: E402

MASK_KEY = "known_places"


def mask(data, path, shapes):
    """A copy of ``data`` without any dict key named MASK_KEY; records the path shape of every removal."""
    if isinstance(data, dict):
        out = {}
        for k, v in data.items():
            if k == MASK_KEY:
                shapes.append(re.sub(r"\d+", "*", "/".join(path + [k])))
                continue
            out[k] = mask(v, path + [str(k)], shapes)
        return out
    if isinstance(data, list):
        return [mask(v, path + ["[]"], shapes) for v in data]
    return data


def mask2(data, t0_ids):
    """MASK 2 (rpg-planner, pre-registered): mask 1 plus `home_position` set to None under every entity whose id is NOT in the t0 set (born after t0). Returns the number of values nulled."""
    n = 0
    for eid, ent in data.get("entities", {}).items():
        if int(eid) in t0_ids:
            continue
        stack = [ent]
        while stack:
            d = stack.pop()
            if isinstance(d, dict):
                if "home_position" in d:
                    d["home_position"] = None
                    n += 1
                stack.extend(d.values())
            elif isinstance(d, list):
                stack.extend(d)
    return n


def canonical(state, masked):
    data = CanonicalStateHasher.to_canonical_data(state)
    shapes = []
    if masked:
        data = mask(data, [], shapes)
    return data, shapes


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def tick_rows(state):
    rows = []
    for eid in sorted(state.entities):
        e = state.entities[eid]
        rows.append([eid, list(e.navigation.position), None if e.navigation.target is None else list(e.navigation.target) if isinstance(e.navigation.target, (tuple, list)) else str(e.navigation.target),
                     e.combat.hp, bool(e.combat.alive)])
    return hashlib.sha256(json.dumps(rows, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def places_of(e):
    return getattr(e.cognition.memory.spatial, MASK_KEY, None) or {}


def region_type_at(state, pos):
    from src.engine.spatial_query import SpatialQueryService
    reg = SpatialQueryService.get_region_at(state, pos)
    return None if reg is None else str(reg.kind)


def t0_counts(state):
    """P3 (compiler path only, before tick 1): per place kind, the subjects holding it and the places; per region type of the subject: subjects holding any building and buildings known each."""
    per_kind, per_region = {}, {}
    for eid in sorted(state.entities):
        e = state.entities[eid]
        pl = places_of(e)
        for p in pl.values():
            k = per_kind.setdefault(p.place_kind, {"places": 0, "subjects": set()})
            k["places"] += 1
            k["subjects"].add(eid)
        bs = [p for p in pl.values() if p.place_id.startswith("building:")]
        rt = region_type_at(state, e.navigation.position)
        g = per_region.setdefault(str(rt), {"subjects": 0, "subjects_with_buildings": 0, "buildings_known": []})
        g["subjects"] += 1
        if bs:
            g["subjects_with_buildings"] += 1
        g["buildings_known"].append(len(bs))
    return ({k: {"places": v["places"], "subjects": len(v["subjects"])} for k, v in sorted(per_kind.items())},
            {k: {"subjects": v["subjects"], "subjects_with_buildings": v["subjects_with_buildings"], "buildings_known_min": min(v["buildings_known"]), "buildings_known_max": max(v["buildings_known"]),
                 "buildings_known_total": sum(v["buildings_known"])} for k, v in sorted(per_region.items())})


def max_per_kind(state):
    """F4 sample: the largest number of places of one kind any single entity holds."""
    m = 0
    for e in state.entities.values():
        cnt = {}
        for p in places_of(e).values():
            cnt[p.place_kind] = cnt.get(p.place_kind, 0) + 1
        m = max([m] + list(cnt.values()))
    return m


run_id = f"kp_{args.world}_{args.seed}_{args.ticks}t_{args.mask}_{args.mutant or 'plain'}"   # v3: distinct per arm (v2 reused one id, so the three FIX arms wrote one data/runs folder)
kernel = build_kernel(args.world, args.seed, run_id)
masked = args.mask == "known_places"
t0_ids = sorted(kernel.state.entities)
trail, checkpoints, checkpoints2 = [], {}, {}
t0_set = set(t0_ids)
first_birth_tick = None
count_kind_t0, count_region_t0 = t0_counts(kernel.state)
f4_max = 0
loop_t0 = time.perf_counter()
for i in range(args.ticks):
    kernel.tick_once()
    st = kernel.state
    if args.mutant == "reader":
        for eid in sorted(st.entities):
            e = st.entities[eid]
            kp = getattr(e.cognition.memory.spatial, MASK_KEY)
            if len(kp) >= 1 and eid % 7 == 0 and e.combat.alive:
                x, y = e.navigation.position
                moved = dataclasses.replace(e, navigation=dataclasses.replace(e.navigation, position=(x + 1.0, y)))
                kernel._state = dataclasses.replace(kernel.state, entities={**dict(kernel.state.entities), eid: moved})   # the live mapping is read-only: swap in a new state (v3; v2 wrote into it and raised ReadOnlyError)
                st = kernel.state
    trail.append(tick_rows(st))
    f4_max = max(f4_max, max_per_kind(st))
    if first_birth_tick is None and any(e not in t0_set for e in st.entities):
        first_birth_tick = int(st.tick)
    if (i + 1) % args.every == 0:
        data, _ = canonical(st, masked)
        checkpoints[str(st.tick)] = digest(data)
        mask2(data, t0_set)
        checkpoints2[str(st.tick)] = digest(data)
loop_s = time.perf_counter() - loop_t0
state = kernel.state
data, shapes = canonical(state, masked)
final_hash = digest(data)
unmasked_data, _ = canonical(state, False)
n_with = sum(1 for e in state.entities.values() if hasattr(e.cognition.memory.spatial, MASK_KEY))
n_nonempty = sum(1 for e in state.entities.values() if len(getattr(e.cognition.memory.spatial, MASK_KEY, {}) or {}) > 0)
newborns = []
for eid in sorted(state.entities):
    if eid in t0_ids:
        continue
    e = state.entities[eid]
    newborns.append({"id": eid, "kind": e.identity.kind if hasattr(e.identity, "kind") else None, "home_position": None if e.navigation.home_position is None else list(e.navigation.home_position),
                     "leash_radius": e.navigation.leash_radius, "birth_tick": e.lifecycle.birth_tick, "known_places": len(places_of(e)), "kinds": sorted({p.place_kind for p in places_of(e).values()})})
doc = {"p3_t0_by_place_kind": count_kind_t0, "p3_t0_by_region_type": count_region_t0, "p2_f4_max_places_of_one_kind_per_entity": f4_max, "p3_newborns": newborns, "world": args.world, "seed": args.seed, "ticks": args.ticks, "final_tick": state.tick, "mask": args.mask, "mutant": args.mutant, "final_hash_masked_or_plain": final_hash,
       "final_hash_unmasked": digest(unmasked_data), "checkpoints": checkpoints, "checkpoints_mask2": checkpoints2, "first_birth_tick": first_birth_tick, "births_after_t0": len([e for e in state.entities if e not in t0_set]), "tick_rows_trail": trail, "mask_shapes": sorted(set(shapes)), "mask_removed_keys": len(shapes),
       "entities_final": len(state.entities), "entities_with_field": n_with, "entities_with_nonempty_known_places": n_nonempty, "t0_entity_ids": t0_ids, "run_id": run_id,
       "hashseed": os.environ.get("PYTHONHASHSEED"), "loop_wall_s": loop_s, "ms_per_tick": 1000.0 * loop_s / max(1, args.ticks), "cwd": os.getcwd()}
with open(args.out, "w", encoding="utf-8") as f:
    json.dump(doc, f, sort_keys=True)
with gzip.open(args.out + ".canonical.json.gz", "wt", encoding="utf-8") as f:
    json.dump(data, f, sort_keys=True, separators=(",", ":"))
kernel.shutdown()
print(f"twin spy {args.world} s{args.seed} {args.ticks}t mask={args.mask} mutant={args.mutant} final={final_hash[:16]} removed_keys={len(shapes)} shapes={doc['mask_shapes']}")
