#!/usr/bin/env bash
# Guild join C kit. run.sh smoke | cells. Each start needs rpg-planner-ubuntu's go. One cell at a time, 3G, no swap.
set -euo pipefail
K=/data/vboxuser/guild-join-c-kit
REPO=/data/vboxuser/Work/rpg-based-simulation
PY=$REPO/.venv/bin/python
BASE=282d72a37d19d125516e628bd49e1b80ef1cec9c
HEAD_SHA=a8961edb6a2a78e4b0a44972b8e27b5bca142535
CPU=${CPU:-0}
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$K/tmp
mkdir -p $K/tmp $K/out
for arm in base head; do
  sha=$BASE; [ $arm = head ] && sha=$HEAD_SHA
  if [ ! -d $K/trees/$arm ]; then mkdir -p $K/trees/$arm; git -C $REPO archive $sha | tar -x -C $K/trees/$arm; fi
done
cell() { # arm world ticks spies label
  (cd $K/trees/$1 && PYTHONPATH=. systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 taskset -c $CPU \
    /usr/bin/time -v -o $K/out/$5.time $PY $K/tools/rpg_measure/behaviour_probes/cell_probe.py $2 42 $3 $K/out/$5.json --spies "$4" --params-sha $1 2>&1 | tail -3)
}
case ${1:?smoke|cells|trees} in
  trees) ;;
  smoke)
    for arm in base head; do
      cell $arm crowded_frontier 200 guild_join_counts smoke-$arm-spy
      cell $arm crowded_frontier 200 "" smoke-$arm-plain
      $PY -I - $K/out/smoke-$arm-spy.json $K/out/smoke-$arm-plain.json <<'P'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:])
same = a["spies"]["state_hash"]["records"]["hashes"] == b["spies"]["state_hash"]["records"]["hashes"]
s = a["spies"]["guild_join_counts"]
print("twin", "equal" if same else "DIFFERENT", "errors", s["errors"], s["error_texts"], "blind", a["blind"], "calls", s["calls"])
P
    done;;
  cells)
    for world in crowded_frontier frontier_marches; do
      for arm in base head; do cell $arm $world 7200 guild_join_counts $world-$arm; done
    done
    $PY -I - $K <<'P'
import importlib.util, json, sys
from pathlib import Path
k = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("s", k / "tools/rpg_measure/behaviour_probes/spies/guild_join_counts_summary.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cells = {}
for p in sorted((k / "out").glob("*-*.json")):
    if p.name.startswith("smoke"):
        continue
    d = json.loads(p.read_text())
    s = d["spies"]["guild_join_counts"]
    print(p.stem, "final_hash", d["final_hash"][:16], "errors", s["errors"], s["error_texts"], "blind", d["blind"])
    cells[p.stem] = s["records"]
print("\n".join(m.summarise(cells)))
P
    ;;
esac
