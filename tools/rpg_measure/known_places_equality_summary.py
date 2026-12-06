"""Behaviour-equality reader for the known-places pair OLD vs NEW (M1 item 4 S1, TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES; kit v9). NOT RUN by its author. Standard library only.

OLD = da44fcff3 (writes on every last_seen_tick change; canonical dict always carries `known_places`), NEW = the S1 head with the refresh window (known_place_refresh_ticks 50) and the
emit-only-when-non-empty canonical dict. Both are FIX-style arms of known_places_twin_spy.py (mask 1 = every dict key `known_places` removed) with --places-out. BASE (main) is optional and
only gives the cost number.

Usage: python3 -I known_places_equality_summary.py <old.json> <new.json> [<base.json>] [--selfcheck]
PRE-REGISTERED rows (exit 1 on any STOP):
  E1  per-tick positions-and-actions trail equal (OLD vs NEW), first differing tick printed.
  E2  masked canonical hash equal at EVERY checkpoint (mask 1 and mask 2) and at the end. Births happen in both arms identically, so no pre-birth restriction.
  E3  field-level diff of the two masked canonical documents: exactly 0 differing paths (the newborn home_position rule is the same code in both arms).
  E4  control 2: the mask removed exactly the `known_places` keys present in each arm's UNMASKED data; NEW also holds exactly the entities with a NON-EMPTY known_places (empty memories emit no key).
  E5  what each entity REMEMBERS, compared as sets of (place_id, place_kind, position, seen_state) with last_seen_tick IGNORED: expected equal for every entity. Any difference is printed in full
      and is a STOP for rpg-planner to judge (a refresh window can change which place is evicted when an entity holds more than K of one kind; it is not auto-excused).
  E6  info only: ms per tick of OLD, NEW (and BASE), the percent differences, and the largest number of places of one kind held (K = 8).
--selfcheck (in memory, no files written): E5 must flag a dropped place, and a changed seen_state; it must NOT flag a changed last_seen_tick alone.
"""
import copy
import gzip
import json
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
selfcheck = "--selfcheck" in sys.argv
selfcheck_only = "--selfcheck-only" in sys.argv   # v10: the preflight, on a synthetic in-memory pair, before any arm runs (no files read)
if not selfcheck_only:
    old, new = json.load(open(args[0])), json.load(open(args[1]))
    base = json.load(open(args[2])) if len(args) > 2 else None
canon = lambda p: json.load(gzip.open(p + ".canonical.json.gz", "rt"))  # noqa: E731
places = lambda p: json.load(gzip.open(p + ".places.json.gz", "rt"))  # noqa: E731
problems = []


def _strip(rec):
    return (rec[0], rec[1], tuple(rec[2]), json.dumps(rec[4], sort_keys=True))


def _compare(po, pn):
    out = []
    for eid in sorted(set(po) | set(pn), key=int):
        if {_strip(r) for r in po.get(eid, [])} != {_strip(r) for r in pn.get(eid, [])}:
            out.append(eid)
    return out


if selfcheck_only:
    syn = {"1": [["building:1", "inn", [1.0, 2.0], 5, {"open": True, "serves": ["EAT"], "work_offered": False, "food_visible": True}],
                 ["node:2", "herb_patch", [3.0, 4.0], 7, {"open": True, "serves": [], "work_offered": False, "food_visible": True}]]}
    bad_cases = []
    for name, mutate, flag in (("drop one place", lambda m: m["1"].pop(), True),
                               ("change a seen_state", lambda m: m["1"][0][4].__setitem__("open", False), True),
                               ("change last_seen_tick only", lambda m: m["1"][0].__setitem__(3, 999), False),
                               ("identical", lambda m: None, False)):
        m = copy.deepcopy(syn)
        mutate(m)
        got = bool(_compare(syn, m))
        print(f"preflight selfcheck {name}: flagged={got} (required {flag}): {'ok' if got == flag else 'BAD'}")
        if got != flag:
            bad_cases.append(name)
    print("PREFLIGHT " + ("PASS" if not bad_cases else "FAIL " + ",".join(bad_cases)))
    sys.exit(1 if bad_cases else 0)

# E1
to, tn = old["tick_rows_trail"], new["tick_rows_trail"]
first = next((i + 1 for i, (a, b) in enumerate(zip(to, tn)) if a != b), None)
print(f"E1 positions/actions trail: {len(to)} vs {len(tn)} ticks; first differing tick: {first}")
if first is not None or len(to) != len(tn):
    problems.append("E1")

# E2
bad1 = [t for t in old["checkpoints"] if old["checkpoints"][t] != new["checkpoints"].get(t)]
bad2 = [t for t in old["checkpoints_mask2"] if old["checkpoints_mask2"][t] != new["checkpoints_mask2"].get(t)]
print(f"E2 masked hash: {len(old['checkpoints'])} checkpoints (mask 1) differing at {bad1[:5] or 'none'}; mask 2 differing at {bad2[:5] or 'none'}; final OLD {old['final_hash_masked_or_plain'][:16]} NEW {new['final_hash_masked_or_plain'][:16]}")
if bad1 or bad2 or old["final_hash_masked_or_plain"] != new["final_hash_masked_or_plain"]:
    problems.append("E2")


# E3
def flat(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from flat(v, f"{path}/{k}")
    elif isinstance(d, list):
        yield path, json.dumps(d, sort_keys=True)
    else:
        yield path, d


fo, fn = dict(flat(canon(args[0]))), dict(flat(canon(args[1])))
diff = sorted(p for p in set(fo) | set(fn) if fo.get(p, "<absent>") != fn.get(p, "<absent>"))
print(f"E3 field-level diff of the masked canonical data: {len(diff)} differing paths (must be 0)")
for p in diff[:20]:
    print(f"   {p}: OLD {fo.get(p, '<absent>')!r} NEW {fn.get(p, '<absent>')!r}")
if diff:
    problems.append("E3")

# E4
ok_old = old["mask_removed_keys"] == old["unmasked_known_places_keys"]
ok_new = new["mask_removed_keys"] == new["unmasked_known_places_keys"] == new["entities_with_nonempty_known_places"]
print(f"E4 control 2: OLD removed {old['mask_removed_keys']} keys of {old['unmasked_known_places_keys']} present: {'ok' if ok_old else 'BAD'}; NEW removed {new['mask_removed_keys']} of {new['unmasked_known_places_keys']} present, entities with non-empty known_places {new['entities_with_nonempty_known_places']}: {'ok' if ok_new else 'BAD'}")
if not (ok_old and ok_new):
    problems.append("E4")


# E5
def strip(rec):
    return (rec[0], rec[1], tuple(rec[2]), json.dumps(rec[4], sort_keys=True))


def compare(po, pn):
    out = []
    for eid in sorted(set(po) | set(pn), key=int):
        so, sn = {strip(r) for r in po.get(eid, [])}, {strip(r) for r in pn.get(eid, [])}
        if so != sn:
            out.append((eid, sorted(so - sn), sorted(sn - so)))
    return out


po, pn = places(args[0]), places(args[1])
bad = compare(po, pn)
print(f"E5 remembered places (set of place_id, place_kind, position, seen_state; last_seen_tick ignored): {len(po)} OLD entities and {len(pn)} NEW entities hold some; entities that differ: {len(bad)}")
for eid, only_old, only_new in bad[:10]:
    print(f"   entity {eid}: only in OLD {only_old}; only in NEW {only_new}")
if bad:
    problems.append("E5")
if selfcheck:
    def case(name, mutate, expect_flag):
        m = copy.deepcopy(pn)
        mutate(m)
        got = bool(compare(po, m))
        print(f"selfcheck {name}: flagged={got} (required {expect_flag}): {'ok' if got == expect_flag else 'BAD'}")
        if got != expect_flag:
            problems.append("SELFCHECK")
    eid0 = next(iter(po))
    case("drop one place", lambda m: m[eid0].pop(), True)
    case("change a seen_state", lambda m: m[eid0][0][4].__setitem__("open", not m[eid0][0][4].get("open", True)), True)
    case("change last_seen_tick only", lambda m: m[eid0][0].__setitem__(3, m[eid0][0][3] + 999), False)

# E6
def line(name, d):
    return f"{name} {d['ms_per_tick']:.3f} ms/tick"


msg = f"E6 info: {line('OLD', old)}; {line('NEW', new)}; NEW vs OLD {100.0 * (new['ms_per_tick'] / old['ms_per_tick'] - 1):+.1f}%"
if base:
    msg += f"; {line('BASE (main)', base)}; NEW vs BASE {100.0 * (new['ms_per_tick'] / base['ms_per_tick'] - 1):+.1f}%; OLD vs BASE {100.0 * (old['ms_per_tick'] / base['ms_per_tick'] - 1):+.1f}%"
print(msg + " (single run per arm; a flag, not a verdict)")
print(f"E6 info: most places of one kind held by one entity (K = 8): OLD {old['p2_f4_max_places_of_one_kind_per_entity']} NEW {new['p2_f4_max_places_of_one_kind_per_entity']}")
print("RESULT: " + ("EQUAL" if not problems else "STOP " + ",".join(problems)))
sys.exit(1 if problems else 0)
