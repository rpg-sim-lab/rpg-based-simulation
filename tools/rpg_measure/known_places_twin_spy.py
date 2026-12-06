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
ap.add_argument("--places-out", default=None, help="v9: write every entity's known places (full records) here, for the behaviour-equality reader")
args = ap.parse_args()
from src.engine.checkpoint import CanonicalStateHasher  # noqa: E402
from tools.test_architecture.rpg_gate_run import build_kernel  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("kp_masks", os.path.join(os.path.dirname(os.path.abspath(__file__)), "known_places_twin_masks.py"))
_masks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_masks)
MASK_KEY, mask, mask2 = _masks.MASK_KEY, _masks.mask, _masks.mask2   # v4: one shared module (also used by the summary and control 4)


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


def _count_keys(data):
    """v9: yield once per dict key named MASK_KEY anywhere in the canonical data (how many keys the mask has to remove)."""
    if isinstance(data, dict):
        for k, v in data.items():
            if k == MASK_KEY:
                yield 1
            yield from _count_keys(v)
    elif isinstance(data, list):
        for v in data:
            yield from _count_keys(v)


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


def redirect_run_root(run_root):
    """v4 (from evidence/3b-perceived-decisions-kit perceived_decisions_spy.py redirect_run_root): wrap ReplayManager.__init__ so the kernel's relative `data/runs/<id>` becomes `<run_root>/<id>`;
    no file lands in the frozen tree. Returns the counter."""
    from pathlib import Path
    from src.engine import replay_manager as module
    original = module.ReplayManager.__init__
    counts = {"redirected": 0, "other": 0}
    root = Path(run_root).resolve()

    def init(self, *a, **kw):
        given = kw["run_dir"] if "run_dir" in kw else (a[0] if a else None)
        path = Path(given) if given is not None else None
        if path is not None and not path.is_absolute() and path.parent == Path("data") / "runs":
            moved = root / path.name
            counts["redirected"] += 1
            if "run_dir" in kw:
                kw["run_dir"] = moved
            else:
                a = (moved,) + tuple(a[1:])
        else:
            counts["other"] += 1
        return original(self, *a, **kw)

    module.ReplayManager.__init__ = init
    return counts


def non_settlement_knowers(state):
    """P3 detail (v4): every subject in a region whose type is NOT declared a settlement that knows >= 1 place at t0: id, kind, region type, and per place the rule(s) that COULD grant it, recomputed
    here from the same typed facts (person-settlement: the subject keeps coin and the building's region is the subject's region; homed-food: the subject's kind keeps a home and the place lies within
    10 tiles of its home). Empty on a tree without the settlement table (BASE)."""
    try:
        from src.content.perception_settings import perception_settings
        table = perception_settings().settlement_region_types
    except (ImportError, AttributeError):
        return []
    from src.content.home_range import keeps_a_home
    from src.core.species import species_of
    from src.engine.serves import keeps_coin
    from src.engine.spatial_query import SpatialQueryService
    rows = []
    for eid in sorted(state.entities):
        e = state.entities[eid]
        pl = places_of(e)
        if not pl:
            continue
        reg = SpatialQueryService.get_region_at(state, e.navigation.position)
        rt = None if reg is None else str(reg.kind).upper()
        if rt is not None and table.get(rt) is True:
            continue
        home = e.navigation.home_position
        out = []
        for p in sorted(pl.values(), key=lambda x: x.place_id):
            rules = []
            if p.place_id.startswith("building:") and keeps_coin(e):
                br = SpatialQueryService.get_building_region(state, int(p.place_id.split(":")[1]))
                if reg is not None and br is not None and br.id == reg.id:
                    rules.append("person-settlement")
            if home is not None and keeps_a_home(species_of(e)) and abs(p.position[0] - home[0]) <= 10.0 and abs(p.position[1] - home[1]) <= 10.0:
                rules.append("homed-food")
            out.append({"place_id": p.place_id, "place_kind": p.place_kind, "rules_that_could_grant": rules or ["none-of-the-two (perception at t0 is not possible: no tick has run)"]})
        rows.append({"id": eid, "kind": str(species_of(e)), "region_type": rt, "keeps_coin": bool(keeps_coin(e)), "home_position": None if home is None else list(home), "places": out})
    return rows


run_id = f"kp_{args.world}_{args.seed}_{args.ticks}t_{args.mask}_{args.mutant or 'plain'}_{os.path.basename(os.getcwd())}"   # v3: distinct per arm and per tree (v5 adds the tree's directory name, so BASE and FIX never share a run folder; v2 reused one id, so the three FIX arms wrote one data/runs folder)
redirected = redirect_run_root(args.run_root or os.path.join(os.path.dirname(os.path.abspath(args.out)), "runs"))
kernel = build_kernel(args.world, args.seed, run_id)
masked = args.mask == "known_places"
t0_ids = sorted(kernel.state.entities)
trail, checkpoints, checkpoints2 = [], {}, {}
t0_set = set(t0_ids)
first_birth_tick = None
count_kind_t0, count_region_t0 = t0_counts(kernel.state)
p3_detail = non_settlement_knowers(kernel.state)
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
n_keys_unmasked = sum(_count_keys(unmasked_data))   # v9: the keys named known_places in the UNMASKED canonical data (control 2 of the equality pair: the mask removes exactly these)
n_nonempty = sum(1 for e in state.entities.values() if len(getattr(e.cognition.memory.spatial, MASK_KEY, {}) or {}) > 0)
newborns = []
for eid in sorted(state.entities):
    if eid in t0_ids:
        continue
    e = state.entities[eid]
    newborns.append({"id": eid, "kind": e.identity.kind if hasattr(e.identity, "kind") else None, "home_position": None if e.navigation.home_position is None else list(e.navigation.home_position),
                     "leash_radius": e.navigation.leash_radius, "birth_tick": e.lifecycle.birth_tick, "known_places": len(places_of(e)), "kinds": sorted({p.place_kind for p in places_of(e).values()})})
doc = {"p3_detail_non_settlement_knowers": p3_detail, "run_root_redirect": redirected, "p3_t0_by_place_kind": count_kind_t0, "p3_t0_by_region_type": count_region_t0, "p2_f4_max_places_of_one_kind_per_entity": f4_max, "p3_newborns": newborns, "world": args.world, "seed": args.seed, "ticks": args.ticks, "final_tick": state.tick, "mask": args.mask, "mutant": args.mutant, "final_hash_masked_or_plain": final_hash,
       "final_hash_unmasked": digest(unmasked_data), "checkpoints": checkpoints, "checkpoints_mask2": checkpoints2, "first_birth_tick": first_birth_tick, "births_after_t0": len([e for e in state.entities if e not in t0_set]), "tick_rows_trail": trail, "mask_shapes": sorted(set(shapes)), "mask_removed_keys": len(shapes),
       "entities_final": len(state.entities), "entities_with_field": n_with, "unmasked_known_places_keys": n_keys_unmasked, "entities_with_nonempty_known_places": n_nonempty, "t0_entity_ids": t0_ids, "run_id": run_id,
       "hashseed": os.environ.get("PYTHONHASHSEED"), "loop_wall_s": loop_s, "ms_per_tick": 1000.0 * loop_s / max(1, args.ticks), "cwd": os.getcwd()}
with open(args.out, "w", encoding="utf-8") as f:
    json.dump(doc, f, sort_keys=True)
with gzip.open(args.out + ".canonical.json.gz", "wt", encoding="utf-8") as f:
    json.dump(data, f, sort_keys=True, separators=(",", ":"))
if args.places_out:   # v9: the equality pair compares what each arm REMEMBERS (the reader strips last_seen_tick); full records, sorted
    places = {str(eid): sorted([p.place_id, p.place_kind, list(p.position), int(p.last_seen_tick), dataclasses.asdict(p.seen_state)] for p in places_of(e).values()) for eid, e in sorted(state.entities.items()) if places_of(e)}
    with gzip.open(args.places_out, "wt", encoding="utf-8") as f:
        json.dump(places, f, sort_keys=True, separators=(",", ":"))
kernel.shutdown()
print(f"twin spy {args.world} s{args.seed} {args.ticks}t mask={args.mask} mutant={args.mutant} final={final_hash[:16]} removed_keys={len(shapes)} shapes={doc['mask_shapes']}")
