#!/bin/bash
# Items 3+4 corpus pass (TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED, TCK-20261024-SIMQ-V1-HELD-ROWS-NEED-A-CAUSE).
# Usage: corpus_pass_launch.sh dry                         checks and the printed plan; NO simulation, nothing written
#        corpus_pass_launch.sh selftest                    stub arms through the summary and the contract read (no simulation; a fresh temp dir per scenario)
#        corpus_pass_launch.sh run <go-ref> <T-sha>        root r5: fresh git archives of T (<T-sha>) and PRE (096cd7414, main just before #1068); 9 processes, one at a time:
#                                                          T: FE42, GF123 (Brief A keys), URB42 x2, FLW123, URB123, HERO; PRE: URB42, HERO
# Each process is the spy (corpus_test_tally_spy.py) running the tree's OWN corpus test function by name, in its OWN systemd-run scope (MemoryMax=3G, no swap), setsid,
# taskset -c 4-5, timeout; PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONHASHSEED=0, TMPDIR and RPG_MEASURE_CACHE on /data. A test function missing on a tree makes THAT arm
# VOID, labelled, never adapted; a VOID arm does not stop the next one. file:line of every test function on each tree is logged. Tree checks against `git ls-tree -r`
# before and after; deletes nothing; no fixture, test or known-red is touched; seal LAST.
set -u
MODE=${1:-}
GO=${2:-}
T_SHA=${3:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${CORPUS_ATTR_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${CORPUS_ATTR_ROOT:-/data/vboxuser/corpus-attribution}
PRE_SHA=096cd7414deda9ba50f87dbee629f9ac689c3fbc   # main just before #1068 (d9e144669^): has #1072, lacks #1068
R4_ROWS=$ROOT/r4/out/audit/rows.jsonl              # read only: the audit rows the Brief A keys are compared with
TESTFILE=tests/unit/worldassembly/test_corpus_diversity.py
CPUS=4-5
TIMEOUT_S=5400
MANIFEST=$HERE/corpus_pass_manifest.json
SPY=$HERE/corpus_test_tally_spy.py
SUMMARY=$HERE/corpus_pass_summary.py
CONTRACTS=$HERE/contract_volume_read.py
TREECHECK=$HERE/person_attack_tree_check.py
# arm dir | test label | tree (T or PRE)
ARMS="FE42_T:FE42:T GF123_T:GF123:T URB42_T1:URB42:T URB42_T2:URB42:T URB42_PRE:URB42:PRE FLW123_T:FLW123:T URB123_T:URB123:T HERO_T:HERO:T HERO_PRE:HERO:PRE"
case "$MODE" in dry|selftest) ;; run) [ -n "$GO" ] && [ -n "$T_SHA" ] || { echo "ABORT: run needs <go-ref> <T-sha>"; exit 3; } ;; *) echo "usage: $0 dry | selftest | run <go-ref> <T-sha>"; exit 2 ;; esac
case "$MODE" in selftest) RUN_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/corpus_pass_selftest.XXXXXX") ;; *) RUN_ROOT=$ROOT/r5 ;; esac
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

test_func() {   # $1 label -> the spy's test function name
  "$PY" -I -B - "$SPY" "$1" <<'PYEOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("spy", sys.argv[1]); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
print(mod.TESTS[sys.argv[2]][0])
PYEOF
}

tree_dir() { case "$1" in T) echo "$RUN_ROOT/trees/$T_FULL" ;; PRE) echo "$RUN_ROOT/trees/$PRE_FULL" ;; esac; }
tree_sha() { case "$1" in T) echo "$T_FULL" ;; PRE) echo "$PRE_FULL" ;; esac; }

tree_check() {   # $1 T|PRE, $2 label
  "$PY" -I -B "$TREECHECK" --repo "$REPO" --sha "$(tree_sha "$1")" --tree "$(tree_dir "$1")" > "$OUT/treecheck_$2.txt" 2>&1
  local rc=$?
  say "tree check $2: rc=$rc $(tail -1 "$OUT/treecheck_$2.txt")"
  return $rc
}

contained() {   # $1 label, rest: the command
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="corpuspass-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE="$RUN_ROOT/rpg_measure_cache" TMPDIR="$RUN_ROOT/tmp" "$@" \
    > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

log_test_lines() {   # file:line of every test function on each tree
  local pair label tree func line
  for pair in $ARMS; do
    label=$(echo "$pair" | cut -d: -f2); tree=$(echo "$pair" | cut -d: -f3); func=$(test_func "$label")
    line=$(grep -n "^def $func(" "$(tree_dir "$tree")/$TESTFILE" | head -1 | cut -d: -f1)
    say "TESTFN $tree $label $TESTFILE:${line:-MISSING} $func"
  done | sort -u
}

stub_arm() {   # selftest only: $1 arm dir, $2 label, $3 T|PRE, $4 scenario
  "$PY" -I -B - "$1" "$2" "$3" "$4" "$OUT/$1" "$REPO/tests/simulation_quality/fixtures/grade_anchors.json" <<'PYEOF'
import json, os, sys
arm, label, tree, scenario, out, fixture_path = sys.argv[1:7]
keys = {"FE42": "frontier_extended_seed42_200t", "GF123": "generated_frontier_3_42_seed123_200t", "URB42": "urban_political_seed42_200t", "FLW123": "frontier_living_world_seed123_200t",
        "URB123": "urban_political_seed123_1000t", "HERO": "hero_guild_routing_seed42_1000t"}
fixture = json.load(open(fixture_path))
anchors = fixture[keys[label]]
pillars = {}
for name, anchor in anchors.items():
    if anchor.get("status") == "no-data":
        pillars[name] = {"raw_score": 0.0, "event_count": 1, "normalized_score": None, "grade": None, "status": "no-data", "last_event_tick": 0, "tick": 200}
    else:
        pillars[name] = {"raw_score": anchor["score"] * 50, "event_count": 9, "normalized_score": anchor["score"] * (0.5 if tree == "T" and name in ("SOCIAL", "COMBAT") else 1.0),
                         "grade": anchor["grade"], "status": "ok", "last_event_tick": 200, "tick": 200}
runs = os.path.join(out, "engine_data_runs", "run")
os.makedirs(runs, exist_ok=True)
rows = []
for i in range(1, 9):
    rows.append({"tick": i, "entity_id": i, "event_type": "entity_killed" if (tree == "T" and i == 3) else "x", "payload": {}})
    for kind, scale in (("recruit", 1 if tree == "PRE" else 2),):
        for n in range(scale):
            rows.append({"tick": i, "entity_id": i, "event_type": "contract_offer_created", "payload": {"contract_id": f"cnt_{kind}_{i}_42_{n}"}})
    if label == "HERO":
        rows += [{"tick": 10 * i, "entity_id": i, "event_type": "decision_divergence_detected", "payload": {}}] * (2 if tree == "T" else 1)
with open(os.path.join(runs, "simulation_events.jsonl"), "w") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
with open(os.path.join(runs, "entity_personality_snapshots.jsonl"), "w") as fh:
    for i in range(1, 9):
        fh.write(json.dumps({"entity_id": i, "tick": 1, "role": 4, "class_id": "NOVICE"}) + "\n")
digest = "d1" if scenario != "flaky" or arm != "URB42_T2" else "d2"
doc = {"test": label, "test_function": "stub", "tree": tree, "verdict": "FAIL" if tree == "T" and label in ("URB42", "FLW123") else "PASS", "verdict_detail": "stub", "anchors": anchors,
       "reports": [{"tick": 200, "pillars": pillars}], "event_digest": digest, "engine_runs_moved_to": os.path.dirname(runs), "positive_control": "PASS", "problems": [], "elapsed_s": 0}
json.dump(doc, open(os.path.join(out, "corpus_tally.json"), "w"))
print(f"CORPUS TALLY OK {label} {doc['verdict']} (stub)")
PYEOF
}

run_arm() {   # $1 arm dir, $2 label, $3 T|PRE, $4 scenario (selftest only)
  local arm=$1 label=$2 tree=$3 func dir line
  mkdir -p "$OUT/$arm"
  if [ "$MODE" = selftest ]; then
    if [ "${4:-}" = pre_missing ] && [ "$arm" = HERO_PRE ]; then void "$arm: test function missing on PRE (stub)"; return 0; fi
    say "ARM $arm ($label on $tree)"; stub_arm "$arm" "$label" "$tree" "${4:-ok}" >> "$LOG"; return 0
  fi
  func=$(test_func "$label"); dir=$(tree_dir "$tree")
  line=$(grep -n "^def $func(" "$dir/$TESTFILE" | head -1 | cut -d: -f1)
  [ -n "$line" ] || { void "$arm: $func is MISSING on $tree ($TESTFILE); arm skipped, not adapted"; return 0; }
  host_ok || abort "host not free before $arm"
  ( cd "$dir" && export PYTHONPATH="$dir" && contained "$arm" "$PY" -B "$SPY" "$label" "$OUT/$arm/corpus_tally.json" ) || void "$arm exit non-zero (see $arm.out)"
}

events_of() { find "$OUT/$1" -name simulation_events.jsonl 2>/dev/null | head -1; }

finish() {   # summary + contract read from the arms; $1 fixture
  "$PY" -I -B "$SUMMARY" "$OUT" --fixture "$1" --r4-rows "$R4_ROWS" --out "$OUT/pass_report.md" > "$OUT/summary.out" 2>&1 || void "summary failed (see summary.out)"
  local pre post
  pre=$(events_of URB42_PRE); post=$(events_of URB42_T1)
  if [ -n "$pre" ] && [ -n "$post" ]; then
    "$PY" -I -B "$CONTRACTS" --pre "$pre" --post "$post" --out "$OUT/contract_volume.md" > "$OUT/contracts.out" 2>&1 || void "contract read failed (see contracts.out)"
  else
    void "contract read: a URB42 event log is missing (PRE: ${pre:-none}, T: ${post:-none})"
  fi
}

if [ "$MODE" = dry ]; then
  BAD=$(kit_shas_ok) && echo "kit shas: ok (manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1))" || echo "kit shas: MISMATCH $BAD"
  git -C "$REPO" cat-file -e "$PRE_SHA^{commit}" && echo "PRE $PRE_SHA resolves; its parent chain: $(git -C "$REPO" log --format=%h -1 "$PRE_SHA")"
  echo "root $RUN_ROOT (exists: $([ -e "$RUN_ROOT" ] && echo yes || echo no)); r4 rows $R4_ROWS exists: $([ -f "$R4_ROWS" ] && echo yes || echo no)"
  for pair in $ARMS; do echo "arm ${pair%%:*}: test $(echo "$pair" | cut -d: -f2) on $(echo "$pair" | cut -d: -f3): $(test_func "$(echo "$pair" | cut -d: -f2)")"; done
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  echo "each: (cwd <tree>) PYTHONPATH=<tree> $PY -B $SPY <label> <root>/out/<arm>/corpus_tally.json inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE=<root>/rpg_measure_cache TMPDIR=<root>/tmp"
  exit 0
fi

BAD=$(kit_shas_ok) || abort "kit file(s) not at the manifest sha: $BAD"
if [ "$MODE" = selftest ]; then
  i=0
  for SCENARIO in ok pre_missing flaky; do
    i=$((i + 1)); OUT=$RUN_ROOT/scenario$i; LOG=$OUT/launcher.log; mkdir -p "$OUT"; STATUS=OK
    say "=== SELFTEST scenario $i: $SCENARIO"
    for pair in $ARMS; do run_arm "${pair%%:*}" "$(echo "$pair" | cut -d: -f2)" "$(echo "$pair" | cut -d: -f3)" "$SCENARIO"; done
    finish "$REPO/tests/simulation_quality/fixtures/grade_anchors.json"
    say "scenario $i STATUS $STATUS: $(grep -c . "$OUT/pass_report.md" 2>/dev/null) report lines, $(grep -c '^| ' "$OUT/contract_volume.md" 2>/dev/null) contract table rows"
  done
  echo "SELFTEST done; outputs in $RUN_ROOT (a temp dir; nothing under $ROOT)"
  exit 0
fi

T_FULL=$(git -C "$REPO" rev-parse "$T_SHA^{commit}" 2>/dev/null) || abort "$T_SHA is not a commit in $REPO"
PRE_FULL=$(git -C "$REPO" rev-parse "$PRE_SHA^{commit}" 2>/dev/null) || abort "$PRE_SHA is not a commit in $REPO"
[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT" "$RUN_ROOT/tmp" "$RUN_ROOT/rpg_measure_cache"
say "== run GO $GO, T $T_FULL, PRE $PRE_FULL, kit manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), $(date -Is)"
for t in T PRE; do
  mkdir -p "$(tree_dir $t)" && git -C "$REPO" archive "$(tree_sha $t)" | tar -x -C "$(tree_dir $t)" || abort "git archive of $t failed"
  tree_check "$t" "${t}_before" || abort "tree $t differs from ls-tree before the run"
done
log_test_lines
for pair in $ARMS; do run_arm "${pair%%:*}" "$(echo "$pair" | cut -d: -f2)" "$(echo "$pair" | cut -d: -f3)"; done
for t in T PRE; do tree_check "$t" "${t}_after" || void "tree $t changed by the run"; done
finish "$(tree_dir T)/tests/simulation_quality/fixtures/grade_anchors.json"
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
