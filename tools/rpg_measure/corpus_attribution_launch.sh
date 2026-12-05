#!/bin/bash
# GF123 / FE42 attribution read (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT, Scope B).
# Usage: corpus_attribution_launch.sh dry                    checks and the printed commands; NO simulation, nothing written
#        corpus_attribution_launch.sh selftest               the gate path with STUB arm outputs (no simulation; temp dir only): shows each gate stops only its own test
#        corpus_attribution_launch.sh preflight <go-ref>     R0: fresh trees of main and 2df2a59a6, kit_preflight.py (fixture = a real GF123 run), tree checks, seal
#        corpus_attribution_launch.sh run <go-ref>           R1: per test (GF123 then FE42): main x2 -> GATE0; 2df2a59a6, c505357b3 -> GATE1; 346c2dc78 only if both passed
#        corpus_attribution_launch.sh tree <go-ref>          R2: ONE fresh tree (fbc9e2f0e, #955's anchor commit), FE42 then GF123 then FE123, ONE process each, no gates;
#                                                            each failing pillar is read against that tree's own fixture anchor (summary `single`)
# A gate STOP stops only its own test, is written as a labelled line (GATE0/GATE1 ... FLAKY|WINDOW-WRONG|MISSING), and never makes this script exit non-zero.
# GATE0 DIGEST-ONLY (verdict and every pillar value equal, only the event digest differs) is labelled too, and that test goes on to GATE1.
# Each R is its own root (STOP if it exists) with fresh `git archive` trees; one process at a time in its OWN systemd-run scope (MemoryMax=3G, no swap),
# taskset -c 4-5, setsid, timeout; PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONHASHSEED=0, RPG_MEASURE_CACHE and TMPDIR on /data. Refuses to start (and before every
# process) while anything else is pinned to cpus 4-5 or MemAvailable < 3 GB. Tree checks against `git ls-tree -r` before and after. Deletes nothing; seal LAST.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${CORPUS_ATTR_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${CORPUS_ATTR_ROOT:-/data/vboxuser/corpus-attribution}
MAIN_SHA=19043cc2bd50b73714d0d2585e1b86f87c9f3a6c
BASE_SHA=2df2a59a6281f7d5f03f1ec9137b75663909342f
MID_SHA=346c2dc78
RED_SHA=c505357b39525f6997c781f7cec07b98d5984c4f
PIN_SHA=fbc9e2f0ede37e8164ea948bf3580c1199cbe789   # PR #955 branch commit that wrote the three anchors; not on main, in the shared object store
TREE_TESTS="FE42 GF123 FE123"
TESTS="GF123 FE42"
CPUS=4-5
TIMEOUT_S=3600
HEAVY_WORDS='arm_child|d1_own_job_spy|hold_spy|tally_spy|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window'   # RPG_HEAVY_WORDS of busy_gate.sh
MANIFEST=$HERE/corpus_attribution_manifest.json
SPY=$HERE/corpus_test_tally_spy.py
SUMMARY=$HERE/corpus_attribution_summary.py
PREFLIGHT=$HERE/kit_preflight.py
TREECHECK=$HERE/person_attack_tree_check.py
case "$MODE" in dry|selftest) ;; preflight|run|tree) [ -n "$GO" ] || { echo "ABORT: $MODE needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | selftest | preflight <go-ref> | run <go-ref> | tree <go-ref>"; exit 2 ;; esac
full() { git -C "$REPO" rev-parse "$1^{commit}" 2>/dev/null || { echo "ABORT: $1 is not a commit in $REPO"; exit 3; }; }
MAIN_FULL=$(full $MAIN_SHA); BASE_FULL=$(full $BASE_SHA); MID_FULL=$(full $MID_SHA); RED_FULL=$(full $RED_SHA); PIN_FULL=$(full $PIN_SHA)
case "$MODE" in run) RUN_ROOT=$ROOT/r1 ;; tree) RUN_ROOT=$ROOT/r2 ;; selftest) RUN_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/corpus_attr_selftest.XXXXXX") ;; *) RUN_ROOT=$ROOT/r0 ;; esac
OUT=$RUN_ROOT/out
LOG=$OUT/launcher.log
STATUS=OK

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$LOG"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }
void() { [ -d "$OUT" ] && echo "VOID: $1" >> "$OUT/VOID_REASONS"; say "VOID: $1"; STATUS=VOID; }

kit_shas_ok() {
  "$PY" -I -B - "$MANIFEST" <<'PYEOF'
import hashlib, json, os, sys
m = json.load(open(sys.argv[1])); base = os.path.dirname(sys.argv[1]); bad = []
for f in m["files"]:
    got = hashlib.sha256(open(os.path.join(base, f["path"]), "rb").read()).hexdigest()
    if got != f["sha256"]: bad.append(f"{f['path']} {got} != {f['sha256']}")
print("\n".join(bad)); sys.exit(1 if bad else 0)
PYEOF
}

pinned_elsewhere() {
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
  "$PY" -I -B "$TREECHECK" --repo "$REPO" --sha "$1" --tree "$RUN_ROOT/trees/$1" > "$OUT/treecheck_$2.txt" 2>&1
  local rc=$?
  say "tree check $2: rc=$rc $(tail -1 "$OUT/treecheck_$2.txt")"
  return $rc
}

contained() {   # $1 label, rest: the command
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="corpus-attr-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE="$RUN_ROOT/rpg_measure_cache" TMPDIR="$RUN_ROOT/tmp" "$@" \
    > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

make_tree() {
  mkdir -p "$RUN_ROOT/trees/$1" && git -C "$REPO" archive "$1" | tar -x -C "$RUN_ROOT/trees/$1" || abort "git archive of $1 failed"
}

stub_arm() {   # selftest only: write a synthetic arm output for (test, arm) under the scenario in $STUB_SCENARIO
  "$PY" -I -B - "$1" "$2" "$OUT/$1_$2/corpus_tally.json" "$STUB_SCENARIO" <<'PYEOF'
import json, sys
test, arm, path, scenario = sys.argv[1:5]
rule = dict(item.split("=") for item in scenario.split(",") if item)   # e.g. GF123=flaky,FE42=normal
kind = rule.get(test, "normal")
verdict = {"main1": "FAIL", "main2": "FAIL", "base": "PASS", "mid": "FAIL", "red": "FAIL"}[arm]
if kind == "window_wrong" and arm == "base":
    verdict = "FAIL"
score = 1.0 + (0.5 if kind == "flaky" and arm == "main2" else 0.0)
import os
runs = os.path.join(os.path.dirname(path), "engine_data_runs", "run")
os.makedirs(runs, exist_ok=True)
stamp = "t2" if kind == "digest_only" and arm == "main2" else "t1"
with open(os.path.join(runs, "simulation_events.jsonl"), "w") as fh:
    fh.write(json.dumps({"event_id": arm, "run_id": arm, "tick": 1, "event_type": "x", "payload": {"v": 1}}) + "\n")
    fh.write(json.dumps({"event_id": arm, "run_id": arm, "tick": 2, "event_type": "y", "payload": {"created_at": stamp}}) + "\n")
pillar = {"raw_score": score * 200, "event_count": 10, "normalized_score": score, "grade": "A", "status": "ok", "last_event_tick": 200, "tick": 200}
doc = {"test": test, "verdict": verdict, "verdict_detail": f"stub {arm}", "anchors": {"NARRATIVE": {"grade": "A", "score": 1.0}, "COMBAT": {"grade": "A", "score": 1.0}},
       "reports": [{"tick": 200, "pillars": {"NARRATIVE": pillar, "COMBAT": dict(pillar)}}], "event_digest": "stub" + ("x" if kind in ("flaky", "digest_only") and arm == "main2" else ""), "engine_runs_moved_to": os.path.dirname(runs),
       "positive_control": "PASS", "problems": [], "elapsed_s": 0}
json.dump(doc, open(path, "w"))
print(f"CORPUS TALLY OK {test} {verdict} (stub)")
PYEOF
}

run_arm() {   # $1 test, $2 arm key, $3 full sha
  local test=$1 key=$2 sha=$3
  mkdir -p "$OUT/${test}_$key"
  if [ "$MODE" = selftest ]; then say "ARM $test $key ($sha)"; stub_arm "$test" "$key" >> "$LOG"; return 0; fi
  host_ok || abort "host not free before $test $key"
  ( cd "$RUN_ROOT/trees/$sha" && export PYTHONPATH="$RUN_ROOT/trees/$sha" && contained "${test}_$key" "$PY" -B "$SPY" "$test" "$OUT/${test}_$key/corpus_tally.json" ) \
    || void "$test $key exit non-zero (see ${test}_$key.out)"
}

gate() {   # $1 gate0|gate1, $2 test, $3 $4 arm keys -> echoes the outcome word, logs the labelled line
  local line
  line=$("$PY" -I -B "$SUMMARY" "$1" "$OUT/$2_$3/corpus_tally.json" "$OUT/$2_$4/corpus_tally.json" 2>&1)
  say "$line"
  echo "$line" | awk '{print $3}' | tr -d ':'
}

run_test_arms() {   # $1 test: the gated sequence; a STOP returns for THIS test only
  local test=$1 g0 g1
  run_arm "$test" main1 "$MAIN_FULL"; run_arm "$test" main2 "$MAIN_FULL"
  g0=$(gate gate0 "$test" main1 main2 | tail -1)
  case "$g0" in DETERMINISTIC|DIGEST-ONLY) ;; *) say "STOP $test after GATE0 ($g0); the other test goes on"; return 0 ;; esac   # DIGEST-ONLY goes on
  run_arm "$test" base "$BASE_FULL"; run_arm "$test" red "$RED_FULL"
  g1=$(gate gate1 "$test" base red | tail -1)
  [ "$g1" = WINDOW-OK ] || { say "STOP $test after GATE1 ($g1); the other test goes on"; return 0; }
  run_arm "$test" mid "$MID_FULL"
  say "DONE $test (all five arms)"
}

if [ "$MODE" = dry ]; then
  BAD=$(kit_shas_ok) && echo "kit shas: ok (manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1))" || echo "kit shas: MISMATCH $BAD"
  echo "main $MAIN_FULL  base $BASE_FULL  mid $MID_FULL  red $RED_FULL  root $ROOT (r0 exists: $([ -e "$ROOT/r0" ] && echo yes || echo no); r1 exists: $([ -e "$ROOT/r1" ] && echo yes || echo no); r2 exists: $([ -e "$ROOT/r2" ] && echo yes || echo no))"
  echo "tree mode: pin $PIN_FULL, tests $TREE_TESTS, one process each, summary single"
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  echo "arm: (cwd <tree>) PYTHONPATH=<tree> $PY -B $SPY <GF123|FE42> <root>/r1/out/<test>_<arm>/corpus_tally.json"
  echo "each inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE=<root>/rpg_measure_cache TMPDIR=<root>/tmp"
  echo "R0: SOCIAL-style kit_preflight on trees $MAIN_FULL and $BASE_FULL, --ticks 200, CORPUS_TALLY_KEEP_DIR=<root>/r0/out/keep"
  exit 0
fi

BAD=$(kit_shas_ok) || abort "kit file(s) not at the manifest sha: $BAD"
if [ "$MODE" = selftest ]; then
  i=0
  for STUB_SCENARIO in "GF123=flaky,FE42=normal" "GF123=window_wrong,FE42=flaky" "GF123=normal,FE42=normal" "GF123=digest_only,FE42=flaky"; do
    i=$((i + 1)); OUT=$RUN_ROOT/scenario$i; LOG=$OUT/launcher.log; mkdir -p "$OUT"   # a fresh dir per scenario: nothing is removed
    say "=== SELFTEST scenario $i: $STUB_SCENARIO"
    for t in $TESTS; do run_test_arms "$t"; done
    "$PY" -I -B "$SUMMARY" report "$OUT" > "$OUT/report.md" 2>&1; say "report rc=$? ($(grep -c '^- GATE' "$OUT/report.md") gate lines)"
  done
  echo "SELFTEST done; outputs in $RUN_ROOT (a temp dir; nothing under $ROOT)"
  exit 0
fi

[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT" "$RUN_ROOT/tmp" "$RUN_ROOT/rpg_measure_cache"
say "== $MODE GO $GO, kit manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), main $MAIN_FULL base $BASE_FULL mid $MID_FULL red $RED_FULL, $(date -Is)"
if [ "$MODE" = preflight ]; then SHAS="$MAIN_FULL $BASE_FULL"; elif [ "$MODE" = tree ]; then SHAS="$PIN_FULL"; else SHAS="$MAIN_FULL $BASE_FULL $MID_FULL $RED_FULL"; fi
for s in $SHAS; do make_tree "$s"; tree_check "$s" "${s:0:9}_before" || abort "tree ${s:0:9} differs from ls-tree before the run"; done

if [ "$MODE" = preflight ]; then
  host_ok || abort "host not free"
  ( cd "$RUN_ROOT" && export CORPUS_TALLY_KEEP_DIR="$OUT/keep" && contained preflight "$PY" -B "$PREFLIGHT" "$MANIFEST" --tree "$RUN_ROOT/trees/$MAIN_FULL" \
      --tree "$RUN_ROOT/trees/$BASE_FULL" --ticks 200 --python "$PY" --heavy-words "$HEAVY_WORDS" --out "$OUT/preflight.md" ) \
    || void "preflight exit non-zero (see preflight.out / preflight.md)"
elif [ "$MODE" = tree ]; then
  for t in $TREE_TESTS; do run_arm "$t" tree "$PIN_FULL"; done   # a VOID arm is logged and the next test still runs
  "$PY" -I -B "$SUMMARY" single "$OUT" --tree "fbc9e2f0e (#955 anchor commit)" --tests "${TREE_TESTS// /,}" --out "$OUT/tree_read.md" > "$OUT/summary.out" 2>&1 || void "summary failed"
else
  for t in $TESTS; do run_test_arms "$t"; done
  "$PY" -I -B "$SUMMARY" report "$OUT" --out "$OUT/attribution.md" > "$OUT/summary.out" 2>&1 || void "summary failed"
fi

for s in $SHAS; do tree_check "$s" "${s:0:9}_after" || void "tree ${s:0:9} changed by the run"; done
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
