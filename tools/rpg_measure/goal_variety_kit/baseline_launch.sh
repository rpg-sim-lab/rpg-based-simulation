#!/bin/bash
# NOT RUN by the author. Goal-variety baseline: the 3 gate worlds (tests/simulation_quality/rpg_gate/config.yaml:9-11) at seed 42, 5000 ticks, on a
# frozen git-archive of one pinned main sha (TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS). An S9 record and rpg-planner's HOST GO come first.
# Usage: MAIN_SHA=<full sha holding cognition_metrics> OUT=<new dir on /mnt/data2> KIT=<kit checkout> bash $KIT/tools/rpg_measure/goal_variety_kit/baseline_launch.sh
# Optional: GV_TICKS, GV_SEED, GV_WORLDS (space separated; for the short smoke run), SRC (repo to archive from).
# One process at a time, sequential. Writes only under $OUT. Nothing is deleted.
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${OUT:?}" "${KIT:?}" "${MAIN_SHA:?}"
SRC=${SRC:-/mnt/data/Working/rpg-based-simulation}
T=${GV_TICKS:-5000}; SEED=${GV_SEED:-42}
WORLDS=${GV_WORLDS:-"urban_political frontier_living_world crowded_frontier"}
TREE=$OUT/tree
[ -e "$OUT" ] && { echo "STOP: out dir exists: $OUT"; exit 9; }
git -C "$SRC" merge-base --is-ancestor "$MAIN_SHA" origin/main || { echo "STOP: $MAIN_SHA is not on origin/main"; exit 9; }
git -C "$SRC" cat-file -e "$MAIN_SHA:tools/rpg_measure/cognition_metrics.py" || { echo "STOP: $MAIN_SHA has no cognition_metrics.py"; exit 9; }
mkdir -p "$OUT/runs" "$OUT/control_empty" "$TREE"
gate() { rpg_host_gate || exit 9; f=$(df --output=avail -k /mnt/data2 | tail -1); [ "$f" -lt 3000000 ] && { echo "STOP: /mnt/data2 < 3 GB"; exit 15; }; return 0; }
treesnap() { echo "runs=[$(ls "$1/data/runs" 2>/dev/null | tr '\n' ' ')] pycache=$(find "$1" -name __pycache__ | wc -l)"; }
scope() { systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 "$@"; }
metrics() { (cd "$TREE" && PYTHONPATH=$TREE scope "$py" -B -m tools.rpg_measure.cognition_metrics "$@"); }
gate
git -C "$SRC" archive "$MAIN_SHA" | tar -x -C "$TREE" || { echo "STOP: archive failed"; exit 1; }
echo "MAIN_SHA $MAIN_SHA; kit $(git -C "$KIT" rev-parse HEAD); ticks $T seed $SEED; worlds: $WORLDS"
echo "== control (no src import): an empty run dir must fail in both the spy and the reader"
$py -I -B "$KIT/tools/rpg_measure/goal_variety_kit/baseline_spy.py" --check-only "$OUT/control_empty"; rc=$?; echo "spy check-only rc=$rc (required 4)"; [ $rc -eq 4 ] || exit 12
metrics --replay "$OUT/control_empty" --out "$OUT/control_out"; rc=$?; echo "reader rc=$rc (required 2)"; [ $rc -eq 2 ] || exit 12
for world in $WORLDS; do
  gate
  before=$(treesnap "$TREE"); touch "$OUT/.stamp_$world"; start=$(date +%s)
  o="$OUT/${world}_s${SEED}.json"
  SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$TREE scope timeout $(( T * 2 + 900 )) \
    bash -c "cd $TREE && $py -B $KIT/tools/rpg_measure/goal_variety_kit/baseline_spy.py $world $SEED $T $o --run-root $OUT/runs" > "${o%.json}.log" 2>&1
  rc=$?; echo "arm $world rc=$rc: $(tail -n 1 "${o%.json}.log" | cut -c1-200)"; [ $rc -ne 0 ] && { echo "STOP: arm rc=$rc ($world)"; exit 13; }
  after=$(treesnap "$TREE"); newer=$(find "$TREE" -newer "$OUT/.stamp_$world" -type f | head -3)
  echo "tree check $world: before {$before} after {$after} newer-files {${newer:-none}}"
  { [ "$before" != "$after" ] || [ -n "$newer" ]; } && { echo "STOP: the frozen tree changed during the arm"; exit 17; }
  run=$(ls -d "$OUT"/runs/gv_${world}_* | head -1)
  echo "arm $world: $(( $(date +%s) - start )) s, run $(basename "$run"), $(du -sh "$run" | cut -f1)"
  gate
  metrics --replay "$run" --state "$o.canonical.json.gz" --out "$OUT/metrics_$world" --label "$world s$SEED ${T}t"; rc=$?; echo "metrics $world rc=$rc"; [ $rc -ne 0 ] && exit 14
  sed -n '3p;/^## Class share/,/^## Movement purpose/p' "$OUT/metrics_$world/cognition_metrics.md"
done
echo "done: $OUT ($(du -sh "$OUT" | cut -f1))"
