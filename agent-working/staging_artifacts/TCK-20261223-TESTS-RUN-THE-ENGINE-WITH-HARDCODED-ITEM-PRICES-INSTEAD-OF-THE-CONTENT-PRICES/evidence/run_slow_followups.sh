#!/usr/bin/env bash
# After run_after_resume.sh, from the worktree root, one process at a time. Usage: run_slow_followups.sh <out dir>. `touch <out>/STOP` ends it at the next step.
# 1. The equivalence case that ran out of the 600 s limit, without a limit, on the corrected table.
# 2. The compiled-body diet test alone, with the drain threads counted (the session error of the slow stage was reported on it).
# 3. The 5k behaviour run traced on four item tables: corrected conftest; old conftest as it was, with content values, with content values and weights.
# 4. On the old conftest: the certification tests that CI skips (main never ran them), then the diet test in the same process, threads counted after each test.
# Steps 3 (old tables) and 4 put the conftest of bc4cc7ba2 in place; it is put back at the end, also when the script is stopped.
set -u
out=$1 here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); py=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$here
say() { echo "$(date +%T) $*" >> "$out/progress.txt"; }
while pgrep -f "run_after_resume.sh $out" > /dev/null; do sleep 20; done
grep -q "ALLDONE" "$out/progress.txt" || { say "follow-ups not started: the chain did not finish"; exit 1; }
f=$out/followups; mkdir -p "$f/census"
export ITEM_TABLE_OUT=$f/census
diet=tests/unit/worldbuilding/test_every_compiled_body_has_a_declared_diet.py behaviour=tests/regression/test_behavioral_5k.py
run() { local n=$1 s rc; shift; [ -e "$f/$n.done" ] && return 0
  [ -e "$out/STOP" ] && { say "stopped before $n"; exit 0; }
  [ "$(free -m | awk 'NR==2{print $7}')" -ge 3600 ] || { say "STOP before $n: memory"; exit 1; }
  s=$(date +%s); export KERNEL_TRACE_OUT=$f/$n; rm -f "$f/$n".trace.jsonl "$f/$n".threads.tsv
  systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3 "$py" -m pytest "$@" --tb=short -q -p no:cacheprovider --basetemp "$out/tmp" > "$f/$n.out" 2>&1; rc=$?
  rm -rf "$out/tmp"; say "$n rc=$rc sec=$(( $(date +%s) - s )) $(grep -E '(passed|failed|error)' "$f/$n.out" | tail -1)"
  case $rc in 0|1) touch "$f/$n.done";; esac; }
run equivalence_no_limit tests/integration/kernel/test_executor_equivalence_long.py -k frontier_living_world --resource-budget off
KERNEL_TRACE_TICKS=0 run diet_alone $diet -p kernel_trace_plugin
run behaviour_corrected $behaviour --resource-budget off -p kernel_trace_plugin
git diff --quiet HEAD -- tests/conftest.py || { say "tests/conftest.py is modified: stop"; exit 1; }
trap 'git checkout -q HEAD -- tests/conftest.py' EXIT
git show bc4cc7ba2:tests/conftest.py > tests/conftest.py
for table in base values shared; do ITEM_TABLE_MODE=$table run behaviour_old_$table $behaviour --resource-budget off -p kernel_trace_plugin -p item_table_census_plugin; done
KERNEL_TRACE_TICKS=0 run certification_old tests/certification/test_cert_long_run_stability.py $diet --resource-budget large -p kernel_trace_plugin
say "FOLLOWUPS DONE"
