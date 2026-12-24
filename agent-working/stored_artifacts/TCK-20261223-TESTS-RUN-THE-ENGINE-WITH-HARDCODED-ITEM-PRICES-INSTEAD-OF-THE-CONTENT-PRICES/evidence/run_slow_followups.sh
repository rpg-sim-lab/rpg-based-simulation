#!/usr/bin/env bash
# After run_after_resume.sh, from the worktree root, one process at a time. Usage: run_slow_followups.sh <out dir> [restore_check]. `touch <out>/STOP` ends it at the next step.
# 1. The equivalence case that ran out of the 600 s limit, without a limit, on the corrected table.
# 2. The compiled-body diet test alone, with the drain threads counted (the session error of the slow stage was reported on it).
# 3. The 5k behaviour run traced on four item tables: corrected conftest; old conftest as it was, with content values, with content values and weights.
# 4. On the old conftest: the certification tests that CI skips (main never ran them), then the diet test in the same process, threads counted after each test.
# restore_check: only two short runs on the old conftest (one fails on purpose), to test that the conftest comes back and that the trace is written.
# Steps 3 (old tables) and 4 put the conftest of bc4cc7ba2 in place; it is put back at the end, also when the script is stopped.
set -u
out=$1 here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); py=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$here
say() { echo "$(date +%T) $*" >> "$out/progress.txt"; }
check=${2:-}
if [ -z "$check" ]; then
while pgrep -f "run_after_resume.sh $out" > /dev/null; do sleep 20; done
grep -q "ALLDONE" "$out/progress.txt" || { say "follow-ups not started: the chain did not finish"; exit 1; }
fi
f=$out/followups${check:+_$check}; mkdir -p "$f/census"
export ITEM_TABLE_OUT=$f/census
diet=tests/unit/worldbuilding/test_every_compiled_body_has_a_declared_diet.py behaviour=tests/regression/test_behavioral_5k.py
child=
stop_child() { [ -n "$child" ] && { pkill -TERM -P "$child"; kill "$child"; wait "$child"; } 2> /dev/null; } # only the process this script started
trap 'say "killed during a run"; stop_child; exit 143' TERM INT HUP
run() { local n=$1 s rc; shift; [ -e "$f/$n.done" ] && return 0
  [ -e "$out/STOP" ] && { say "stopped before $n"; exit 0; }
  [ "$(free -m | awk 'NR==2{print $7}')" -ge 3600 ] || { say "STOP before $n: memory"; exit 1; }
  s=$(date +%s); export KERNEL_TRACE_OUT=$f/$n; rm -f "$f/$n".trace.jsonl "$f/$n".threads.tsv
  systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3 "$py" -m pytest "$@" --tb=short -q -p no:cacheprovider --basetemp "$out/tmp" > "$f/$n.out" 2>&1 &
  child=$!; wait $child; rc=$?; child=
  rm -rf "$out/tmp"; say "$n rc=$rc sec=$(( $(date +%s) - s )) $(grep -E '(passed|failed|error)' "$f/$n.out" | tail -1)"
  case $rc in 0|1) touch "$f/$n.done";; esac; }
if [ -z "$check" ]; then
run equivalence_no_limit tests/integration/kernel/test_executor_equivalence_long.py -k frontier_living_world --resource-budget off
KERNEL_TRACE_TICKS=0 run diet_alone $diet -p kernel_trace_plugin
run behaviour_corrected $behaviour --resource-budget off -p kernel_trace_plugin
fi
git diff --quiet HEAD -- tests/conftest.py || { say "tests/conftest.py is modified: stop"; exit 1; }
trap 'git checkout -q HEAD -- tests/conftest.py' EXIT
git show bc4cc7ba2:tests/conftest.py > tests/conftest.py
if [ -n "$check" ]; then
  run guard_fails tests/unit/core/test_item_table_is_the_content_table.py
  ITEM_TABLE_MODE=base run traced tests/unit/worldassembly/test_corpus_diversity.py -k test_urban_political_seed42_200t_social --resource-budget large -p kernel_trace_plugin -p item_table_census_plugin
  say "restore check done"; exit 0
fi
for table in base values shared; do ITEM_TABLE_MODE=$table run behaviour_old_$table $behaviour --resource-budget off -p kernel_trace_plugin -p item_table_census_plugin; done
KERNEL_TRACE_TICKS=0 run certification_old tests/certification/test_cert_long_run_stability.py $diet --resource-budget large -p kernel_trace_plugin
say "FOLLOWUPS DONE"
