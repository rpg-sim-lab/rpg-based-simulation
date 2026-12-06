#!/bin/bash
# NOT RUN by the author. M1 item 4 S1 twin-hash proof driver (TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES). An S9 record on #1045 and rpg-planner's HOST GO come first.
# Usage: STAGE=controls|proof OUT=<new dir on /mnt/data2> BASE_TREE=<fresh git-archive of main 27ebb86b8> FIX_TREE=<fresh git-archive of the S1 head> KIT=<this kit checkout> bash $KIT/tools/rpg_measure/known_places_twin_launch.sh
# STAGE=controls (the preflight, short): control 1 (the mask is real: FIX unmasked final hash != FIX masked), control 2 (the mask removes exactly one path shape) and control 3 (the reader mutant breaks the
#   twin comparison), all on frontier_living_world s42 for CTRL_TICKS (default 300) ticks.
# STAGE=proof: BASE and FIX on crowded_frontier, frontier_living_world, urban_political (seed 42, 5000 ticks, the worlds and tick count of the item 3 own job, evidence/3b-perceived-decisions-kit af253219b,
#   tools/rpg_measure/perceived_decisions_launch.sh line 19), then the summary per world. frontier_living_world is the births world: --expect-births (the pre-registered set).
# One process at a time. Writes only under $OUT (kernel run dirs go to $OUT/runs). Nothing is deleted.
set -u
. /mnt/data2/rpg-measure/lib/busy_gate.sh
py=${PY:-/mnt/data/venv-sync2/bin/python}
: "${STAGE:?}" "${OUT:?}" "${BASE_TREE:?}" "${FIX_TREE:?}" "${KIT:?}"
[ -e "$OUT" ] && { echo "STOP: out dir exists: $OUT"; exit 9; }
mkdir -p "$OUT/runs"
gate() { rpg_host_gate || exit 9; f=$(df --output=avail -k /mnt/data2 | tail -1); [ "$f" -lt 3000000 ] && { echo "STOP: /mnt/data2 < 3 GB"; exit 15; }; return 0; }
treesnap() { # the frozen-tree check (v4): data/runs names, __pycache__ count, and any file newer than the stamp
  echo "runs=[$(ls "$1/data/runs" 2>/dev/null | tr '\n' ' ')] pycache=$(find "$1" -name __pycache__ | wc -l)"
}
arm() { # tree world seed ticks out [extra args]
  local tree=$1 w=$2 s=$3 t=$4 o=$5; shift 5
  gate
  local before; before=$(treesnap "$tree"); touch "$OUT/.stamp_$$"
  SIM_OBS_MODE=OFF RPG_OBS_MODE=OFF PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$tree systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 timeout $(( t * 2 + 900 )) \
    bash -c "cd $tree && $py -B $KIT/tools/rpg_measure/known_places_twin_spy.py $w $s $t $o --run-root $OUT/runs $*" > "${o%.json}.log" 2>&1
  local rc=$?; [ $rc -ne 0 ] && { echo "STOP: arm rc=$rc ($tree $w s$s ${t}t)"; exit 13; }
  local after newer; after=$(treesnap "$tree"); newer=$(find "$tree" -newer "$OUT/.stamp_$$" -type f | head -3)
  echo "tree check $tree: before {$before} after {$after} newer-files {${newer:-none}}"
  [ "$before" != "$after" ] || [ -n "$newer" ] && { echo "STOP: the frozen tree changed during the arm"; exit 17; }
  return 0
}
sum() { $py -I -B "$KIT/tools/rpg_measure/known_places_twin_summary.py" "$@"; }
W=frontier_living_world
if [ "$STAGE" = controls ]; then
  T=${CTRL_TICKS:-300}
  arm "$BASE_TREE" $W 42 $T "$OUT/ctl_base.json"
  arm "$FIX_TREE" $W 42 $T "$OUT/ctl_fix.json"
  arm "$FIX_TREE" $W 42 $T "$OUT/ctl_fix_unmasked.json" --mask none
  arm "$FIX_TREE" $W 42 $T "$OUT/ctl_fix_mutant.json" --mutant reader
  echo "== twin comparison on the controls (must be P1 PASS or the pre-registered set):"; sum "$OUT/ctl_base.json" "$OUT/ctl_fix.json" --expect-births; echo "twin_rc=$?"
  echo "== control 1 (the mask is real):"; $py -I -B -c "import json;a=json.load(open('$OUT/ctl_fix.json'));b=json.load(open('$OUT/ctl_fix_unmasked.json'));print('masked',a['final_hash_masked_or_plain'][:16],'unmasked',b['final_hash_masked_or_plain'][:16],'nonempty',b['entities_with_nonempty_known_places']);raise SystemExit(0 if a['final_hash_masked_or_plain']!=b['final_hash_masked_or_plain'] and b['entities_with_nonempty_known_places']>0 else 1)"; echo "control1_rc=$?"
  echo "== control 4 (mask 2 and the expected set on a synthetic newborn; no sim):"; $py -I -B "$KIT/tools/rpg_measure/known_places_twin_mask_control.py" "$OUT/ctl_fix.json"; echo "control4_rc=$?"
  echo "== control 3 (the reader mutant must BREAK the twin):"; sum "$OUT/ctl_base.json" "$OUT/ctl_fix_mutant.json" --expect-births --expect-diff; echo "control3_rc=$?"
  exit 0
fi
[ "$STAGE" = proof ] || { echo "STOP: STAGE must be controls or proof"; exit 9; }
rc_all=0
for c in crowded_frontier frontier_living_world urban_political; do
  arm "$BASE_TREE" $c 42 5000 "$OUT/${c}_base.json"
  arm "$FIX_TREE" $c 42 5000 "$OUT/${c}_fix.json"
  flag="--expect-births"   # world-independent rule: a homed-kind birth is the same ruled change on every world
  echo "== $c s42 5000t"; sum "$OUT/${c}_base.json" "$OUT/${c}_fix.json" $flag; r=$?; echo "twin_rc[$c]=$r"; [ $r -ne 0 ] && rc_all=1
done
exit $rc_all
