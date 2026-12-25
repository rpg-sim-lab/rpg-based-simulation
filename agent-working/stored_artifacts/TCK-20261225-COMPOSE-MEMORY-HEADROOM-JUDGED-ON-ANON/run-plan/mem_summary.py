"""Per container, from cgroup_mem.csv (argv[1]): anon peak, anon+active_file peak, file share, memory.events, verdict.

The verdict applies docs/runbooks/memory-limits.md.
"""
import csv
import math
import sys

MARGIN, RAISE, STEP_MIB = 1.5, 2.0, 64

rows: dict[str, list[dict[str, str]]] = {}
with open(sys.argv[1], newline="") as handle:
    for row in csv.DictReader(handle):
        rows.setdefault(row["container"], []).append(row)

print("container,limit_mib,samples,first_utc,last_utc,anon_peak,anon_af_peak,file_share_at_af_peak_pct,current_peak,"
      "high_first,high_last,max_first,max_last,oom_last,oom_kill_delta,limit_over_anon,verdict")
for name, series in sorted(rows.items()):
    first, last = series[0], series[-1]
    anon = max(float(r["anon_mib"]) for r in series)
    top = max(series, key=lambda r: float(r["anon_mib"]) + float(r["active_file_mib"]))
    with_cache = float(top["anon_mib"]) + float(top["active_file_mib"])
    share = 100 * float(top["active_file_mib"]) / with_cache if with_cache else 0.0
    current = max(float(r["current_mib"]) for r in series)
    # Counted from 0 (cgroup creation), so a kill before the first sample is not lost.
    kills = max(int(r["ev_oom_kill"]) for r in series)
    limit = first["limit_mib"]
    if limit == "max":
        ratio, verdict = "-", "no limit"
    else:
        ratio = f"{float(limit) / anon:.2f}" if anon else "-"
        if kills == 0 and float(limit) >= MARGIN * anon:
            verdict = "enough"
        else:
            verdict = f"raise to {math.ceil(RAISE * anon / STEP_MIB) * STEP_MIB}"
            if kills:
                verdict += " (oom_kill seen: the anon peak may be cut off by the limit)"
    print(f"{name},{limit},{len(series)},{first['utc']},{last['utc']},{anon:.1f},{with_cache:.1f},{share:.0f},{current:.1f},"
          f"{first['ev_high']},{last['ev_high']},{first['ev_max']},{last['ev_max']},{last['ev_oom']},{kills},{ratio},{verdict}")
