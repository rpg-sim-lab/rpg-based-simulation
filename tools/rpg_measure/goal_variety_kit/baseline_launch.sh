#!/bin/bash
# NOT RUN by the author. A2 baseline: the 3 gate worlds at seed 42, 5000 ticks (tests/simulation_quality/rpg_gate/config.yaml lines 9-11; the ticket asks for s42 only), on a frozen tree.
# An S9 record on #1045 and rpg-planner's HOST GO come first.
# Usage: OUT=<new dir on /mnt/data2> TREE=<fresh git-archive of the pinned main sha> KIT=<kit checkout> TOOLS=<checkout holding tools/rpg_measure/cognition_metrics.py> bash $KIT/tools/rpg_measure/goal_variety_kit/baseline_launch.sh
# One process at a time, sequential. Writes only under $OUT. Nothing is deleted.
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${OUT:?}" "${TREE:?}" "${KIT:?}" "${TOOLS:?}"
T=${GV_TICKS:-5000}; SEED=${GV_SEED:-42}
[ -e "$OUT" ] && { echo "STOP: out dir exists: $OUT"; exit 9; }
mkdir -p "$OUT/runs" "$OUT/control_empty"
gate() { rpg_host_gate || exit 9; f=$(df --output=avail -k /mnt/data2 | tail -1); [ "$f" -lt 3000000 ] && { echo "STOP: /mnt/data2 < 3 GB"; exit 15; }; return 0; }
treesnap() { echo "runs=[$(ls "$1/data/runs" 2>/dev/null | tr '\n' ' ')] pycache=$(find "$1" -name __pycache__ | wc -l)"; }
echo "== control (no src import): an empty run dir must fail in both the spy and the reader"
gate
$py -I -B "$KIT/tools/rpg_measure/goal_variety_kit/baseline_spy.py" --check-only "$OUT/control_empty"; echo "spy check-only rc=$? (required 4)"
PYTHONPATH=$TOOLS $py -B -m tools.rpg_measure.cognition_metrics --replay "$OUT/control_empty" --out "$OUT/control_out"; echo "reader rc=$? (required 2)"
for world in urban_political frontier_living_world crowded_frontier; do
  gate
  before=$(treesnap "$TREE"); touch "$OUT/.stamp_$world"
  o="$OUT/${world}_s${SEED}.json"
  SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$TREE systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout $(( T * 2 + 900 )) \
    bash -c "cd $TREE && $py -B $KIT/tools/rpg_measure/goal_variety_kit/baseline_spy.py $world $SEED $T $o --run-root $OUT/runs" > "${o%.json}.log" 2>&1
  rc=$?; echo "arm $world rc=$rc: $(tail -n 1 "${o%.json}.log" | cut -c1-200)"; [ $rc -ne 0 ] && { echo "STOP: arm rc=$rc ($world)"; exit 13; }
  after=$(treesnap "$TREE"); newer=$(find "$TREE" -newer "$OUT/.stamp_$world" -type f | head -3)
  echo "tree check $world: before {$before} after {$after} newer-files {${newer:-none}}"
  { [ "$before" != "$after" ] || [ -n "$newer" ]; } && { echo "STOP: the frozen tree changed during the arm"; exit 17; }
  run=$(ls -d "$OUT"/runs/gv_${world}_* | head -1)
  gate
  PYTHONPATH=$TOOLS $py -B -m tools.rpg_measure.cognition_metrics --replay "$run" --state "$o.canonical.json.gz" --out "$OUT/metrics_$world" --label "$world s$SEED ${T}t"; echo "metrics $world rc=$?"
done
echo "done: $OUT"
