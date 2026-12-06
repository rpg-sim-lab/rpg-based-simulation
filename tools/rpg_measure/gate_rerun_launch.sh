#!/bin/bash
# Gate re-run (TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD): the 11 corpus grade tests on the waystation tree, the 6 before arms r5 did not
# measure, and the population test's floors, as one launch.
# Usage: gate_rerun_launch.sh dry          checks and the printed plan; NO simulation, nothing written
#        gate_rerun_launch.sh selftest     stub arms only (no simulation, a fresh dir under $SELFTEST_PARENT): a VOID arm is labelled and the next arm still runs
#        gate_rerun_launch.sh run <GO>     one launch: kit to the root (manifest shas), fresh git-archive trees of BEFORE and AFTER with tree checks, the r5 seal check,
#                                          PREFLIGHT gate (kit_preflight on both trees, short fixture) -> STOP with a labelled VOID before any real arm if it fails; then, per test,
#                                          BEFORE (only where r5 did not measure it) then AFTER, the population test LAST; summary; tree checks; seal LAST
# Kit: impl-2's corpus_test_tally_spy.py and kit_preflight.py are taken UNCHANGED from commit $IMPL2_SHA with `git show` and checked against their sha256 (the spy sha is the one
# r5 used); this branch's gate_rerun_spy.py, gate_rerun_summary.py, person_attack_tree_check.py and the manifest are copied from this checkout, all checked against
# gate_rerun_manifest.json. Each process: its OWN systemd-run scope (MemoryMax=3G, no swap), taskset -c 4-5, setsid, timeout; PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONHASHSEED=0,
# TMPDIR and RPG_MEASURE_CACHE under the root. Refuses to start (and before every process) while anything else is pinned to cpus 4-5 or MemAvailable < 3 GB. A VOID arm is
# labelled and the next arm still runs. Deletes nothing; the root is never reused.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${GATE_RERUN_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${GATE_RERUN_ROOT:-/data/vboxuser/gate-rerun}
SELFTEST_PARENT=${GATE_RERUN_SELFTEST_PARENT:-/home/vboxuser/hc-caravan}
BEFORE_SHA=d9e144669d4f1a2cbe14a4ba6e0f5bfec685b482   # origin/main the fix is based on (#1068 in, the waystation out)
AFTER_SHA=4b2170703e7f8d3c2849f679de51e2a32e419745    # the waystation data fix (rpg-ubuntu-caravan-escort-spawn)
IMPL2_SHA=4f6acf79523356abf9945d6002358ed845c1d5ff    # impl-2's corpus pass kit (rpg-ubuntu-gf123-fe42-attribution): the spy r5 used
IMPL2_FILES="corpus_test_tally_spy.py kit_preflight.py"
OWN_FILES="gate_rerun_spy.py gate_rerun_summary.py person_attack_tree_check.py gate_rerun_manifest.json gate_rerun_launch.sh"
R5_OUT=${GATE_RERUN_R5_OUT:-/data/vboxuser/corpus-attribution/r5/out}   # r5's sealed output: its tree equals BEFORE in src, data, config and the corpus tests
R5_SEAL_SHA=ddce215ba1eef2039bd9cd1f0e9185c7148d0df82754f9a7188ef4e0f05aa628
AFTER_TESTS="FE42 GF123 FE123 URB42 FLW123 URB123 FLW42 FM42 URB42K URB123C PROBE"
BEFORE_TESTS="FE123 FLW42 FM42 URB42K URB123C PROBE"   # the other 5 are r5's arms, reused (summary --reused)
CPUS=4-5
TIMEOUT_S=5400
PREFLIGHT_TICKS=20
HEAVY_WORDS='arm_child|d1_own_job_spy|hold_spy|tally_spy|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window|gate_rerun_spy'   # RPG_HEAVY_WORDS of busy_gate.sh
case "$MODE" in dry|selftest) ;; run) [ -n "$GO" ] || { echo "ABORT: run needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | selftest | run <go-ref>"; exit 2 ;; esac

if [ "$MODE" = selftest ]; then mkdir -p "$SELFTEST_PARENT"; RUN_ROOT=$(mktemp -d "$SELFTEST_PARENT/gate_rerun_selftest.XXXXXX"); else RUN_ROOT=$ROOT; fi
KIT=$RUN_ROOT/kit
OUT=$RUN_ROOT/out
LOG=$OUT/launcher.log
STATUS=OK
REUSE=1   # cleared when the r5 seal does not check: the reused before arms are then MISSING rows

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$LOG"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }
void() { [ -d "$OUT" ] && echo "VOID: $1" >> "$OUT/VOID_REASONS"; say "VOID: $1"; STATUS=VOID; }

full() { git -C "$REPO" rev-parse "$1^{commit}" 2>/dev/null || { echo "ABORT: $1 is not a commit in $REPO"; exit 3; }; }

stage_kit() {   # $1 target dir: impl-2's files by git show, this branch's files by copy; then every file against the manifest
  mkdir -p "$1" || return 1
  local f
  for f in $IMPL2_FILES; do git -C "$REPO" show "$IMPL2_SHA:tools/rpg_measure/$f" > "$1/$f" || return 1; done
  for f in $OWN_FILES; do cp "$HERE/$f" "$1/$f" || return 1; done
  kit_shas_ok "$1/gate_rerun_manifest.json"
}

kit_shas_ok() {   # $1 manifest: every listed file at its sha256 (files resolved next to the manifest)
  "$PY" -I -B - "$1" <<'PYEOF'
import hashlib, json, os, sys
m = json.load(open(sys.argv[1])); base = os.path.dirname(sys.argv[1]); bad = []
for f in m["files"]:
    path = os.path.join(base, f["path"])
    got = hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.exists(path) else "missing"
    if got != f["sha256"]: bad.append(f"{f['path']} {got} != {f['sha256']}")
print("\n".join(bad)); sys.exit(1 if bad else 0)
PYEOF
}

pinned_elsewhere() {   # every process (outside this shell's ancestor chain and kernel threads) pinned to a set that is not the whole machine and touches $CPUS
  "$PY" -I -B - "$CPUS" <<'PYEOF'
import os, sys
def cpus(text):
    s = set()
    for part in text.strip().split(","):
        if part:
            lo, _, hi = part.partition("-"); s.update(range(int(lo), int(hi or lo) + 1))
    return s
want = cpus(sys.argv[1]); machine = cpus(open("/sys/devices/system/cpu/online").read())
def status(pid):
    d = {}
    for line in open(f"/proc/{pid}/status", errors="replace").read().splitlines():
        k, _, v = line.partition(":"); d[k] = v.strip()
    return d
own, p = set(), os.getpid()
while p and p > 1 and p not in own:
    own.add(p)
    try: p = int(status(p).get("PPid", "0"))
    except OSError: break
found = []
for name in sorted((n for n in os.listdir("/proc") if n.isdigit()), key=int):
    pid = int(name)
    if pid in own or pid == 2: continue
    try:
        st = status(pid); args = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError: continue
    if not args or st.get("PPid") == "2": continue
    allowed = cpus(st.get("Cpus_allowed_list", ""))
    if allowed and allowed != machine and allowed & want:
        found.append(f"PINNED pid={pid} cpus={st.get('Cpus_allowed_list')} {args[:160]}")
print("\n".join(found))
PYEOF
}

host_ok() {
  local pinned mem
  pinned=$(pinned_elsewhere)
  [ -z "$pinned" ] || { say "$pinned"; return 1; }
  mem=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
  [ "$mem" -ge 3072 ] || { say "MemAvailable ${mem} MB < 3072"; return 1; }
  say "host ok: nothing else pinned to $CPUS, MemAvailable ${mem} MB, loadavg $(cut -d' ' -f1-3 /proc/loadavg)"
}

tree_check() {   # $1 full sha, $2 label
  "$PY" -I -B "$KIT/person_attack_tree_check.py" --repo "$REPO" --sha "$1" --tree "$RUN_ROOT/trees/$1" > "$OUT/treecheck_$2.txt" 2>&1
  local rc=$?
  say "tree check $2: rc=$rc $(tail -1 "$OUT/treecheck_$2.txt")"
  return $rc
}

contained() {   # $1 label, rest: the command
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="gate-rerun-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE="$RUN_ROOT/rpg_measure_cache" TMPDIR="$RUN_ROOT/tmp" "$@" \
    > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

make_tree() {
  mkdir -p "$RUN_ROOT/trees/$1" && git -C "$REPO" archive "$1" | tar -x -C "$RUN_ROOT/trees/$1" || abort "git archive of $1 failed"
}

stub_arm() {   # selftest only: a synthetic arm output; $1 label, $2 arm, $3 = normal | void
  "$PY" -I -B - "$1" "$2" "$3" "$OUT/$1_$2/corpus_tally.json" <<'PYEOF'
import json, sys
label, arm, kind, path = sys.argv[1:5]
if label == "POP":
    doc = {"test": "POP", "verdict": "PASS", "verdict_detail": "", "positive_control": "PASS", "problems": [], "elapsed_s": 1.0, "hooks": {"kernels_built": 3},
           "in_test_constants": {"n_trials": 3}, "trials": [{"starting": 44, "ticks_run": 1000, "alive": {"100": 44, "900": 20, "1000": 10}}] * 3,
           "margins": {"per_trial_early": [{"100": 17.6}] * 3, "tick_900": {"margin": 4.6}, "tick_1000": {"margin": 6.5}, "min_alive_1000": 10}}
else:
    doc = {"test": label, "verdict": "FAIL", "verdict_detail": f"stub {label} {arm}", "anchors": {"SOCIAL": {"grade": "A"}}, "positive_control": "PASS", "problems": [],
           "reports": [{"tick": 200, "pillars": {"SOCIAL": {"grade": "B" if arm == "after" else "A", "normalized_score": 1.5, "event_count": 9}}}]}
if kind == "void":
    doc["positive_control"], doc["problems"] = "FAIL", ["stub void"]
json.dump(doc, open(path, "w"))
if kind == "void":
    print("GATE RERUN VOID: stub void"); sys.exit(1)
print(f"GATE RERUN OK {label} (stub)")
PYEOF
}

run_arm() {   # $1 test, $2 arm (before|after), $3 full sha; a VOID is labelled and the caller goes on to the next arm
  local test=$1 arm=$2 sha=$3
  mkdir -p "$OUT/${test}_$arm"
  if [ "$MODE" = selftest ]; then
    say "ARM $test $arm (stub ${STUB_KIND:-normal})"
    stub_arm "$test" "$arm" "${STUB_KIND:-normal}" >> "$LOG" 2>&1 || void "$test $arm exit non-zero (stub ${STUB_KIND:-normal})"
    return 0
  fi
  host_ok || { void "$test $arm: host not free before the arm; arm skipped"; return 0; }
  ( cd "$RUN_ROOT/trees/$sha" && export PYTHONPATH="$RUN_ROOT/trees/$sha" && contained "${test}_$arm" "$PY" -B "$KIT/gate_rerun_spy.py" "$test" "$OUT/${test}_$arm/corpus_tally.json" ) \
    || void "$test $arm exit non-zero (see ${test}_$arm.out)"
}

run_all() {   # $1 before sha, $2 after sha: per test BEFORE (where r5 did not measure it) then AFTER; the population test LAST
  local t
  for t in $AFTER_TESTS; do
    case " $BEFORE_TESTS " in *" $t "*) run_arm "$t" before "$1" ;; esac
    run_arm "$t" after "$2"
  done
  run_arm POP after "$2"
}

summarise() {
  local reuse_args=()
  [ "$REUSE" = 1 ] && reuse_args=(--reused "$R5_OUT")
  "$PY" -I -B "$KIT/gate_rerun_summary.py" "$OUT" ${reuse_args[@]+"${reuse_args[@]}"} --out "$OUT/rerun.md" > "$OUT/summary.out" 2>&1
}

if [ "$MODE" = dry ]; then
  BEFORE_FULL=$(full $BEFORE_SHA); AFTER_FULL=$(full $AFTER_SHA); IMPL2_FULL=$(full $IMPL2_SHA)
  D=$(mktemp -d "$SELFTEST_PARENT/gate_rerun_dry.XXXXXX"); KIT=$D/kit
  BAD=$(stage_kit "$KIT") && echo "kit shas: ok (manifest $(sha256sum "$HERE/gate_rerun_manifest.json" | cut -d' ' -f1)), staged in $KIT" || echo "kit shas: MISMATCH $BAD"
  echo "before $BEFORE_FULL  after $AFTER_FULL  impl-2 kit $IMPL2_FULL  root $ROOT (exists: $([ -e "$ROOT" ] && echo yes || echo no))"
  echo "r5 out $R5_OUT: seal sha $(sha256sum "$R5_OUT/SHA256SUMS" 2>/dev/null | cut -d' ' -f1) (want $R5_SEAL_SHA)"
  echo "preflight: $KIT/kit_preflight.py $KIT/gate_rerun_manifest.json --tree <root>/trees/<before> --tree <root>/trees/<after> --ticks $PREFLIGHT_TICKS"
  for t in $AFTER_TESTS; do case " $BEFORE_TESTS " in *" $t "*) echo "arm $t before: (cwd <root>/trees/<before sha>) PYTHONPATH=<tree> $PY -B $KIT/gate_rerun_spy.py $t <root>/out/${t}_before/corpus_tally.json" ;; *) echo "arm $t before: reused from r5 ($R5_OUT)" ;; esac
    echo "arm $t after: (cwd <root>/trees/<after sha>) PYTHONPATH=<tree> $PY -B $KIT/gate_rerun_spy.py $t <root>/out/${t}_after/corpus_tally.json"; done
  echo "arm POP after (last): $PY -B $KIT/gate_rerun_spy.py POP <root>/out/POP_after/corpus_tally.json"
  echo "each inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE=<root>/rpg_measure_cache TMPDIR=<root>/tmp"
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  exit 0
fi

if [ "$MODE" = selftest ]; then
  stage_kit "$KIT" > /dev/null || { echo "ABORT: kit shas mismatch"; exit 3; }
  i=0
  for scenario in "normal" "void:FLW42:before" "void:POP:after"; do
    i=$((i + 1)); OUT=$RUN_ROOT/scenario$i; LOG=$OUT/launcher.log; mkdir -p "$OUT"; STATUS=OK
    kind=${scenario%%:*}; rest=${scenario#*:}; s_test=${rest%%:*}; s_arm=${rest#*:}
    say "=== SELFTEST scenario $i: $scenario"
    for t in $AFTER_TESTS POP; do
      for a in before after; do
        [ "$a" = before ] && { case " $BEFORE_TESTS " in *" $t "*) ;; *) continue ;; esac; }
        [ "$t" = POP ] && [ "$a" = before ] && continue
        STUB_KIND=normal; [ "$kind" != normal ] && [ "$t" = "$s_test" ] && [ "$a" = "$s_arm" ] && STUB_KIND=$kind
        run_arm "$t" "$a" "stub"
      done
    done
    REUSE=0; summarise; say "summary rc=$? arms run: $(grep -c '^ARM ' "$LOG") VOID lines: $(grep -c '^VOID: ' "$LOG") STATUS $STATUS"
  done
  echo "SELFTEST done; outputs in $RUN_ROOT (nothing under $ROOT)"
  exit 0
fi

BEFORE_FULL=$(full $BEFORE_SHA); AFTER_FULL=$(full $AFTER_SHA)
[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT" "$RUN_ROOT/tmp" "$RUN_ROOT/rpg_measure_cache"
BAD=$(stage_kit "$KIT") || abort "kit file(s) not at the manifest sha: $BAD"
say "== run GO $GO, manifest $(sha256sum "$KIT/gate_rerun_manifest.json" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), before $BEFORE_FULL after $AFTER_FULL impl-2 kit $IMPL2_SHA, $(date -Is)"
for s in $BEFORE_FULL $AFTER_FULL; do make_tree "$s"; tree_check "$s" "${s:0:9}_before" || abort "tree ${s:0:9} differs from ls-tree before the run"; done
if [ "$(sha256sum "$R5_OUT/SHA256SUMS" 2>/dev/null | cut -d' ' -f1)" = "$R5_SEAL_SHA" ] && ( cd "$R5_OUT" && sha256sum -c --quiet SHA256SUMS > "$OUT/r5_seal_check.txt" 2>&1 ); then
  say "r5 seal $R5_SEAL_SHA checks: the reused before arms stand"
else
  REUSE=0; void "r5 seal does not check (see r5_seal_check.txt): the 5 reused before arms are MISSING rows"
fi

host_ok || abort "host not free before the preflight"
if ! ( cd "$RUN_ROOT" && contained preflight "$PY" -B "$KIT/kit_preflight.py" "$KIT/gate_rerun_manifest.json" --tree "$RUN_ROOT/trees/$BEFORE_FULL" \
      --tree "$RUN_ROOT/trees/$AFTER_FULL" --ticks "$PREFLIGHT_TICKS" --python "$PY" --heavy-words "$HEAVY_WORDS" --out "$OUT/preflight.md" ); then
  void "PREFLIGHT failed (see preflight.out / preflight.md): no real arm was run"
else
  say "PREFLIGHT passed on both trees"
  for s in $BEFORE_FULL $AFTER_FULL; do tree_check "$s" "${s:0:9}_after_preflight" || abort "tree ${s:0:9} changed by the preflight"; done
  run_all "$BEFORE_FULL" "$AFTER_FULL"
  summarise || void "summary failed"
fi

for s in $BEFORE_FULL $AFTER_FULL; do tree_check "$s" "${s:0:9}_after" || void "tree ${s:0:9} changed by the run"; done
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
