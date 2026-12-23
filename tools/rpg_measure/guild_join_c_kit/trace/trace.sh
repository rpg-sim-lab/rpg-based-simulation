#!/usr/bin/env bash
# trace.sh PROFILE SEED TICKS : one traced run per arm (base, head; ARMS=head for the head alone, then trace_join.py), 3G no swap, then the diff. Needs rpg-planner-ubuntu's go.
set -euo pipefail
K=/data/vboxuser/guild-join-c-kit
PY=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
$K/run.sh trees
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$K/tmp
for arm in ${ARMS:-base head}; do
  out=$K/out/trace-$1-$2-$3-$arm
  mkdir -p $out
  (cd $K/trees/$arm && PYTHONPATH=. systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c ${CPU:-0} \
    $PY $K/trace/trace_run.py $out $1 $2 $3 > $out/stdout.log 2>&1)
done
if [ "${ARMS:-base head}" != "base head" ]; then $PY -I $K/trace/trace_join.py $K/out/trace-$1-$2-$3-head; exit 0; fi
$PY -I $K/trace/trace_diff.py $K/out/trace-$1-$2-$3-base $K/out/trace-$1-$2-$3-head > $K/out/trace-$1-$2-$3.diff.out
wc -l $K/out/trace-$1-$2-$3.diff.out
