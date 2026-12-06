#!/bin/bash
# NOT RUN by the author. Kit v6 profile arm driver (M1 item 4 S1). An S9 record and rpg-planner's HOST GO come first.
# Usage: OUT=<new dir on /mnt/data2> FIX_TREE=<fresh git-archive of the S1 head> KIT=<this kit checkout> bash $KIT/tools/rpg_measure/known_places_profile_launch.sh
# One arm: FIX only, frontier_living_world s42, 5000 ticks (PROF_TICKS to shorten), under cProfile. Tree check before and after (data/runs names, __pycache__ count, any file newer than a stamp): STOP exit 17.
# Writes only under $OUT (kernel run dirs go to $OUT/runs). Nothing is deleted.
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${OUT:?}" "${FIX_TREE:?}" "${KIT:?}"
[ -e "$OUT" ] && { echo "STOP: out dir exists: $OUT"; exit 9; }
rpg_host_gate || { echo "STOP: gate rc 9"; exit 9; }
f=$(df --output=avail -k /mnt/data2 | tail -1); [ "$f" -lt 3000000 ] && { echo "STOP: /mnt/data2 < 3 GB"; exit 15; }
mkdir -p "$OUT"
T=${PROF_TICKS:-5000}
snap() { echo "runs=[$(ls "$1/data/runs" 2>/dev/null | tr '\n' ' ')] pycache=$(find "$1" -name __pycache__ | wc -l)"; }
before=$(snap "$FIX_TREE"); touch "$OUT/.stamp"
SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$FIX_TREE systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout $(( T * 3 + 1800 )) \
  bash -c "cd $FIX_TREE && $py -B $KIT/tools/rpg_measure/known_places_profile_spy.py frontier_living_world 42 $T $OUT --run-root $OUT/runs" > "$OUT/profile_arm.log" 2>&1
rc=$?; [ $rc -ne 0 ] && { echo "STOP: profile arm rc=$rc"; tail -5 "$OUT/profile_arm.log"; exit 13; }
after=$(snap "$FIX_TREE"); newer=$(find "$FIX_TREE" -newer "$OUT/.stamp" -type f | head -3)
echo "tree check $FIX_TREE: before {$before} after {$after} newer-files {${newer:-none}}"
[ "$before" != "$after" ] || [ -n "$newer" ] && { echo "STOP: the frozen tree changed during the arm"; exit 17; }
$py -I -B "$KIT/tools/rpg_measure/known_places_profile_summary.py" "$OUT" ${STAGE2_MS:+--stage2-ms-per-tick $STAGE2_MS} | tee "$OUT/profile_summary.txt"
