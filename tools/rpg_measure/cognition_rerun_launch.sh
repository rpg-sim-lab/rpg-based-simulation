#!/bin/bash
# Cognition re-run (TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK): the three COGNITION grade-stability tests on two trees.
# Usage: cognition_rerun_launch.sh dry          checks and the printed plan; NO simulation, nothing written
#        cognition_rerun_launch.sh selftest     stub arms only (no simulation, a fresh dir under $SELFTEST_PARENT): a VOID arm is labelled and the next arm
#                                               still runs; the record control (persisted records == event_count) fails loudly on a stub mismatch
#        cognition_rerun_launch.sh run <GO>     one launch: kit to the root (manifest shas), fresh git-archive trees of BEFORE and AFTER with tree checks,
#                                               PREFLIGHT gate (kit_preflight on both trees, short fixture) -> STOP with a labelled VOID before any real arm
#                                               if it fails; then 6 processes, per test BEFORE then AFTER (SR500, SR1000, UP500); summary; tree checks; seal LAST
# Kit: impl-2's corpus_test_tally_spy.py and kit_preflight.py are taken UNCHANGED from commit $IMPL2_SHA with `git show` and checked against their sha256;
# this branch's cognition_rerun_tally_spy.py, cognition_rerun_summary.py, person_attack_tree_check.py and the manifest are copied from this checkout,
# all checked against cognition_rerun_manifest.json. Each process: its OWN systemd-run scope (MemoryMax=3G, no swap), taskset -c 4-5, setsid, timeout;
# PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONHASHSEED=0, TMPDIR and RPG_MEASURE_CACHE under the root. Refuses to start (and before every process) while
# anything else is pinned to cpus 4-5 or MemAvailable < 3 GB. A VOID arm is labelled and the next arm still runs. Deletes nothing; the root is never reused.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${COGNITION_RERUN_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${COGNITION_RERUN_ROOT:-/data/vboxuser/cognition-rerun}
SELFTEST_PARENT=${COGNITION_RERUN_SELFTEST_PARENT:-/home/vboxuser/hc-cognition}
BEFORE_SHA=19043cc2bd50b73714d0d2585e1b86f87c9f3a6c   # origin/main the fix is based on
AFTER_SHA=c6fb5ff1075ff20909cfda43b8e5c67471a648af    # the fix (rpg-ubuntu-cognition-divergence-episode)
IMPL2_SHA=600a5580edeff7e122884f18fc0b755874ba2ab0    # impl-2's corpus attribution kit (rpg-ubuntu-gf123-fe42-attribution)
IMPL2_FILES="corpus_test_tally_spy.py kit_preflight.py"
OWN_FILES="cognition_rerun_tally_spy.py cognition_rerun_summary.py person_attack_tree_check.py cognition_rerun_manifest.json cognition_rerun_launch.sh"
TESTS="SR500 SR1000 UP500"
CPUS=4-5
TIMEOUT_S=5400
PREFLIGHT_TICKS=20
HEAVY_WORDS='arm_child|d1_own_job_spy|hold_spy|tally_spy|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window'   # RPG_HEAVY_WORDS of busy_gate.sh
case "$MODE" in dry|selftest) ;; run) [ -n "$GO" ] || { echo "ABORT: run needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | selftest | run <go-ref>"; exit 2 ;; esac

if [ "$MODE" = selftest ]; then mkdir -p "$SELFTEST_PARENT"; RUN_ROOT=$(mktemp -d "$SELFTEST_PARENT/cognition_rerun_selftest.XXXXXX"); else RUN_ROOT=$ROOT; fi
KIT=$RUN_ROOT/kit
OUT=$RUN_ROOT/out
LOG=$OUT/launcher.log
STATUS=OK

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$LOG"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }
void() { [ -d "$OUT" ] && echo "VOID: $1" >> "$OUT/VOID_REASONS"; say "VOID: $1"; STATUS=VOID; }

full() { git -C "$REPO" rev-parse "$1^{commit}" 2>/dev/null || { echo "ABORT: $1 is not a commit in $REPO"; exit 3; }; }

stage_kit() {   # $1 target dir: impl-2's files by git show, this branch's files by copy; then every file against the manifest
  mkdir -p "$1" || return 1
  local f
  for f in $IMPL2_FILES; do git -C "$REPO" show "$IMPL2_SHA:tools/rpg_measure/$f" > "$1/$f" || return 1; done
  for f in $OWN_FILES; do cp "$HERE/$f" "$1/$f" || return 1; done
  kit_shas_ok "$1/cognition_rerun_manifest.json"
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
  setsid systemd-run --user --scope --quiet --unit="cognition-rerun-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE="$RUN_ROOT/rpg_measure_cache" TMPDIR="$RUN_ROOT/tmp" "$@" \
    > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

make_tree() {
  mkdir -p "$RUN_ROOT/trees/$1" && git -C "$REPO" archive "$1" | tar -x -C "$RUN_ROOT/trees/$1" || abort "git archive of $1 failed"
}

stub_arm() {   # selftest only: a synthetic arm output; $3 = normal | void | mismatch
  "$PY" -I -B - "$KIT" "$1" "$2" "$3" "$OUT/$1_$2/corpus_tally.json" <<'PYEOF'
import json, os, sys
from collections import Counter
kit, test, arm, kind, path = sys.argv[1:6]
sys.path.insert(0, kit)
import cognition_rerun_tally_spy as rerun   # the real record control on a stub capture
events = 4
capture = rerun.TagCapture()
capture.reports.append({"tick": 500, "pillars": {"COGNITION": {"event_count": events, "raw_score": -8.0, "normalized_score": -0.064, "grade": "D", "status": "ok"}}})
capture.records["COGNITION"] = events - 1 if kind == "mismatch" else events
capture.tags["COGNITION"] = Counter({"acted_against_top_danger": capture.records["COGNITION"]})
problems = rerun.record_controls(capture)
doc = {"test": test, "verdict": "FAIL", "verdict_detail": f"stub {arm}", "anchors": {"COGNITION": {"status": "no-data"}}, "reports": capture.reports,
       "event_histogram": {"decision_divergence_detected": events}, "positive_control": "PASS", "problems": [],
       "tag_counts": {"COGNITION": dict(capture.tags["COGNITION"])}, "records_written": dict(capture.records),
       "record_control": "PASS" if not problems else "FAIL", "record_control_problems": problems}
json.dump(doc, open(path, "w"))
if kind == "void":
    print("CORPUS TALLY VOID: stub void"); sys.exit(1)
if problems:
    print("COGNITION RERUN VOID: " + "; ".join(problems)); sys.exit(1)
print(f"COGNITION RERUN OK {test} (stub)")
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
  ( cd "$RUN_ROOT/trees/$sha" && export PYTHONPATH="$RUN_ROOT/trees/$sha" && contained "${test}_$arm" "$PY" -B "$KIT/cognition_rerun_tally_spy.py" "$test" "$OUT/${test}_$arm/corpus_tally.json" ) \
    || void "$test $arm exit non-zero (see ${test}_$arm.out)"
}

if [ "$MODE" = dry ]; then
  BEFORE_FULL=$(full $BEFORE_SHA); AFTER_FULL=$(full $AFTER_SHA); IMPL2_FULL=$(full $IMPL2_SHA)
  D=$(mktemp -d "$SELFTEST_PARENT/cognition_rerun_dry.XXXXXX"); KIT=$D/kit
  BAD=$(stage_kit "$KIT") && echo "kit shas: ok (manifest $(sha256sum "$HERE/cognition_rerun_manifest.json" | cut -d' ' -f1)), staged in $KIT" || echo "kit shas: MISMATCH $BAD"
  echo "before $BEFORE_FULL  after $AFTER_FULL  impl-2 kit $IMPL2_FULL  root $ROOT (exists: $([ -e "$ROOT" ] && echo yes || echo no))"
  echo "preflight: $KIT/kit_preflight.py $KIT/cognition_rerun_manifest.json --tree <root>/trees/<before> --tree <root>/trees/<after> --ticks $PREFLIGHT_TICKS"
  for t in $TESTS; do for a in before after; do echo "arm $t $a: (cwd <root>/trees/<$a sha>) PYTHONPATH=<tree> $PY -B $KIT/cognition_rerun_tally_spy.py $t <root>/out/${t}_$a/corpus_tally.json"; done; done
  echo "each inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE=<root>/rpg_measure_cache TMPDIR=<root>/tmp"
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  exit 0
fi

if [ "$MODE" = selftest ]; then
  stage_kit "$KIT" > /dev/null || { echo "ABORT: kit shas mismatch"; exit 3; }
  i=0
  for scenario in "normal" "void:SR1000:before" "mismatch:UP500:after"; do
    i=$((i + 1)); OUT=$RUN_ROOT/scenario$i; LOG=$OUT/launcher.log; mkdir -p "$OUT"; STATUS=OK
    kind=${scenario%%:*}; rest=${scenario#*:}; s_test=${rest%%:*}; s_arm=${rest#*:}
    say "=== SELFTEST scenario $i: $scenario"
    for t in $TESTS; do for a in before after; do
      STUB_KIND=normal; [ "$kind" != normal ] && [ "$t" = "$s_test" ] && [ "$a" = "$s_arm" ] && STUB_KIND=$kind
      run_arm "$t" "$a" "stub"
    done; done
    "$PY" -I -B "$KIT/cognition_rerun_summary.py" "$OUT" --out "$OUT/rerun.md" > /dev/null 2>&1; say "summary rc=$? arms run: $(grep -c '^ARM ' "$LOG") VOID lines: $(grep -c '^VOID: ' "$LOG") STATUS $STATUS"
  done
  echo "SELFTEST done; outputs in $RUN_ROOT (nothing under $ROOT)"
  exit 0
fi

BEFORE_FULL=$(full $BEFORE_SHA); AFTER_FULL=$(full $AFTER_SHA)
[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT" "$RUN_ROOT/tmp" "$RUN_ROOT/rpg_measure_cache"
BAD=$(stage_kit "$KIT") || abort "kit file(s) not at the manifest sha: $BAD"
say "== run GO $GO, manifest $(sha256sum "$KIT/cognition_rerun_manifest.json" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), before $BEFORE_FULL after $AFTER_FULL impl-2 kit $IMPL2_SHA, $(date -Is)"
for s in $BEFORE_FULL $AFTER_FULL; do make_tree "$s"; tree_check "$s" "${s:0:9}_before" || abort "tree ${s:0:9} differs from ls-tree before the run"; done

host_ok || abort "host not free before the preflight"
if ! ( cd "$RUN_ROOT" && contained preflight "$PY" -B "$KIT/kit_preflight.py" "$KIT/cognition_rerun_manifest.json" --tree "$RUN_ROOT/trees/$BEFORE_FULL" \
      --tree "$RUN_ROOT/trees/$AFTER_FULL" --ticks "$PREFLIGHT_TICKS" --python "$PY" --heavy-words "$HEAVY_WORDS" --out "$OUT/preflight.md" ); then
  void "PREFLIGHT failed (see preflight.out / preflight.md): no real arm was run"
else
  say "PREFLIGHT passed on both trees"
  for s in $BEFORE_FULL $AFTER_FULL; do tree_check "$s" "${s:0:9}_after_preflight" || abort "tree ${s:0:9} changed by the preflight"; done
  for t in $TESTS; do run_arm "$t" before "$BEFORE_FULL"; run_arm "$t" after "$AFTER_FULL"; done
  "$PY" -I -B "$KIT/cognition_rerun_summary.py" "$OUT" --out "$OUT/rerun.md" > "$OUT/summary.out" 2>&1 || void "summary failed"
fi

for s in $BEFORE_FULL $AFTER_FULL; do tree_check "$s" "${s:0:9}_after" || void "tree ${s:0:9} changed by the run"; done
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
