"""Reader of the known-places profile arm (kit v6). NOT RUN by its author. Standard library only (pstats).

Usage: python3 -I known_places_profile_summary.py <profile_out dir> [--stage2-ms-per-tick BASE FIX]
Prints SHARES, never absolute milliseconds (cProfile inflates them). Buckets, named BEFORE the run (README_known_places_twin.md, "Profile arm"), all by function name in src/engine/known_places.py:
  writer phase    = KnownPlacesPhase.apply (cumulative)
  (a) scan        = perceive_places + arrival_places (cumulative; includes the sense gate, the spatial queries and the sign builders they call)
        of which signs = building_sign + node_sign + carcass_sign (cumulative, called from the scan; printed as a sub-line, not added)
  (b) write       = remember_all (cumulative; remember: the bound, replace by place_id, eviction) 
  (c) canonical   = KnownPlace.to_canonical_dict + PlaceSign.to_canonical_dict (cumulative; the cost the new field adds to every canonical dict, charged in the kernel's hash path OUTSIDE the phase)
Shares of: the total tick (v8: the sum of tottime over all functions) and of fused_strategic_pass (cumulative, the same pass kept as a yardstick). Also the top 25 by tottime overall, the top 10 by tottime inside
the writer (the functions reachable from KnownPlacesPhase.apply through the profile's caller edges; a function shared with other callers is counted whole: an upper bound), and the un-profiled ms/tick of stage 2
(BASE, FIX) given on the command line, as context only.
"""
import json
import pstats
import sys
from pathlib import Path

d = Path(sys.argv[1])
st = pstats.Stats(str(d / "profile.pstats"))
rows = st.stats   # (file, line, name) -> (cc, nc, tt, ct, callers)


def class_spans(path, names):
    """(start, end) line spans of the named classes in a source file (read from the tree the profile ran on; the pstats keys carry its path)."""
    import ast
    try:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    except OSError:
        return []
    return [(n.lineno, n.end_lineno) for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name in names]


# v8: the denominator is the sum of tottime over ALL functions (= the profiled loop time, within a few %), NOT the cumulative of `tick_once`: in the FLW 5000 t profile that entry's cumulative was 2238.7 s
# against a profiled wall of 1083 s (the entry has 30 unrelated callers: cProfile re-entrancy), so every share taken from it was about 2.1x too small.
tick = sum(v[2] for v in rows.values())
fused = sum(v[3] for k, v in rows.items() if "fused_strategic_pass" in k[2])
phase = sum(v[3] for k, v in rows.items() if "known_places.py" in k[0] and k[2] in ("apply", "KnownPlacesPhase.apply"))
a_scan = sum(v[3] for k, v in rows.items() if "known_places.py" in k[0] and k[2] in ("perceive_places", "arrival_places"))
a_sign = sum(v[3] for k, v in rows.items() if "known_places.py" in k[0] and k[2] in ("building_sign", "node_sign", "carcass_sign"))
b_write = sum(v[3] for k, v in rows.items() if "known_places.py" in k[0] and k[2] in ("remember_all",))
c_canon = 0.0
for k, v in rows.items():
    if k[0].endswith("src/core/cognition.py") and k[2] in ("to_canonical_dict", "KnownPlace.to_canonical_dict", "PlaceSign.to_canonical_dict"):
        if any(a <= k[1] <= b for a, b in class_spans(k[0], ("KnownPlace", "PlaceSign"))):
            c_canon += v[3]
print(f"profile: {d / 'profile.pstats'}; run: {json.loads((d / 'profile_run.json').read_text())}")


def share(label, x, base, base_name):
    print(f"  {label:<46} {100.0 * x / base:6.2f}% of {base_name}" if base else f"  {label:<46} (no {base_name} found)")


print("SHARES (cumulative; bucket names in the README):")
for lbl, val in (("writer phase (KnownPlacesPhase.apply)", phase), ("(a) scan (perceive_places + arrival_places)", a_scan), ("      of which signs (building/node/carcass_sign)", a_sign),
                 ("(b) write (remember_all)", b_write), ("(c) canonical (KnownPlace/PlaceSign.to_canonical_dict; outside the phase)", c_canon)):
    share(lbl, val, tick, "the profiled time (sum of tottime)")
    share(lbl, val, fused, "fused_strategic_pass")
print(f"  total tick cumulative found: {'yes' if tick else 'NO'}; fused_strategic_pass found: {'yes' if fused else 'NO'}")
print("TOP 25 by tottime overall (share of the sum of tottime):")
tot = sum(v[2] for v in rows.values())
for k, v in sorted(rows.items(), key=lambda kv: -kv[1][2])[:25]:
    print(f"  {100.0 * v[2] / tot:6.2f}%  {k[2]}  ({Path(k[0]).name}:{k[1]})  calls {v[1]}")
# the writer closure through caller edges
callees = {}
for k, v in rows.items():
    for caller in v[4]:
        callees.setdefault(caller, set()).add(k)
roots = [k for k in rows if "known_places.py" in k[0] and k[2] in ("apply", "KnownPlacesPhase.apply")]
seen, stack = set(roots), list(roots)
while stack:
    for c in callees.get(stack.pop(), ()):
        if c not in seen:
            seen.add(c)
            stack.append(c)
print(f"TOP 10 by tottime inside the writer ({len(seen)} functions reachable from KnownPlacesPhase.apply; shared functions counted whole: an upper bound):")
for k in sorted(seen, key=lambda k: -rows[k][2])[:10]:
    print(f"  {100.0 * rows[k][2] / tot:6.2f}%  {k[2]}  ({Path(k[0]).name}:{k[1]})  calls {rows[k][1]}")
if "--stage2-ms-per-tick" in sys.argv:
    i = sys.argv.index("--stage2-ms-per-tick")
    print(f"context (un-profiled, stage 2, frontier_living_world s42 5000 t): BASE {sys.argv[i + 1]} ms/tick, FIX {sys.argv[i + 2]} ms/tick")
