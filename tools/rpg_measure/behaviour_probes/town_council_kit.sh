#!/bin/bash
# Item 8 stage 8d count kit: spy cells, BASE and HEAD, one at a time. Starts nothing without a GO reference.
#   town_council_kit.sh smoke "<GO>"   4 twin cells (crowded_frontier s42, 200 ticks, spy on/off, both arms); final hashes must match
#   town_council_kit.sh kit   "<GO>"   14 cells of 7,200 ticks, then summary.txt
# Run the copy of this file that `git show evidence/8d-town-council-kit:tools/rpg_measure/behaviour_probes/town_council_kit.sh` prints.
# `touch $R/STOP` stops between cells; a finished cell json is not run again.
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
BASE=1e60394daf559a64ab8b29db3ff80c1475c9986f HEAD=cd5fac2f3f15495f52b79de2418b19fcd598fc27
REPO=${REPO:-/data/vboxuser/Work/rpg-based-simulation} R=${R:-/data/vboxuser/8d-kit} BRANCH=evidence/8d-town-council-kit
MODE=${1:?smoke or kit} GO=${2:?needs the GO reference}
mkdir -p $R/cells $R/smoke $R/tmp; export TMPDIR=$R/tmp PYTHONHASHSEED=0
say(){ echo "$* $(date +%T)" | tee -a $R/status; }
KIT=$(git -C $REPO rev-parse --verify $BRANCH^{commit}) || { say "STOP: no $BRANCH"; exit 1; }
tree(){ # dir sha paths...
  local t=$1 sha=$2; shift 2
  [ -e $t/.complete-$sha ] && return 0
  [ -e $t ] && { say "STOP: $t exists and is not a complete $sha; give a new R"; exit 1; }
  mkdir -p $t && git -C $REPO archive $sha "$@" | tar -x -C $t && touch $t/.complete-$sha || { say "STOP: extract $sha"; exit 1; }
}
tree $R/trees/base $BASE; tree $R/trees/head $HEAD; tree $R/trees/kit-$KIT $KIT tools
K=$R/trees/kit-$KIT/tools/rpg_measure/behaviour_probes
cell(){ # arm world seed ticks out spies
  [ -e $R/STOP ] && { say "STOPPED before $5"; exit 0; }
  [ -s $5 ] && return 0
  local m=$(free -m | awk 'NR==2{print $7}') d=$(df -BG --output=avail /data | tail -1 | tr -dc 0-9)
  [ $m -ge 4200 ] && [ $d -ge 8 ] || { say "STOP: available $m MB (need 4200), disk $d G (need 8)"; exit 1; }
  ( cd $R/trees/$1 && PYTHONPATH=$R/trees/$1 systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout 5400 taskset -c 4-5 /usr/bin/time -f "seconds=%e peak_kb=%M" \
      python -B $K/cell_probe.py $2 $3 $4 $5 --spies "$6" --hash-every 100 > ${5%.json}.log 2>&1 )
  local rc=$?
  say "$(basename $5) rc=$rc $(grep -o 'seconds=.*' ${5%.json}.log) $(grep -o 'final_hash=.*' ${5%.json}.log)"
  [ $rc -eq 0 ] || { say "STOP: cell failed, read ${5%.json}.log"; exit 1; }
}
say "$MODE start base $BASE head $HEAD kit $KIT GO $GO"
case $MODE in
smoke)
  for a in base head; do
    cell $a crowded_frontier 42 200 $R/smoke/cells_${a}_crowded_frontier_s42.json town_council_counts
    cell $a crowded_frontier 42 200 $R/smoke/plain_${a}.json ""
  done
  python -I -B $K/town_council_kit_read.py $R/smoke $K/spies --twins | tee $R/smoke/summary.txt ;;
kit)
  for s in 42 123; do for w in crowded_frontier frontier_living_world urban_political; do for a in base head; do
    cell $a $w $s 7200 $R/cells/cells_${a}_${w}_s$s.json town_council_counts
  done; done; done
  for a in base head; do cell $a frontier_marches 42 7200 $R/cells/cells_${a}_frontier_marches_s42.json town_council_counts; done
  python -I -B $K/town_council_kit_read.py $R/cells $K/spies > $R/cells/summary.txt; say "summary rc=$? $R/cells/summary.txt" ;;
*) say "STOP: unknown mode $MODE"; exit 1 ;;
esac
say "$MODE ALLDONE"
