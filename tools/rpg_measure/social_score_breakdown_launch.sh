#!/bin/bash
# The per-rule SOCIAL breakdown (TCK-20261202-SLOW-URBAN-POLITICAL-SEED42-1000T-SOCIAL-GRADE-UNOWNED): urban_political s42, A = 6021160c4 (main before #1061 fight XP), B = 183db2e9c.
# Usage: social_score_breakdown_launch.sh dry                    checks and the printed commands; NO simulation process, nothing written
#        social_score_breakdown_launch.sh preflight <go-ref>     R0: fresh trees, kit_preflight.py (100-tick fixture per tree), tree checks, seal
#        social_score_breakdown_launch.sh run <go-ref>           R1: fresh trees, A then B (1000 ticks each), tree checks, summary, seal
# Each R is its own root under $ROOT (STOP if it exists), with its own fresh `git archive` trees. One process at a time, in its OWN systemd-run scope (MemoryMax=3G, no swap),
# under taskset -c 4-5, setsid, PYTHONDONTWRITEBYTECODE=1 and python -B, TMPDIR on /data. Refuses to start (and before every process) while any other process is pinned to
# cpus 4-5 or MemAvailable < 3 GB. VOID on: a kit file at another sha than the manifest, a tree that differs from `git ls-tree -r` (before or after), a non-zero exit,
# a timeout. Deletes nothing; the seal (SHA256SUMS) is written LAST and nothing is edited after it.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
PY=${SOCIAL_BREAKDOWN_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
A_SHA=6021160c4655838c080f67e9b539f9352d5a8e3f
B_SHA=183db2e9cc19e61a0fabcae2821554838c6b4445
ROOT=${SOCIAL_BREAKDOWN_ROOT:-/data/vboxuser/social-score-breakdown}
WORLD=urban_political
SEED=42
TICKS=1000
FIXTURE_TICKS=100
CPUS=4-5
TIMEOUT_S=3600
HEAVY_WORDS='arm_child|d1_own_job_spy|hold_spy|tally_spy|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window'   # RPG_HEAVY_WORDS of busy_gate.sh
MANIFEST=$HERE/social_score_breakdown_manifest.json
SPY=$HERE/social_score_tally_spy.py
SUMMARY=$HERE/social_score_breakdown_summary.py
PREFLIGHT=$HERE/kit_preflight.py
TREECHECK=$HERE/person_attack_tree_check.py
EXPECT_A=42.108
EXPECT_B=31.599
case "$MODE" in dry) ;; preflight|run) [ -n "$GO" ] || { echo "ABORT: $MODE needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | preflight <go-ref> | run <go-ref>"; exit 2 ;; esac
A_FULL=$(git -C "$REPO" rev-parse "$A_SHA^{commit}" 2>/dev/null) || { echo "ABORT: $A_SHA is not a commit in $REPO"; exit 3; }
B_FULL=$(git -C "$REPO" rev-parse "$B_SHA^{commit}" 2>/dev/null) || { echo "ABORT: $B_SHA is not a commit in $REPO"; exit 3; }
RUN_ROOT=$ROOT/$( [ "$MODE" = run ] && echo r1 || echo r0 )
OUT=$RUN_ROOT/out
LOG=$OUT/launcher.log

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$LOG"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }
void() { [ -d "$OUT" ] && echo "VOID: $1" >> "$OUT/VOID_REASONS"; say "VOID: $1"; }

kit_shas_ok() {   # every kit file the manifest names is at its sha256
  "$PY" -I -B - "$MANIFEST" <<'PYEOF'
import hashlib, json, os, sys
m = json.load(open(sys.argv[1])); base = os.path.dirname(sys.argv[1]); bad = []
for f in m["files"]:
    got = hashlib.sha256(open(os.path.join(base, f["path"]), "rb").read()).hexdigest()
    if got != f["sha256"]: bad.append(f"{f['path']} {got} != {f['sha256']}")
print("\n".join(bad)); sys.exit(1 if bad else 0)
PYEOF
}

pinned_elsewhere() {   # other processes allowed on cpus 4-5 (this script's own ancestors, kernel threads and empty command lines skipped)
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

tree_check() {   # $1 sha, $2 tree, $3 label: the tree equals `git ls-tree -r` (no data/runs); recorded in the out dir
  "$PY" -I -B "$TREECHECK" --repo "$REPO" --sha "$1" --tree "$2" > "$OUT/treecheck_$3.txt" 2>&1
  local rc=$?
  say "tree check $3: rc=$rc $(tail -1 "$OUT/treecheck_$3.txt")"
  return $rc
}

contained() {   # $1 label, rest: the command; own scope, pinned, setsid, timeout; stdout/stderr to $OUT/$1.out
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="social-breakdown-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 \
    timeout "$TIMEOUT_S" taskset -c "$CPUS" env PYTHONDONTWRITEBYTECODE=1 TMPDIR="$RUN_ROOT/tmp" "$@" > "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

make_tree() {   # $1 full sha -> a fresh git archive under $RUN_ROOT/trees/<sha>
  local tree=$RUN_ROOT/trees/$1
  mkdir -p "$tree" && git -C "$REPO" archive "$1" | tar -x -C "$tree" || abort "git archive of $1 failed"
  echo "$tree"
}

BAD=$(kit_shas_ok) || abort "kit file(s) not at the manifest sha: $BAD"
TREE_A=$RUN_ROOT/trees/$A_FULL
TREE_B=$RUN_ROOT/trees/$B_FULL
PRE_CMD=("$PY" -B "$PREFLIGHT" "$MANIFEST" --tree "$TREE_A" --tree "$TREE_B" --ticks "$FIXTURE_TICKS" --python "$PY" --heavy-words "$HEAVY_WORDS" --out "$OUT/preflight.md")
arm_cmd() { echo "cd $1 && PYTHONPATH=$1 $PY -B $SPY $WORLD $SEED $TICKS $ROOT/r1/out/$2/social_tally.json"; }

if [ "$MODE" = dry ]; then
  echo "kit shas: ok (manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1))"
  echo "A $A_FULL  B $B_FULL  root $ROOT (r0 exists: $([ -e "$ROOT/r0" ] && echo yes || echo no); r1 exists: $([ -e "$ROOT/r1" ] && echo yes || echo no))"
  pinned=$(pinned_elsewhere); echo "pinned to $CPUS: ${pinned:-none}"; awk '/MemAvailable/ {print "MemAvailable", int($2/1024), "MB"}' /proc/meminfo
  echo "R0: (cwd $RUN_ROOT) SOCIAL_TALLY_KEEP_DIR=$ROOT/r0/out/keep ${PRE_CMD[*]/$RUN_ROOT/$ROOT/r0}"
  echo "R1 A: $(arm_cmd "$ROOT/r1/trees/$A_FULL" arm_a)"
  echo "R1 B: $(arm_cmd "$ROOT/r1/trees/$B_FULL" arm_b)"
  echo "each inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 timeout $TIMEOUT_S taskset -c $CPUS env PYTHONDONTWRITEBYTECODE=1 TMPDIR=<root>/tmp"
  exit 0
fi

[ -e "$RUN_ROOT" ] && abort "$RUN_ROOT exists (a used root is never reused)"
mkdir -p "$OUT" "$RUN_ROOT/tmp"
say "== $MODE GO $GO, kit manifest $(sha256sum "$MANIFEST" | cut -d' ' -f1), launcher $(sha256sum "$0" | cut -d' ' -f1), A $A_FULL, B $B_FULL, $(date -Is)"
make_tree "$A_FULL" >/dev/null; make_tree "$B_FULL" >/dev/null
tree_check "$A_FULL" "$TREE_A" A_before || abort "tree A differs from ls-tree before the run"
tree_check "$B_FULL" "$TREE_B" B_before || abort "tree B differs from ls-tree before the run"
STATUS=OK

if [ "$MODE" = preflight ]; then
  host_ok || abort "host not free"
  ( cd "$RUN_ROOT" && export SOCIAL_TALLY_KEEP_DIR="$OUT/keep" && contained preflight "${PRE_CMD[@]}" ) || { void "preflight exit non-zero (see preflight.out / preflight.md)"; STATUS=VOID; }
else
  for arm in A B; do
    [ "$arm" = A ] && { sha=$A_FULL; tree=$TREE_A; } || { sha=$B_FULL; tree=$TREE_B; }
    host_ok || abort "host not free before arm $arm"
    lower=$(echo "$arm" | tr A-Z a-z); mkdir -p "$OUT/arm_$lower"
    ( cd "$tree" && export PYTHONPATH="$tree" && contained "arm_$lower" "$PY" -B "$SPY" "$WORLD" "$SEED" "$TICKS" "$OUT/arm_$lower/social_tally.json" ) || { void "arm $arm exit non-zero"; STATUS=VOID; }
  done
  "$PY" -I -B "$SUMMARY" "$OUT/arm_a/social_tally.json" "$OUT/arm_b/social_tally.json" --expect-a "$EXPECT_A" --expect-b "$EXPECT_B" --out "$OUT/breakdown.md" > "$OUT/summary.out" 2>&1 \
    || { void "summary failed"; STATUS=VOID; }
fi

tree_check "$A_FULL" "$TREE_A" A_after || { void "tree A changed by the run"; STATUS=VOID; }
tree_check "$B_FULL" "$TREE_B" B_after || { void "tree B changed by the run"; STATUS=VOID; }
say "STATUS $STATUS $(date -Is)"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
