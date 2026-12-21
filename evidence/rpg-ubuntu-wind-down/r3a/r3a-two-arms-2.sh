#!/bin/bash
# CONTROL then R3A, each: pilot then run. R3A starts only when check() passes on CONTROL.
F=swamp_border_world_seed42_200t,urban_political_seed42_1000t,urban_political_seed42_500t,urban_political_seed123_500t,urban_political_seed123_1000t,sandbox_world_seed42_2000t,hero_guild_routing_seed42_500t
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
export HRR_REPO=/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu HRR_KIT_COMMIT=0ac83f2f3 HRR_OFFSETS=0 HRR_FULL_KEYS=$F
L=/data/vboxuser/r3a-two-arms-2.log
arm() { # name base root goref
  export HRR_BASE=$2 HRR_ROOT=$3 TMPDIR=$3-tmp; mkdir -p "$TMPDIR"
  echo "== $1 pilot $(date +%T) base $2" >> $L
  bash /data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin/launch.sh pilot "$4" >> $L 2>&1 || { echo "STOP $1 pilot rc=$? $(date +%T)" >> $L; return 1; }
  echo "== $1 run $(date +%T)" >> $L
  bash /data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin/launch.sh run "$4" >> $L 2>&1; echo "== $1 done rc=$? $(date +%T)" >> $L
  check "$1" "$3/out"
}
check() { # name outdir: 137 OK cells, 0 VOID, sealed, tests stage whole
  /usr/bin/python3 -I -B - "$1" "$2" >> $L 2>&1 <<'PY'
import glob, json, os, sys
name, out = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for f in glob.glob(out + "/rows_w*.jsonl") for l in open(f) if l.strip()]
bad = []
if len(rows) != 137 or len({r["cell"] for r in rows}) != 137: bad.append(f"rows {len(rows)} != 137")
void = [r["cell"] for r in rows if r.get("verdict") != "OK"]
if void: bad.append(f"not OK: {void}")
for f in ("SHA256SUMS", "STATUS"):
    if not os.path.isfile(f"{out}/{f}"): bad.append(f"missing {f}")
if os.path.exists(out + "/ABORT"): bad.append("ABORT marker")
try:
    t = json.load(open(out + "/tests.json"))
    if t["collect_rc"] != 0 or not t["collected"] or t["collected"] != t["ran_outcomes"]: bad.append(f"tests collect_rc {t['collect_rc']} collected {t['collected']} ran {t['ran_outcomes']}")
    if t["internal_error"]: bad.append("INTERNALERROR")
    if not (t["tree_ok_before"] and t["tree_ok_after"]): bad.append("tests tree changed")
    if any(not p.startswith("FAIL ") for p in t["problems"]): bad.append(f"non-FAIL test problem: {t['problems']}")
except Exception as e:
    bad.append(f"tests.json: {e!r}")
print(f"CHECK {name}: {'PASS' if not bad else 'STOP ' + '; '.join(bad)}")
sys.exit(1 if bad else 0)
PY
}
arm CONTROL c06874b56b3cff0ac813949b4d23bb8983ad0d2d /data/vboxuser/r3a-control-2 "rpg-planner-ubuntu R3a CONTROL arm GO 2026-12-20" || { echo "STOP after CONTROL $(date +%T)" >> $L; exit 1; }
arm R3A 75ec9efbd7611c501d25a4c5ab09f6ec04391bbe /data/vboxuser/r3a-r3a-arm-2 "rpg-planner-ubuntu R3a R3A arm GO 2026-12-20"
echo "ALL DONE $(date +%T)" >> $L
