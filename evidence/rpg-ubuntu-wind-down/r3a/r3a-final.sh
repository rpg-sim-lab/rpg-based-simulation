#!/bin/bash
cd /data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/rpg-ubuntu
export PATH=/data/vboxuser/Work/rpg-based-simulation/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1
D=/data/vboxuser/r3a-final; mkdir -p $D/tmp; export TMPDIR=$D/tmp; : > $D/summary
step() { n=$1; shift; "$@" > $D/$n.out 2>&1; echo "END $n rc=$? :: $(tail -1 $D/$n.out | cut -c1-200)" >> $D/summary; }
S="systemd-run --user --scope --quiet -p MemoryMax=3G -p MemorySwapMax=0 taskset -c 0-3"
step focused $S python3 -m pytest tests/unit/movement tests/unit/engine tests/unit/domains/optimization/test_occupancy_snapshot.py tests/unit/world/test_perc02a_senses_signals_night.py tests/integration/pipeline tests/static tests/architecture tests/tools/test_parity_ledger_writer.py tests/tools/test_parity_index.py -m "not slow" -q -n 2 -p no:cacheprovider --basetemp=$D/tmp/focused --tb=short
echo DONE >> $D/summary
