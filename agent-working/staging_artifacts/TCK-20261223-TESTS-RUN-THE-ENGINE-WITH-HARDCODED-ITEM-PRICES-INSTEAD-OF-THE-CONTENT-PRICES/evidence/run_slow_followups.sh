#!/usr/bin/env bash
# After run_after_resume.sh, from the worktree root: (1) the equivalence case that ran out of the 600 s limit, without a limit, on the corrected table;
# (2) the long-run certification tests, which CI skips and main therefore never ran, on the OLD conftest (bc4cc7ba2), at the normal limit. The conftest is put back.
set -u
out=$1; py=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python; export PYTHONDONTWRITEBYTECODE=1
while pgrep -f "run_after_resume.sh $out" > /dev/null; do sleep 20; done
grep -q "ALLDONE" "$out/progress.txt" || { echo "$(date +%T) follow-ups not started: the chain did not finish" >> "$out/progress.txt"; exit 1; }
run() { local n=$1 s; shift; s=$(date +%s)
  systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3 "$py" -m pytest "$@" --tb=short -q -p no:cacheprovider --basetemp "$out/tmp" --junitxml "$out/$n.xml" > "$out/$n.out" 2>&1
  echo "$(date +%T) $n rc=$? sec=$(( $(date +%s) - s )) $(grep -E '(passed|failed|error)' "$out/$n.out" | tail -1)" >> "$out/progress.txt"; rm -rf "$out/tmp"; }
run followup_equivalence "tests/integration/kernel/test_executor_equivalence_long.py" -k "frontier_living_world" --resource-budget off
git diff --quiet HEAD -- tests/conftest.py || { echo "tests/conftest.py is modified: stop" >> "$out/progress.txt"; exit 1; }
trap 'git checkout -q HEAD -- tests/conftest.py' EXIT
git show bc4cc7ba2:tests/conftest.py > tests/conftest.py
run followup_certification_old_conftest tests/certification/test_cert_long_run_stability.py --resource-budget large
echo "$(date +%T) FOLLOWUPS DONE" >> "$out/progress.txt"
