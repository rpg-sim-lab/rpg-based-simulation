#!/bin/bash
# Brief A re-anchor (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT; owner YES #1045 7441616415): 3 rows of grade_anchors.json by the audit_mode route.
# Usage: reanchor_brief_a_launch.sh dry                         checks and the printed commands; NO simulation, nothing written
#        reanchor_brief_a_launch.sh selftest                    stub rows through pre -> the tree's real simq_reanchor -> post, in a temp dir (no simulation): shows each STOP
#        reanchor_brief_a_launch.sh run <go-ref> <tree-sha>     root r4: ONE fresh archive of <tree-sha>; ONE process = simq_audit_rows --workers 1 (FE42 x2, GF123 x2, one
#                                                               calibrate_simq --audit-mode child at a time); pre check; simq_reanchor --only both keys --exclude every
#                                                               other pillar, writing ONLY into the out dir; post check; tree check; seal LAST
# A STOP (pair not identical, audit flags not recorded, a value not the approved one, a written row outside the three) means the written fixture is not used: report it.
# The full table is printed to the log. Producer's delete swapped for a move; rows unchanged (tests/tools/test_reanchor_brief_a_check.py). The repo fixture is never written by this script. Same run rules as corpus_attribution_launch.sh: own systemd-run scope (MemoryMax=3G, no swap), setsid, taskset -c 4-5,
# timeout, PYTHONDONTWRITEBYTECODE=1, python -B, PYTHONHASHSEED=0, RPG_MEASURE_CACHE and TMPDIR on /data; refuses while anything else is pinned to 4-5 or
# MemAvailable < 3 GB; tree check against `git ls-tree -r` before and after; deletes nothing (run dirs are MOVED out by reanchor_audit_rows_keep.py).
set -u
MODE=${1:-}
GO=${2:-}
TREE_SHA=${3:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${CORPUS_ATTR_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${CORPUS_ATTR_ROOT:-/data/vboxuser/corpus-attribution}
R1_OUT=$ROOT/r1/out   # read only: R1's sealed main runs, cross-checked against the approved values
FIXTURE=tests/simulation_quality/fixtures/grade_anchors.json
FE42=frontier_extended_seed42_200t
GF123=generated_frontier_3_42_seed123_200t
CPUS=4-5
TIMEOUT_S=5400
MANIFEST=$HERE/reanchor_brief_a_manifest.json
ROWS=$HERE/reanchor_audit_rows_keep.py
CHECK=$HERE/reanchor_brief_a_check.py
TREECHECK=$HERE/person_attack_tree_check.py
case "$MODE" in dry|selftest) ;; run) [ -n "$GO" ] && [ -n "$TREE_SHA" ] || { echo "ABORT: run needs <go-ref> <tree-sha>"; exit 3; } ;; *) echo "usage: $0 dry | selftest | run <go-ref> <tree-sha>"; exit 2 ;; esac
case "$MODE" in run) RUN_ROOT=$ROOT/r4 ;; selftest) RUN_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/reanchor_selftest.XXXXXX") ;; *) RUN_ROOT=$ROOT/r4 ;; esac
OUT=$RUN_ROOT/out
LOG=$OUT/launcher.log
STATUS=OK

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$LOG"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }
void() { [ -d "$OUT" ] && echo "VOID: $1" >> "$OUT/VOID_REASONS"; say "VOID: $1"; STATUS=VOID; }
stop() { [ -d "$OUT" ] && echo "STOP: $1" >> "$OUT/STOP_REASONS"; say "STOP: $1"; STATUS=STOP; }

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

tree_check() {   # $1 label
  "$PY" -I -B "$TREECHECK" --repo "$REPO" --sha "$TREE_FULL" --tree "$TREE" > "$OUT/treecheck_$1.txt" 2>&1
  local rc=$?
  say "tree check $1: rc=$rc $(tail -1 "$OUT/treecheck_$1.txt")"
  return $rc
}

contained() {   # $1 label, rest: the command
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="reanchor-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE="$RUN_ROOT/rpg_measure_cache" TMPDIR="$RUN_ROOT/tmp" "$@" \
    > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

check_and_reanchor() {   # $1 = dir holding rows.jsonl; $2 = the tree whose fixture and simq_reanchor are used; $3 = r1 dir or "": pre -> simq_reanchor -> post
  local rows=$1/rows.jsonl tree=$2 r1=$3
  "$PY" -I -B "$CHECK" exclude --fixture "$tree/$FIXTURE" --out "$1/exclude.tsv" >> "$LOG" 2>&1 || { stop "exclusion list: $(tail -1 "$LOG")"; return 0; }
  local line
  line=$("$PY" -I -B "$CHECK" pre --rows "$rows" --fixture "$tree/$FIXTURE" ${r1:+--r1 "$r1"} 2>&1); say "$line"
  case "$line" in "REANCHOR CHECK pre OK"*) ;; *) stop "pre check (nothing re-anchored)"; return 0 ;; esac
  ( cd "$tree" && PYTHONPATH="$tree" PYTHONDONTWRITEBYTECODE=1 "$PY" -B -m tools.test_architecture.simq_reanchor --rows "$rows" --fixture "$tree/$FIXTURE" \
      --out "$1/new_grade_anchors.json" --table "$1/reanchor_table.tsv" --exclude "$1/exclude.tsv" --only "$FE42" --only "$GF123" ) > "$1/simq_reanchor.out" 2>&1
  local rc=$?
  say "simq_reanchor rc=$rc: $(tail -1 "$1/simq_reanchor.out")"
  [ $rc -eq 0 ] || { stop "simq_reanchor refused (see simq_reanchor.out)"; return 0; }
  line=$("$PY" -I -B "$CHECK" post --fixture "$tree/$FIXTURE" --new "$1/new_grade_anchors.json" --table "$1/reanchor_table.tsv" --exclude "$1/exclude.tsv" 2>&1); say "$line"
  say "--- full table ($1/reanchor_table.tsv):"; say "$(cat "$1/reanchor_table.tsv")"; say "---"
  case "$line" in "REANCHOR CHECK post OK"*) say "RESULT OK: new_grade_anchors.json moves exactly the 3 approved rows" ;; *) stop "post check (the written fixture is NOT to be used)" ;; esac
}

stub_rows() {   # selftest only: $1 scenario, $2 out dir. Rows built from the repo fixture's anchors, the 3 rows at the approved values unless the scenario says otherwise
  "$PY" -I -B - "$1" "$2/rows.jsonl" "$REPO/$FIXTURE" "$FE42" "$GF123" <<'PYEOF'
import json, sys
scenario, path, fixture_path, fe, gf = sys.argv[1:6]
fixture = json.load(open(fixture_path))
approved = {(fe, "NARRATIVE"): ("A", 1.4314720812182742), (gf, "COMBAT"): ("B", 0.20707070707070707), (gf, "NARRATIVE"): ("A", 1.865)}
rows = []
for key in (fe, gf):
    for rep in (1, 2):
        pillars = {}
        for name, anchor in fixture[key].items():
            if anchor.get("status") == "no-data":
                pillars[name] = {"grade": None, "norm": None, "raw": 0.0, "events": 0, "status": "no-data", "min_events": anchor["min_events"]}
            else:
                grade, score = approved.get((key, name), (anchor["grade"], anchor["score"]))
                pillars[name] = {"grade": grade, "norm": score, "raw": score * 50, "events": 9}
        if scenario == "flaky" and key == gf and rep == 2:
            pillars["COMBAT"]["norm"] = 0.25
        if scenario == "value_differs" and key == fe:
            pillars["NARRATIVE"]["norm"] = 1.5
        if scenario == "excluded_row_moves" and key == gf:
            pillars["WORLD"] = {"grade": "D", "norm": 0.05, "raw": 2.5, "events": 9}
        audit = not (scenario == "not_audit" and rep == 1)
        rows.append({"key": key, "rep": rep, "exit": 0, "wall_s": 0.0, "run_id": f"stub-{key}-{rep}", "audit_mode": audit, "signals_zeroed": True, "pillars": pillars, "overall": ["A", 1.0]})
open(path, "w").write("".join(json.dumps(r) + "\n" for r in rows))
PYEOF
}

if [ "$MODE" = dry ]; then
  BAD=$(kit_shas_ok) && echo "kit shas: ok (manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1))" || echo "kit shas: MISMATCH $BAD"
  echo "root $RUN_ROOT (exists: $([ -e "$RUN_ROOT" ] && echo yes || echo no)); R1 cross-check $R1_OUT"
  "$PY" -I -B "$CHECK" pre --rows /dev/null --fixture "$REPO/$FIXTURE" --r1 "$R1_OUT" 2>&1 | sed 's/^/pre check on an empty rows file (expected STOP for the missing pairs only): /'
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  echo "run: (cwd <tree>) PYTHONPATH=<tree> REANCHOR_KEEP_DIR=<root>/out/keep $PY -B $ROWS --fixture $FIXTURE --out <root>/out/audit --workers 1 --key $FE42 --key $GF123"
  echo "inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 RPG_MEASURE_CACHE=<root>/rpg_measure_cache TMPDIR=<root>/tmp"
  echo "then: check pre (--r1 $R1_OUT) -> simq_reanchor --only $FE42 --only $GF123 --exclude <out>/audit/exclude.tsv (writes into <out>/audit only) -> check post"
  exit 0
fi

BAD=$(kit_shas_ok) || abort "kit file(s) not at the manifest sha: $BAD"
if [ "$MODE" = selftest ]; then
  i=0
  for SCENARIO in ok flaky value_differs not_audit excluded_row_moves; do
    i=$((i + 1)); OUT=$RUN_ROOT/scenario$i; LOG=$OUT/launcher.log; mkdir -p "$OUT"; STATUS=OK
    say "=== SELFTEST scenario $i: $SCENARIO"
    stub_rows "$SCENARIO" "$OUT"
    check_and_reanchor "$OUT" "$REPO" ""
    say "scenario $i STATUS $STATUS"
  done
  echo "SELFTEST done; outputs in $RUN_ROOT (a temp dir; nothing under $ROOT; the repo fixture is only read)"
  exit 0
fi

TREE_FULL=$(git -C "$REPO" rev-parse "$TREE_SHA^{commit}" 2>/dev/null) || abort "$TREE_SHA is not a commit in $REPO"
TREE=$RUN_ROOT/trees/$TREE_FULL
[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT/audit" "$OUT/keep" "$RUN_ROOT/tmp" "$RUN_ROOT/rpg_measure_cache" "$TREE"
say "== run GO $GO, tree $TREE_FULL, kit manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), $(date -Is)"
git -C "$REPO" archive "$TREE_FULL" | tar -x -C "$TREE" || abort "git archive of $TREE_FULL failed"
tree_check before || abort "tree differs from ls-tree before the run"
host_ok || abort "host not free"
( cd "$TREE" && export PYTHONPATH="$TREE" REANCHOR_KEEP_DIR="$OUT/keep" && contained audit_rows "$PY" -B "$ROWS" --fixture "$FIXTURE" --out "$OUT/audit" --workers 1 --key "$FE42" --key "$GF123" ) \
  || void "audit_rows exit non-zero (see audit_rows.out)"
if [ "$STATUS" = OK ]; then   # positive control of the wrap: producer L76 calls delete_data_run_paths through its module global, so the rebinding must catch all 4
  line=$("$PY" -I -B "$CHECK" kept --rows "$OUT/audit/rows.jsonl" --keep-dir "$OUT/keep/engine_runs" --tree "$TREE" 2>&1); say "$line"
  case "$line" in "REANCHOR CHECK kept OK"*) ;; *) void "wrap positive control: $line" ;; esac
fi
tree_check after || void "tree changed by the run"
if [ "$STATUS" = OK ]; then check_and_reanchor "$OUT/audit" "$TREE" "$R1_OUT"; else say "no check: the run is VOID"; fi
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
