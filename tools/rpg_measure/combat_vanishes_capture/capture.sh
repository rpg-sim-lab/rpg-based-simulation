#!/bin/bash
# TCK-20261214-COMBAT-VANISHES-...: capture reruns of kept SimQ offset runs, before and after #1123. Needs a host GO from rpg-planner.
# 2 shas x 2 keys x k=1..7 = 28 cells, 4 at a time. Each cell's end_state_hash must equal the kept row's; a mismatch is printed and ends rc=17.
# mypy on capture_one.py before any cell. Deletes nothing. Trees and outputs stay under the new stamp dir.
# v2 (v1 kept as capture.v1.sh): mypy first, spy sha and HEAD_WANT checked, free space and per-side lines in summary.txt.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/combat-trace; KEPT=/mnt/data2/rpg-measure/simq-reanchor-kit
KITWT=/mnt/data2/rpg-wt/spread-kit; KIT_SHA=cea7a51749c71633eb971963328ad5e7b3d28b12; KIT=$KITWT/tools/rpg_measure/single_trial_spread
REPO=/mnt/data/Working/rpg-based-simulation; VENV=/mnt/data/venv-ci-lock; PY=$VENV/bin/python
CLEAN="env -i HOME=$HOME LANG=C.UTF-8 PATH=$VENV/bin:/usr/bin:/bin PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1"
. /mnt/data2/rpg-measure/lib/busy_gate.sh
SPY_SHA=9836237642515b49aa32bc167d51edb67e498c981d8d9e90297213902b8b1692
stop() { echo "STOP: $*"; exit "${2:-9}"; }
[ "$(sha256sum $HERE/capture_one.py | cut -d' ' -f1)" = $SPY_SHA ] || stop "capture_one.py differs from the listed sha" 16
[ "${HEAD_WANT:?HEAD_WANT=<after sha>}" = "$(cat $KEPT/1214-101356/sha)" ] || stop "HEAD_WANT is not the after sha" 16
case "$(date +%M)" in 0?) echo "STOP: not starting in :00-:09"; exit 9 ;; esac
rpg_host_gate || exit 9
[ "$(df --output=avail -k /mnt/data2 | tail -n 1 | tr -d ' ')" -ge $((7 * 1024 * 1024)) ] || { echo "STOP: under 7G free"; exit 9; }
[ "$(git -C $KITWT rev-parse HEAD)" = $KIT_SHA ] && [ -z "$(git -C $KITWT status --porcelain --untracked-files=no)" ] || { echo "STOP: kit worktree is not clean at $KIT_SHA"; exit 9; }
OUT=$HERE/$(date +%m%d-%H%M%S); mkdir -p "$OUT/tree_before" "$OUT/tree_after"
git -C $REPO archive "$(cat $KEPT/1213-002920/sha)" | tar -x -C "$OUT/tree_before" || { echo "STOP: archive before"; exit 9; }
git -C $REPO archive "$(cat $KEPT/1214-101356/sha)" | tar -x -C "$OUT/tree_after" || { echo "STOP: archive after"; exit 9; }
SHA=$HEAD_WANT
want_mypy=$(git -C $REPO show $SHA:uv.lock | grep -A1 '^name = "mypy"$' | sed -n 's/^version = "\(.*\)"/\1/p')
$PY -I -B -m mypy --version | grep -q "mypy $want_mypy " || stop "mypy in $VENV is not $want_mypy" 24
(cd "$OUT/tree_after" && $CLEAN MYPY_CACHE_DIR="$OUT/mypy_cache" MYPYPATH="$KIT:$OUT/tree_after" $PY -B -m mypy --follow-imports=silent "$HERE/capture_one.py") 2>&1 | tee "$OUT/mypy.out" || stop "mypy" 30
for side in before after; do for key in sandbox_world_seed42_1000t unit_faction_tension_seed42_1000t; do for k in 1 2 3 4 5 6 7; do echo "$side $key $k"; done; done; done > "$OUT/cells"
export OUT PY HERE KIT CLEAN
xargs -P 4 -L 1 bash -c 'side=$0; key=$1; k=$2; d=$OUT/$side/${key}__k$k; mkdir -p "$d"; cd "$OUT/tree_$side" && $CLEAN $PY -B "$HERE/capture_one.py" "$KIT" "$key" "$k" "$d" > "$d/stdout.txt" 2>&1; echo "$side $key k=$k rc=$? $(tail -n 1 "$d/stdout.txt")"' < "$OUT/cells" 2>&1 | tee "$OUT/summary.txt"
$PY -I -B - "$OUT" "$KEPT" <<'PYEOF' 2>&1 | tee -a "$OUT/summary.txt"
import json, sys
from pathlib import Path
out, kept = Path(sys.argv[1]), Path(sys.argv[2])
bad = 0
lines = []
results = (out / "summary.txt").read_text().splitlines()
for side, stamp in (("before", "1213-002920"), ("after", "1214-101356")):
    rows = {(r["key"], r["k"]): r["end_state_hash"] for r in map(json.loads, (kept / stamp / "offsets.jsonl").read_text().splitlines())}
    cells = equal = 0
    for line in (out / "cells").read_text().splitlines():
        s, key, k = line.split()
        if s != side:
            continue
        cells += 1
        path = out / side / f"{key}__k{k}" / "end_state.json"
        got = json.loads(path.read_text())["end_state_hash"] if path.exists() else None
        if got is not None and got == rows[(key, int(k))]:
            equal += 1
        else:
            bad += 1
            print(f"HASH MISMATCH {side} {key} k={k}: {got} kept {rows[(key, int(k))]}")
    ok = sum(1 for r in results if r.startswith(f"{side} ") and " rc=0 " in r)
    bad += cells - ok
    lines.append(f"side {side}: cells rc0 {ok}/{cells}, hash control {equal}/{cells}")
(out / "side_lines.txt").write_text("".join(line + "\n" for line in lines))
sys.exit(17 if bad else 0)
PYEOF
rc=$?
{ echo "DONE rc=$rc OUT=$OUT secs=$SECONDS"; echo "free after: $(df -h --output=avail /mnt/data2 | tail -n 1 | tr -d ' ')"; cat "$OUT/side_lines.txt"; } | tee -a "$OUT/summary.txt"
exit $rc
