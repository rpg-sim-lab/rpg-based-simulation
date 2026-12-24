#!/usr/bin/env bash
# The host runs after rpg-planner-ubuntu's "resume" of 2026-12-23, one process at a time, on the corrected tests. Run from the worktree root.
# Usage: run_after_resume.sh <out dir> [stage ...]; stages: corpus slow observability census hashes. A finished step has a .done file; `touch <out>/STOP` ends it.
set -u
out=$1; shift; stages=${*:-corpus slow observability census hashes}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
py=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
export PYTHONPATH=$here PYTHONDONTWRITEBYTECODE=1
mkdir -p "$out/corpus" "$out/records_test" "$out/records_cli"
say() { echo "$(date +%T) $*" | tee -a "$out/progress.txt"; }
wait_for_host() { # memory and disk floors, then the stop file
  local tries=0 m d
  while :; do
    [ -e "$out/STOP" ] && { say "stopped before $1"; exit 0; }
    m=$(free -m | awk 'NR==2{print $7}') d=$(df -BG --output=avail /data | tail -1 | tr -dc 0-9)
    [ "$m" -ge 3600 ] && [ "$d" -ge 8 ] && return 0
    tries=$((tries + 1)); [ $tries -gt 20 ] && { say "STOP before $1: available $m MB, disk $d G"; exit 1; }
    sleep 30
  done
}
step() { # name, command...
  local n=$1 s rc; shift
  [ -e "$out/$n.done" ] && return 0
  wait_for_host "$n"; s=$(date +%s)
  systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3 "$@" > "$out/$n.out" 2>&1; rc=$?
  rm -rf "$out/tmp"
  say "$n rc=$rc sec=$(( $(date +%s) - s )) $(grep -E '(passed|failed|error)' "$out/$n.out" | tail -1)"
  case $rc in 0|1) touch "$out/$n.done";; esac
}
t() { local n=$1; shift; step "$n" "$py" -m pytest "$@" --tb=short -q -p no:cacheprovider --basetemp "$out/tmp" --junitxml "$out/$n.xml"; }
corpus=tests/unit/worldassembly/test_corpus_diversity.py
for stage in $stages; do case $stage in
corpus) # as CI does it: one process for each slow test
  export RUN_RECORD_OUT=$out/records_test
  [ -s "$out/corpus_ids.txt" ] || "$py" -m pytest $corpus -m slow --collect-only -q -p no:cacheprovider 2>/dev/null | grep :: > "$out/corpus_ids.txt"
  [ "$(wc -l < "$out/corpus_ids.txt")" -eq 32 ] || { say "STOP: not 32 corpus ids"; exit 1; }
  i=0; while read -r id; do i=$((i + 1)); t corpus/$(printf %02d $i) "$id" --resource-budget large -p run_hash_and_score_plugin; done < "$out/corpus_ids.txt"
  t corpus/not_slow $corpus -m "not slow" ;;
slow) t slow tests -m "slow or extra_slow" --resource-budget large --durations=30 --ignore=$corpus --ignore=tests/perf --ignore=tests/tools ;;
observability) t observability tests/integration/observability ;;
census) wait_for_host census; say "census start"; bash "$here/run_census.sh" corrected "$out/census" "$here/tests_that_can_reach_the_item_table.txt"; say "census: $(tail -1 "$out/census/progress.txt")" ;;
hashes) # the two worlds that split, as command-line runs
  export RUN_RECORD_OUT=$out/records_cli
  for w in urban_political unit_selfmodel_pilot; do step "cli_$w" "$py" "$here/run_hash_and_score_plugin.py" --name $w --seed 42 --ticks 1000 --audit-mode --output "$out/cli_$w"; done ;;
*) say "unknown stage $stage"; exit 1 ;;
esac; done
say "ALLDONE $stages"
