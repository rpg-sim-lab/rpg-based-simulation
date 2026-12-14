#!/bin/bash
# One measurement cell: a plain twin, then the spy run that must give the same final_hash. Same commands on the host and on a runner.
# Usage: PY=<interpreter of the tree> bash run_cell.sh <tree> <arm> <sha> <world> <seed> <ticks> <out dir>
# Writes <out dir>/cells_<arm>/<arm>_<world>_s<seed>_{plain.json,spy.json,spy.json.dn.json,identity.json,plain.log,spy.log}: the layout day_night_table_v5.py reads.
set -u
[ $# -eq 7 ] || { echo "usage: run_cell.sh <tree> <arm> <sha> <world> <seed> <ticks> <out dir>"; exit 2; }
KIT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PY=${PY:?PY=<python interpreter>}
TREE=$(cd "$1" && pwd) || exit 9
ARM=$2 SHA=$3 WORLD=$4 SEED=$5 TICKS=$6
mkdir -p "$7/cells_$ARM" || exit 9
STEM=$(cd "$7/cells_$ARM" && pwd)/${ARM}_${WORLD}_s${SEED}
[ ! -e "${STEM}_plain.log" ] || { echo "STOP: $STEM already has output"; exit 14; }
export TZ=UTC LC_ALL=C.UTF-8
export SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 MEASURE_KIT_DIR="$KIT" PYTHONPATH="$TREE"
run(){ (cd "$TREE" && timeout "${CELL_TIMEOUT_S:-7200}" "$PY" -B "$KIT/day_night_spy_v4.py" "$WORLD" "$SEED" "$TICKS" "$1" "$2") > "${1%.json}.log" 2>&1; }
# What the cell ran with, written before the runs so that a failed cell still says it.
"$PY" -B - "$TREE" "$SHA" "$ARM" "$WORLD" "$SEED" "$TICKS" "${STEM}_identity.json" <<'PYEOF' || exit 16
import hashlib, importlib.util, json, platform, sys
from pathlib import Path
tree, sha, arm, world, seed, ticks, out = sys.argv[1:]
digest = "absent"
path = Path(tree) / "tools" / "rpg_measure" / "env_digest.py"
if path.is_file():
    spec = importlib.util.spec_from_file_location("env_digest", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    digest = mod.installed_dists_digest()
doc = {"arm": arm, "sha": sha, "world": world, "seed": int(seed), "ticks": int(ticks), "python": platform.python_version(), "python_build": sys.version,
       "uv_lock_sha256": hashlib.sha256((Path(tree) / "uv.lock").read_bytes()).hexdigest(), "env_digest": digest}
Path(out).write_text(json.dumps(doc, sort_keys=True) + "\n", encoding="utf-8")
PYEOF
run "${STEM}_plain.json" PLAIN; rc=$?
[ $rc -eq 0 ] || { echo "STOP: plain rc=$rc"; tail -n 40 "${STEM}_plain.log"; exit 13; }
full=$("$PY" -I -B -c "import json,sys;print(json.load(open(sys.argv[1]))['final_hash'])" "${STEM}_plain.json") || exit 13
run "${STEM}_spy.json" "$full"; rc=$?
[ $rc -eq 0 ] || { echo "STOP: spy rc=$rc"; tail -n 40 "${STEM}_spy.log"; exit 13; }
[ -s "${STEM}_spy.json.dn.json" ] || { echo "STOP: no day/night counts"; exit 13; }
echo "CELL $ARM $WORLD s$SEED ticks=$TICKS final_hash=$full $(cat "${STEM}_identity.json")"
