#!/bin/bash
# The smoke run of the goal-variety baseline kit: step 0 syntax checks (gated, nothing is written), then baseline_launch.sh for one world, 200 ticks.
# Usage: MAIN_SHA=<full sha> OUT=<new dir on /mnt/data2> KIT=<kit checkout> bash $KIT/tools/rpg_measure/goal_variety_kit/baseline_smoke.sh
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${OUT:?}" "${KIT:?}" "${MAIN_SHA:?}"
K=$KIT/tools/rpg_measure/goal_variety_kit
rpg_host_gate || exit 9
echo "== step 0: syntax (bash -n and ast.parse read only)"
bash -n "$K/baseline_launch.sh"; rc=$?; echo "bash -n launcher rc=$rc"; [ $rc -eq 0 ] || exit 11
$py -I -B -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" "$K/baseline_spy.py"; rc=$?; echo "ast spy rc=$rc"; [ $rc -eq 0 ] || exit 11
GV_TICKS=200 GV_WORLDS=frontier_living_world PY=$py bash "$K/baseline_launch.sh"
