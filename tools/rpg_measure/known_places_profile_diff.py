"""BASE-versus-FIX profile attribution (kit v7; M1 item 4 S1). NOT RUN by its author. Standard library only (pstats).

Usage: python3 -I known_places_profile_diff.py <BASE profile.pstats> <FIX profile.pstats>
For each function the owner question names, prints in each arm: call count, tottime seconds, tottime as a share of the arm's profiled total (sum of tottime over all functions = the profiled loop time; v7 used the cumulative of `tick_once`, 2.1x the wall in the FIX profile, which made every share about 2x too small; the profile reader uses the same
denominator), and the FIX-BASE delta of each. Then ONE line: the sum of the tottime deltas of these functions as a share of the FIX-BASE difference of the two profiled totals. cProfile inflates
absolute seconds in both arms alike; the line is a ratio of two profiled differences, an attribution, not a measured cost. A function not found in an arm prints as `not found` (counted as 0 and said so).
Matching: file BASENAME, function name and, where given, the line number (the two trees' files for these functions are identical at those lines; a differing line prints `not found` for that arm, never a guess).
The functions: _clean_for_json (replay_sink.py:35); the genexprs of fingerprint.py at :25, :192 and :227; _strategic_identity (fingerprint.py:180); enum __format__ (:1311) and __str__ (:1279);
dataclasses _asdict_inner (:1410) and fields (:1356); apply.py replace (:9); dataclasses _replace (:1647).
"""
import pstats
import sys
from pathlib import Path

WANTED = [
    ("replay_sink.py", "_clean_for_json", 35),
    ("fingerprint.py", "<genexpr>", 25),
    ("fingerprint.py", "<genexpr>", 192),
    ("fingerprint.py", "<genexpr>", 227),
    ("fingerprint.py", "_strategic_identity", 180),
    ("enum.py", "__format__", 1311),
    ("enum.py", "__str__", 1279),
    ("dataclasses.py", "_asdict_inner", 1410),
    ("dataclasses.py", "fields", 1356),
    ("apply.py", "replace", 9),
    ("dataclasses.py", "_replace", 1647),
]


def load(path):
    rows = pstats.Stats(path).stats
    tick = sum(v[2] for v in rows.values())   # v8: sum of tottime (= the profiled loop time), not the cumulative of tick_once (2238.7 s against a 1083 s wall in the FIX profile: re-entrancy)
    return rows, tick


def pick(rows, base, name, line):
    hits = [v for k, v in rows.items() if Path(k[0]).name == base and k[2] == name and k[1] == line]
    return (sum(v[1] for v in hits), sum(v[2] for v in hits), True) if hits else (0, 0.0, False)


b_rows, b_tick = load(sys.argv[1])
f_rows, f_tick = load(sys.argv[2])
print(f"BASE profiled total (sum of tottime): {'yes' if b_tick else 'NO'}; FIX: {'yes' if f_tick else 'NO'} (profiled seconds are inflated; shares and the ratio below are what matter)")
print(f"{'function':<44}{'calls B':>13}{'calls F':>13}{'tt B s':>9}{'tt F s':>9}{'share B':>9}{'share F':>9}{'d share':>9}{'d tt s':>9}")
total_delta = 0.0
for base, name, line in WANTED:
    cb, tb, okb = pick(b_rows, base, name, line)
    cf, tf, okf = pick(f_rows, base, name, line)
    sb = 100.0 * tb / b_tick if b_tick else 0.0
    sf = 100.0 * tf / f_tick if f_tick else 0.0
    total_delta += tf - tb
    note = "" if okb and okf else f"  [{'BASE' if not okb else ''}{' ' if not okb and not okf else ''}{'FIX' if not okf else ''} not found]"
    print(f"{base + ':' + name + ':' + str(line):<44}{cb:>13}{cf:>13}{tb:>9.1f}{tf:>9.1f}{sb:>8.2f}%{sf:>8.2f}%{sf - sb:>+8.2f}%{tf - tb:>+9.1f}{note}")
diff_tick = f_tick - b_tick
print(f"ATTRIBUTION: the sum of these functions' tottime deltas is {total_delta:+.1f} s of a FIX-BASE difference in profiled total (sum of tottime) of {diff_tick:+.1f} s "
      f"= {100.0 * total_delta / diff_tick:.1f}% of the difference" if diff_tick else "ATTRIBUTION: the two profiled totals are equal or missing; no ratio")
