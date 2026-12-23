#!/usr/bin/env bash
# spy.sh PROFILE SEED TICKS ARM... : one traced run per arm tree with the queue spy (SPY=1), 3G no swap, output out/spy-*. Needs rpg-planner-ubuntu's go.
set -euo pipefail
K=/data/vboxuser/guild-join-c-kit
PY=/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$K/tmp SPY=1
p=$1 s=$2 t=$3; shift 3
for arm in "$@"; do
  out=$K/out/spy-$p-$s-$t-$arm; mkdir -p $out
  (cd $K/trees/$arm && PYTHONPATH=. systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c ${CPU:-0} \
    $PY $K/trace/trace_run.py $out $p $s $t > $out/stdout.log 2>&1)
done
