#!/bin/bash
# TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-...: rerun every kept SimQ offset cell (81 anchor keys x k=1..8 = 648), keep a hash per tick and the seeded-draw counts, then tabulate.
# Needs a host slot. One archive tree of the kept rows' sha, 4 cells at a time. mypy first. Each cell's end_state_hash must equal the kept row's; a mismatch is printed and ends rc=17.
# Each cell removes only its own data/runs/<id> inside that tree (by id). STOP when /mnt/data2 free falls under 5G. Tree and outputs stay under the new stamp dir.
set -u -o pipefail
HERE=/mnt/data2/rpg-measure/offset-traj; KEPT=/mnt/data2/rpg-measure/simq-reanchor-kit/1214-101356
KITWT=/mnt/data2/rpg-wt/spread-kit; KIT_SHA=cea7a51749c71633eb971963328ad5e7b3d28b12; KIT=$KITWT/tools/rpg_measure/single_trial_spread
REPO=/mnt/data/Working/rpg-based-simulation; VENV=/mnt/data/venv-ci-lock; PY=$VENV/bin/python
CLEAN="env -i HOME=$HOME LANG=C.UTF-8 PATH=$VENV/bin:/usr/bin:/bin PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1"
. /mnt/data2/rpg-measure/lib/busy_gate.sh
SPY_SHA=a1078a9f9928eb8f7e6f63a74ccd1d8bd174386adf4c9ed17d193047fe1358cd; ANA_SHA=a81a933ba0ffa871e15ec6880d73269f36bc845362bae908a56c3d6f5fa4951c
stop() { echo "STOP: $1"; exit "${2:-9}"; }
[ "$(sha256sum $HERE/capture_hash_spy.py | cut -d' ' -f1)" = $SPY_SHA ] || stop "capture_hash_spy.py differs from the listed sha" 16
[ "$(sha256sum $HERE/analyse.py | cut -d' ' -f1)" = $ANA_SHA ] || stop "analyse.py differs from the listed sha" 16
SHA=$(cat $KEPT/sha); [ "${HEAD_WANT:?HEAD_WANT=<kept rows sha>}" = "$SHA" ] || stop "HEAD_WANT is not the kept rows' sha" 16
case "$(date +%M)" in 0?) stop "not starting in :00-:09" ;; esac
rpg_host_gate || exit 9
free_kb() { df --output=avail -k /mnt/data2 | tail -n 1 | tr -d ' '; }
[ "$(free_kb)" -ge $((6 * 1024 * 1024)) ] || stop "under 6G free at start"
[ "$(git -C $KITWT rev-parse HEAD)" = $KIT_SHA ] && [ -z "$(git -C $KITWT status --porcelain --untracked-files=no)" ] || stop "kit worktree is not clean at $KIT_SHA"
OUT=$HERE/$(date +%m%d-%H%M%S); mkdir -p "$OUT/tree" "$OUT/cells_out"
git -C $REPO archive "$SHA" | tar -x -C "$OUT/tree" || stop "archive"
want_mypy=$(git -C $REPO show "$SHA:uv.lock" | grep -A1 '^name = "mypy"$' | sed -n 's/^version = "\(.*\)"/\1/p')
$PY -I -B -m mypy --version | grep -q "mypy $want_mypy " || stop "mypy in $VENV is not $want_mypy" 24
(cd "$OUT/tree" && $CLEAN MYPY_CACHE_DIR="$OUT/mypy_cache" MYPYPATH="$KIT:$OUT/tree" $PY -B -m mypy --follow-imports=silent "$HERE/capture_hash_spy.py" "$HERE/analyse.py") 2>&1 | tee "$OUT/mypy.out" || stop "mypy" 30
# longest runs first, so the four workers finish together
$PY -I -B -c 'import json,sys; rows=[json.loads(l) for l in open(sys.argv[1])]; print("".join("%s %d\n" % (r["key"], r["k"]) for r in sorted(rows, key=lambda r: (-r["wall_s"], r["key"], r["k"]))), end="")' "$KEPT/offsets.jsonl" > "$OUT/cells"
echo "sha=$SHA cells=$(wc -l < "$OUT/cells") OUT=$OUT" | tee "$OUT/summary.txt"
export OUT PY HERE KIT CLEAN
xargs -P 4 -L 1 bash -c 'key=$0; k=$1; [ "$(df --output=avail -k /mnt/data2 | tail -n 1 | tr -d " ")" -ge $((5 * 1024 * 1024)) ] || { echo "STOP: under 5G free"; exit 255; }; d=$OUT/cells_out/${key}__k$k; mkdir -p "$d"; cd "$OUT/tree" && $CLEAN $PY -B "$HERE/capture_hash_spy.py" "$KIT" "$key" "$k" "$d" > "$d/stdout.txt" 2>&1; echo "$key k=$k rc=$? $(tail -n 1 "$d/stdout.txt")"' < "$OUT/cells" 2>&1 | tee "$OUT/cells.log" || stop "a worker stopped the run; see $OUT/cells.log" 9
$PY -I -B - "$OUT" "$KEPT" <<'PYEOF' 2>&1 | tee -a "$OUT/summary.txt"
import json, sys
from pathlib import Path
out, kept = Path(sys.argv[1]), Path(sys.argv[2])
rows = [json.loads(l) for l in (kept / "offsets.jsonl").read_text().splitlines()]
equal = bad = 0
for r in rows:
    path = out / "cells_out" / f"{r['key']}__k{r['k']}" / "end_state.json"
    got = json.loads(path.read_text())["end_state_hash"] if path.exists() else None
    if got is not None and got == r["end_state_hash"]:
        equal += 1
    else:
        bad += 1
        print(f"HASH MISMATCH {r['key']} k={r['k']}: {got} kept {r['end_state_hash']}")
log = (out / "cells.log").read_text().splitlines()
ok = sum(1 for l in log if " rc=0 " in l)
print(f"cells rc0 {ok}/{len(rows)}, hash control {equal}/{len(rows)}, unpruned {sum(1 for l in log if 'pruned=False' in l)}")
sys.exit(17 if bad or ok != len(rows) else 0)
PYEOF
rc=$?
if [ $rc -eq 0 ]; then $PY -I -B "$HERE/analyse.py" "$OUT/cells_out" "$KEPT/offsets.jsonl" 2>&1 | tee -a "$OUT/summary.txt"; rc=$?; fi
echo "DONE rc=$rc OUT=$OUT secs=$SECONDS free=$(df -h --output=avail /mnt/data2 | tail -n 1 | tr -d ' ')" | tee -a "$OUT/summary.txt"
exit $rc
