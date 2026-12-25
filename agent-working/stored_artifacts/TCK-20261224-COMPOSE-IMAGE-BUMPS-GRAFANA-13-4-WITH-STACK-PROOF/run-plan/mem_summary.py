"""Check 7: per container, max anon and anon+active_file against its limit, from cgroup_mem.csv (argv[1])."""
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
peak = {}
for r in rows:
    a, af = float(r["anon_mib"]), float(r["anon_mib"]) + float(r["active_file_mib"])
    p = peak.setdefault(r["container"], [0.0, 0.0, 0.0, r["limit_mib"], 0])
    p[0], p[1], p[2], p[4] = max(p[0], a), max(p[1], af), max(p[2], float(r["current_mib"])), p[4] + 1
print("container,limit_mib,anon_max,anon_plus_active_file_max,current_max,samples,af_pct_of_limit")
for n, (a, af, cur, lim, k) in sorted(peak.items()):
    pct = f"{100 * af / float(lim):.0f}" if lim != "max" else "-"
    print(f"{n},{lim},{a:.1f},{af:.1f},{cur:.1f},{k},{pct}")
