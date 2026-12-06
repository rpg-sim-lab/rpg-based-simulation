"""Reader of two known-places twin arms (BASE = main, FIX = the S1 tree). NOT RUN by its author. Standard library only.

Usage: python3 -I known_places_twin_summary.py <base.json> <fix.json> [--expect-births] [--expect-diff]
Both files are the arms' out documents; the canonical data sit beside them (<out>.canonical.json.gz).
Prints and exits on these rows:
  P1a  per-tick positions-and-actions trail equal (first differing tick printed)         -> exit 1 on a difference
  P1b  masked canonical hash equal at every checkpoint and at the end                     -> exit 1
  P1c  field-level diff of BASE canonical data vs FIX masked canonical data: every differing path is printed; the PRE-REGISTERED expected set is exactly
       `entities/<id>/navigation/home_position` of entities whose id is NOT in BASE's t0 ids (born after t0), and only with --expect-births. Any path outside it -> exit 1 (STOP).
  MASK mask report of FIX: exactly one path shape and one removed key per entity holding the field; BASE removes nothing                -> exit 1
  --expect-diff (control 3, the reader mutant): the run PASSES only when P1a or P1b or P1c FAILS; exit 0 then, 1 when the mutant did not break the twin.
Also prints, as info only: FIX entities with a non-empty known_places, ms per tick of each arm (P4 evidence: the two arms' difference is the cost of the writer).
"""
import gzip
import json
import re
import sys

expect_births = "--expect-births" in sys.argv
expect_diff = "--expect-diff" in sys.argv
paths = [a for a in sys.argv[1:] if not a.startswith("--")]
base, fix = (json.load(open(p)) for p in paths[:2])
canon = lambda p: json.load(gzip.open(p + ".canonical.json.gz", "rt"))  # noqa: E731
problems = []

# P1a
tb, tf = base["tick_rows_trail"], fix["tick_rows_trail"]
first = next((i + 1 for i, (a, b) in enumerate(zip(tb, tf)) if a != b), None)
print(f"P1a positions/actions trail: {len(tb)} vs {len(tf)} ticks; first differing tick: {first}")
if first is not None or len(tb) != len(tf):
    problems.append("P1a")

# P1b
cb, cf = base["checkpoints"], fix["checkpoints"]
# v2 rule (rpg-planner): MASK 1 (known_places only; the reported one) must be equal at every checkpoint BEFORE the first birth; MASK 2 (mask 1 + navigation home_position of ids not in BASE's t0 set,
# the pre-registered newborn-home set) must be equal at EVERY checkpoint. P1c below stays the authority on what moved.
fb_birth = fix.get("first_birth_tick") if fix.get("first_birth_tick") is not None else base.get("first_birth_tick")
print(f"births after t0: BASE {base.get('births_after_t0')} FIX {fix.get('births_after_t0')}; first birth tick BASE {base.get('first_birth_tick')} FIX {fix.get('first_birth_tick')}")
bad1 = [t for t in cb if (fb_birth is None or int(t) < fb_birth) and cb[t] != cf.get(t)]
cb2, cf2 = base["checkpoints_mask2"], fix["checkpoints_mask2"]
bad2 = [t for t in cb2 if cb2[t] != cf2.get(t)]
print(f"P1b mask 1 before the first birth: {sum(1 for t in cb if fb_birth is None or int(t) < fb_birth)} checkpoints, differing at {bad1[:5] or 'none'}; mask 2: {len(cb2)} checkpoints, differing at {bad2[:5] or 'none'}")
print(f"   mask 1 final hash BASE {base['final_hash_masked_or_plain'][:16]} FIX {fix['final_hash_masked_or_plain'][:16]} (informational when births happened)")
if bad1 or bad2:
    problems.append("P1b")


# P1c
def flat(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from flat(v, f"{path}/{k}")
    elif isinstance(d, list):
        yield path, json.dumps(d, sort_keys=True)
    else:
        yield path, d


fb, ff = dict(flat(canon(paths[0]))), dict(flat(canon(paths[1])))
diff = sorted(p for p in set(fb) | set(ff) if fb.get(p, "<absent>") != ff.get(p, "<absent>"))
t0 = set(str(i) for i in base["t0_entity_ids"])
import importlib.util
from pathlib import Path
_spec = importlib.util.spec_from_file_location("kp_masks", Path(__file__).with_name("known_places_twin_masks.py"))
_masks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_masks)
outside = []
for p in diff:
    if expect_births and _masks.in_expected_set(p, t0):
        continue
    outside.append(p)
print(f"P1c field-level diff BASE vs FIX masked: {len(diff)} differing paths; in the pre-registered set: {len(diff) - len(outside)}; OUTSIDE it: {len(outside)}")
for p in diff[:40]:
    print(f"   {p}: BASE {fb.get(p, '<absent>')!r} FIX {ff.get(p, '<absent>')!r}")
if outside:
    problems.append("P1c")
    print("   outside the set (first 20): " + ", ".join(outside[:20]))

# MASK
shapes = fix["mask_shapes"]
ok_mask = len(shapes) == 1 and fix["mask_removed_keys"] == fix["entities_with_field"] and base["mask_removed_keys"] == 0 and not base["mask_shapes"]
print(f"MASK FIX shapes {shapes} removed {fix['mask_removed_keys']} keys for {fix['entities_with_field']} entities with the field; BASE removed {base['mask_removed_keys']}: {'ok' if ok_mask else 'BAD'}")
if not ok_mask:
    problems.append("MASK")
print(f"P2 F4 (max places of one kind held by one entity, sampled every tick; K = 8): {fix['p2_f4_max_places_of_one_kind_per_entity']}: {'ok' if fix['p2_f4_max_places_of_one_kind_per_entity'] <= 8 else 'OVER K'}")
if fix["p2_f4_max_places_of_one_kind_per_entity"] > 8:
    problems.append("P2")
print("P3 t0 (compiler path) by place kind: " + json.dumps(fix["p3_t0_by_place_kind"], sort_keys=True))
print(f"P3 detail: subjects in a NON-settlement region type that know >= 1 place at t0: {len(fix['p3_detail_non_settlement_knowers'])}")
for row in fix["p3_detail_non_settlement_knowers"]:
    print("   " + json.dumps(row, sort_keys=True))
print(f"run-root redirect (FIX): {fix.get('run_root_redirect')}")
print("P3 t0 by region type of the subject: " + json.dumps(fix["p3_t0_by_region_type"], sort_keys=True))
print(f"P3 newborns (born after t0): {len(fix['p3_newborns'])}; " + json.dumps(fix["p3_newborns"][:10], sort_keys=True))
print(f"info: FIX entities with non-empty known_places at the end: {fix['entities_with_nonempty_known_places']} of {fix['entities_final']}; ms/tick BASE {base['ms_per_tick']:.3f} FIX {fix['ms_per_tick']:.3f} (diff {fix['ms_per_tick'] - base['ms_per_tick']:+.3f})")
if expect_diff:
    broke = any(p in problems for p in ("P1a", "P1b", "P1c"))
    print(f"control (reader mutant): the twin comparison {'BROKE as required' if broke else 'DID NOT BREAK (the mask would hide a reader): the kit is blind'}")
    sys.exit(0 if broke else 1)
print("RESULT: " + ("P1 PASS" if not problems else "P1 STOP " + ",".join(problems)))
sys.exit(1 if problems else 0)
