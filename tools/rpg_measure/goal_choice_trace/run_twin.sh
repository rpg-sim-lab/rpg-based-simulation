#!/bin/bash
# Twin run for the goal-choice trace (rpg-implementer-3), v2 (v1 kept as run_twin.v1.sh: v2 adds the comparer self-test). Needs the lead's S9 on the shas below and rpg-planner's HOST GO. A frozen-tree read: one fresh `git archive` tree PER ARM, never reused.
# Usage: run_twin.sh <pinned branch head sha (full)> <world> <seed> <ticks>
# STOPs unless the worktree head is the pinned sha and clean, or the output dir exists, or the busy gate says 9, or /mnt/data2 has under 3G.
# Arms run one after the other (off first, then on), each in its own tree, frozen venv, python -B, PYTHONHASHSEED=0, MemoryMax 3G, no pytest.
# Writes only under $R/<world>_<seed>_<ticks>_<sha8>/ (trees, arm JSONs, .out files, compare.out). Deletes nothing (the trees and their data/runs go to the owner delete list).
set -u
K=/mnt/data2/rpg-measure/goal_choice_trace; W=/mnt/data2/rpg-wt/goal-choice-trace; PY=/mnt/data/venv-sync2/bin/python
PIN=${1:?pinned head sha}; WORLD=${2:?world}; SEED=${3:?seed}; TICKS=${4:?ticks}
[ "$(git -C "${W:?}" rev-parse HEAD)" = "$PIN" ] && [ -z "$(git -C "$W" status --porcelain)" ] || { echo "STOP: $W head is not $PIN or the tree is dirty"; exit 8; }
O=$K/${WORLD}_${SEED}_${TICKS}_${PIN:0:8}; [ -e "${O:?}" ] && { echo "STOP: $O exists"; exit 2; }
mkdir -p "$O"; ST=$O/status.txt; echo "twin $WORLD s$SEED ${TICKS}t on $PIN started $(date -Is)" > "$ST"
# v2: the positive control of the comparer runs first (no src, no run); STOP if any synthetic verdict is wrong
"$PY" -B "$K/compare_twin.py" --self-test > "$O/self_test.out" 2>&1; src=$?
echo "self-test rc=$src last: $(tail -1 "$O/self_test.out")" | tee -a "$ST"
[ $src -eq 0 ] || { echo "STOP: comparer self-test failed" | tee -a "$ST"; exit 7; }
. /mnt/data2/rpg-measure/lib/busy_gate.sh
gate() { rpg_host_gate || { echo "STOP gate rc 9 before $1" | tee -a "$ST"; exit 9; }; [ "$(df --output=avail -k /mnt/data2 | tail -1)" -lt 3000000 ] && { echo "STOP disk before $1" | tee -a "$ST"; exit 15; }; }
for ARM in off on; do
  gate "$ARM"
  T=$O/tree_$ARM; mkdir -p "${T:?}"; git -C "$W" archive "$PIN" | tar -x -C "$T"; echo "$PIN" > "$T/.archive_sha"
  [ -z "$(find "$T" -name __pycache__ -o -path "$T/data/runs/*" 2>/dev/null | head -1)" ] || { echo "STOP: $T has pycache or data/runs before the run" | tee -a "$ST"; exit 8; }
  ( cd "$T" && SIM_OBS_MODE= RPG_OBS_MODE= PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$T" systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout 5400 \
      "$PY" -B "$K/twin_kit.py" --world "$WORLD" --seed "$SEED" --ticks "$TICKS" --trace "$ARM" --out "$O/arm_$ARM.json" > "$O/arm_$ARM.out" 2>&1 )
  rc=$?; echo "arm $ARM rc=$rc bytes=$(wc -c < "$O/arm_$ARM.out") last: $(tail -1 "$O/arm_$ARM.out" | cut -c1-240)" | tee -a "$ST"
  [ $rc -eq 0 ] || { echo "STOP: arm $ARM failed" | tee -a "$ST"; exit $rc; }
done
"$PY" -B "$K/compare_twin.py" "$O/arm_off.json" "$O/arm_on.json" > "$O/compare.out" 2>&1; crc=$?
echo "compare rc=$crc last: $(tail -1 "$O/compare.out")" | tee -a "$ST"; echo "ended $(date -Is)" >> "$ST"; exit $crc
