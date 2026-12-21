#!/bin/bash
# Follow-up to r3a-two-arms-2.sh, whose check() counts rows_w* (pilot cells are never there). Waits for its stop, re-checks CONTROL, then runs R3A.
F=swamp_border_world_seed42_200t,urban_political_seed42_1000t,urban_political_seed42_500t,urban_political_seed123_500t,urban_political_seed123_1000t,sandbox_world_seed42_2000t,hero_guild_routing_seed42_500t
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
export HRR_REPO=/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu HRR_KIT_COMMIT=0ac83f2f3 HRR_OFFSETS=0 HRR_FULL_KEYS=$F
OLD=/data/vboxuser/r3a-two-arms-2.log
L=/data/vboxuser/r3a-followup.log
PY=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
KIT=/data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin
ROOT=/data/vboxuser/r3a-r3a-arm-2
REF="rpg-planner-ubuntu R3a R3A arm GO 2026-12-20"
echo "ARMED $(date +%T)" >> $L
until grep -q '^STOP after CONTROL' $OLD; do
  grep -q '^== R3A pilot' $OLD && { echo "old chain started R3A itself: nothing to do $(date +%T)" >> $L; exit 0; }
  pgrep -f '^bash /data/vboxuser/r3a-two-arms-2.sh' >/dev/null || { sleep 5; grep -q '^STOP after CONTROL\|^== R3A pilot' $OLD || { echo "STOP old chain gone without a stop line $(date +%T)" >> $L; exit 1; }; }
  sleep 20
done
grep -q '^== R3A pilot' $OLD && { echo "old chain started R3A itself: nothing to do" >> $L; exit 0; }
check() { HRR_BASE=$2 $PY -B /data/vboxuser/r3a-check.py "$1" "$3/out" 137 >> $L 2>&1; }
check CONTROL c06874b56b3cff0ac813949b4d23bb8983ad0d2d /data/vboxuser/r3a-control-2 || { echo "STOP after CONTROL check $(date +%T)" >> $L; exit 1; }
[ -e $ROOT ] && { echo "STOP $ROOT exists $(date +%T)" >> $L; exit 1; }
export HRR_BASE=75ec9efbd7611c501d25a4c5ab09f6ec04391bbe HRR_ROOT=$ROOT TMPDIR=$ROOT-tmp; mkdir -p "$TMPDIR"
echo "== R3A pilot $(date +%T) base $HRR_BASE" >> $L
bash $KIT/launch.sh pilot "$REF" >> $L 2>&1 || { echo "STOP R3A pilot rc=$? $(date +%T)" >> $L; exit 1; }
echo "== R3A run $(date +%T)" >> $L
bash $KIT/launch.sh run "$REF" >> $L 2>&1; echo "== R3A done rc=$? $(date +%T)" >> $L
check R3A "$HRR_BASE" $ROOT
echo "ALL DONE rc=$? $(date +%T)" >> $L
