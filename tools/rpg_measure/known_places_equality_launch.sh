#!/bin/bash
# NOT RUN by the author (kit v9). Behaviour-equality pair for M1 item 4 S1: OLD (da44fcff3) vs NEW (the S1 head with the refresh window), plus a BASE (main) arm for the cost number. An S9 record on #1045
# and rpg-planner's HOST GO come first (kit change: S9 amended).
# Usage: OUT=<new dir on /mnt/data2> OLD_TREE=<fresh git-archive of da44fcff3> NEW_TREE=<fresh git-archive of the head> BASE_TREE=<fresh git-archive of main> KIT=<kit checkout> bash $KIT/tools/rpg_measure/known_places_equality_launch.sh
# One world, frontier_living_world seed 42, EQ_TICKS (default 5000), one process at a time, sequential: OLD, NEW, BASE. Writes only under $OUT. Nothing is deleted.
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${OUT:?}" "${OLD_TREE:?}" "${NEW_TREE:?}" "${BASE_TREE:?}" "${KIT:?}"
[ -e "$OUT" ] && { echo "STOP: out dir exists: $OUT"; exit 9; }
mkdir -p "$OUT/runs"
echo "== preflight (synthetic, in memory, before any arm):"; $py -I -B "$KIT/tools/rpg_measure/known_places_equality_summary.py" --selfcheck-only || { echo "STOP: the equality reader failed its preflight"; exit 11; }
gate() { rpg_host_gate || exit 9; f=$(df --output=avail -k /mnt/data2 | tail -1); [ "$f" -lt 3000000 ] && { echo "STOP: /mnt/data2 < 3 GB"; exit 15; }; return 0; }
treesnap() { echo "runs=[$(ls "$1/data/runs" 2>/dev/null | tr '\n' ' ')] pycache=$(find "$1" -name __pycache__ | wc -l)"; }
arm() { # tree out
  local tree=$1 o=$2 t=${EQ_TICKS:-5000}
  gate
  local before; before=$(treesnap "$tree"); touch "$OUT/.stamp_$$"
  SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$tree systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout $(( t * 2 + 900 )) \
    bash -c "cd $tree && $py -B $KIT/tools/rpg_measure/known_places_twin_spy.py frontier_living_world 42 $t $o --run-root $OUT/runs --places-out $o.places.json.gz" > "${o%.json}.log" 2>&1
  local rc=$?; [ $rc -ne 0 ] && { echo "STOP: arm rc=$rc ($tree)"; exit 13; }
  local after newer; after=$(treesnap "$tree"); newer=$(find "$tree" -newer "$OUT/.stamp_$$" -type f | head -3)
  echo "tree check $tree: before {$before} after {$after} newer-files {${newer:-none}}"
  [ "$before" != "$after" ] || [ -n "$newer" ] && { echo "STOP: the frozen tree changed during the arm"; exit 17; }
  return 0
}
arm "$OLD_TREE" "$OUT/old.json"
arm "$NEW_TREE" "$OUT/new.json"
arm "$BASE_TREE" "$OUT/base.json"
echo "== selfcheck (in memory):"; $py -I -B "$KIT/tools/rpg_measure/known_places_equality_summary.py" "$OUT/old.json" "$OUT/new.json" "$OUT/base.json" --selfcheck; echo "equality_rc=$?"
