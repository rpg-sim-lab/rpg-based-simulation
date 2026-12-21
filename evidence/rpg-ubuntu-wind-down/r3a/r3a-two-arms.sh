#!/bin/bash
# CONTROL then R3A, each: pilot then run. Stops (no run) when a pilot gate refuses.
F=swamp_border_world_seed42_200t,urban_political_seed42_1000t,urban_political_seed42_500t,urban_political_seed123_500t,urban_political_seed123_1000t,sandbox_world_seed42_2000t,hero_guild_routing_seed42_500t
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
export HRR_REPO=/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu HRR_KIT_COMMIT=0ac83f2f3 HRR_OFFSETS=0 HRR_FULL_KEYS=$F
L=/data/vboxuser/r3a-two-arms.log
arm() { # name base root goref
  export HRR_BASE=$2 HRR_ROOT=$3 TMPDIR=$3-tmp; mkdir -p "$TMPDIR"
  echo "== $1 pilot $(date +%T) base $2" >> $L
  bash /data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin/launch.sh pilot "$4" >> $L 2>&1 || { echo "STOP $1 pilot rc=$? $(date +%T)" >> $L; return 1; }
  echo "== $1 run $(date +%T)" >> $L
  bash /data/vboxuser/r3a-kit-build2/tools/rpg_measure/r3a_simq_repin/launch.sh run "$4" >> $L 2>&1; echo "== $1 done rc=$? $(date +%T)" >> $L
}
arm CONTROL d7d6e82437a21991468de0f946c4086acbb6552c /data/vboxuser/r3a-control "rpg-planner-ubuntu R3a CONTROL arm GO 2026-12-17" || exit 1
arm R3A 4e3a81040050122785747fbea911ffa6f9cc958a /data/vboxuser/r3a-r3a-arm "rpg-planner-ubuntu R3a R3A arm GO 2026-12-17"
echo "ALL DONE $(date +%T)" >> $L
