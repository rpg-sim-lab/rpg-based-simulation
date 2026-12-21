#!/bin/bash
cd /data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 TMPDIR=/data/vboxuser/r3a-prepush/tmp
D=/data/vboxuser/r3a-prepush; mkdir -p $D/tmp
python3 tools/sessions/disk_headroom.py > $D/disk.out 2>&1; echo "disk rc=$?" >> $D/summary
step() { n=$1; shift; echo "START $n $(date +%T)" >> $D/summary
  setsid systemd-run --user --scope --quiet -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3 "$@" > $D/$n.out 2>&1; echo "END $n rc=$? $(date +%T) :: $(tail -1 $D/$n.out | cut -c1-200)" >> $D/summary; }
P() { n=$1; shift; step $n python3 -m pytest "$@" -q -n 2 -p no:cacheprovider --basetemp=$D/tmp/$n --tb=short; }
P observability tests/unit/observability tests/observability -m "not slow"
P simq tests/simulation_quality -m "not slow"
P static_arch tests/static tests/architecture
mapfile -t F < <(ls tests/tools/test_*.py)
for i in 0 1 2 3; do C=(); for j in "${!F[@]}"; do [ $((j*4/${#F[@]})) = $i ] && C+=("${F[$j]}"); done; P tools$i "${C[@]}" -m "not slow"; done
P area tests/unit/engine tests/unit/world tests/unit/domains tests/unit/tools tests/integration/world -m "not slow"
P slow_mechanic tests/mechanic_scenarios -m slow
P slow_areas tests/unit/engine tests/unit/world tests/unit/domains tests/unit/tools tests/integration/world tests/architecture tests/tools -m slow
P slow_simq tests/simulation_quality -m slow
step code_health make code-health
step typecheck make typecheck-py
step docs_registry make docs-registry
step lint_imports make lint-imports
echo "PREPUSH DONE $(date +%T)" >> $D/summary
