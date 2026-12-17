#!/bin/bash
# Held-rows re-anchor measurement launcher (kit branch evidence/r3a-simq-repin-kit). Read-only measurement of main at BASE (see cells.py): 81 keys x k0..k8 = 729 runs, then the guard
# and slow tests. Nothing runs until the u24 GO.
# Usage: launch.sh dry | --dry-run      the plan, the selfcheck counts and host checks; extracts nothing, runs nothing, writes nothing
#        launch.sh pilot <GO-ref>       create the root, copy the kit, extract the trees, run the two pilot cells, write out/projection.json (exit 5 when it leaves < 4 GB free: ask the planner)
#        launch.sh run <GO-ref>         needs a root with a passing projection: all runs, the slow tests, summary, seal
# Each heavy step runs in its own scope: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 (workers pinned to one cpu each inside taskset -c 4-5). Refuses to start below
# MemAvailable 3 GB or while another process is pinned to cpus 4-5. The root is on /data; TMPDIR is under it. Nothing is written into data/runs of the main checkout or a worktree.
# Hygiene: data/runs is moved out of the tree, compressed, and the raw copy is removed only after the archive is verified; nothing is deleted uncompressed.
# Seal: SHA256SUMS over out/ and a STATUS line, last. No edits after the seal. Free disk under 3 GB stops the workers (out/ABORT); the launcher then does not run the tests stage.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=${HRR_REPO:-$(cd "$HERE/../../.." && pwd)}          # read only: git archive / show / ls-tree
PY=${HRR_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${HRR_ROOT:-/data/vboxuser/r3a-repin}
OUT=$ROOT/out
CPUS=4-5
WORKERS=${HRR_WORKERS:-2}
case "$MODE" in dry|--dry-run) MODE=dry ;; pilot|run) [ -n "$GO" ] || { echo "ABORT: $MODE needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | pilot <go-ref> | run <go-ref>"; exit 2 ;; esac

say() { echo "$*"; [ -d "$OUT" ] && echo "$*" >> "$OUT/launcher.log"; return 0; }
abort() { say "ABORT: $1 $(date +%T)"; exit 3; }

host_ok() {   # MemAvailable and nothing else pinned to the cpus
  local mem pinned
  mem=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
  [ "$mem" -ge 3072 ] || { say "MemAvailable ${mem} MB < 3072"; return 1; }
  pinned=$("$PY" -I -B - "$CPUS" <<'PYEOF'
import os, sys
def cpus(t):
    s = set()
    for p in t.strip().split(","):
        if p:
            lo, _, hi = p.partition("-"); s.update(range(int(lo), int(hi or lo) + 1))
    return s
want, machine = cpus(sys.argv[1]), cpus(open("/sys/devices/system/cpu/online").read())
own, p = set(), os.getpid()
while p > 1 and p not in own:
    own.add(p)
    try: p = int([l for l in open(f"/proc/{p}/status") if l.startswith("PPid:")][0].split()[1])
    except (OSError, IndexError): break
for n in sorted((n for n in os.listdir("/proc") if n.isdigit()), key=int):
    pid = int(n)
    if pid in own or pid == 2: continue
    try:
        st = dict(l.split(":", 1) for l in open(f"/proc/{pid}/status") if ":" in l)
        args = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace").strip()
    except OSError: continue
    if not args or st.get("PPid", "").strip() == "2": continue
    allowed = cpus(st.get("Cpus_allowed_list", ""))
    if allowed and allowed != machine and allowed & want: print(f"PINNED pid={pid} cpus={st['Cpus_allowed_list'].strip()} {args[:160]}")
PYEOF
)
  [ -z "$pinned" ] || { say "$pinned"; return 1; }
  say "host ok: MemAvailable ${mem} MB, nothing else pinned to $CPUS, loadavg $(cut -d' ' -f1-3 /proc/loadavg)"
}

contained() {   # $1 label, rest: the command; its own scope, its own session
  local label=$1; shift
  say "START $label $(date +%T)"
  setsid systemd-run --user --scope --quiet --unit="hrr-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 taskset -c "$CPUS" "$@" >> "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

selfcheck_or_abort() { "$PY" -I -B "$HERE/cells.py" selfcheck --repo "$REPO" > "${TMPDIR:-/tmp}/hrr_selfcheck.$$" 2>&1 || { cat "${TMPDIR:-/tmp}/hrr_selfcheck.$$"; rm -f "${TMPDIR:-/tmp}/hrr_selfcheck.$$"; echo "ABORT: cells.py selfcheck failed (counts differ from 103/81/729/8/5/11, a map is stale or an anchor is missing)"; exit 3; }; cat "${TMPDIR:-/tmp}/hrr_selfcheck.$$"; rm -f "${TMPDIR:-/tmp}/hrr_selfcheck.$$"; }
selfcheck_or_abort
KIT_COMMIT=""
if [ "$MODE" != dry ]; then   # the kit's own commit is logged next to BASE (HRR_KIT_COMMIT=<sha of the kit commit being run>)
  [ -n "${HRR_KIT_COMMIT:-}" ] && KIT_COMMIT=$(git -C "$REPO" rev-parse "${HRR_KIT_COMMIT}^{commit}" 2>/dev/null) || { echo "ABORT: set HRR_KIT_COMMIT to the kit commit sha (it is logged with BASE)"; exit 3; }
fi

COMMON="--repo $REPO --root $ROOT --python $PY --workers $WORKERS --cpus 4,5"

if [ "$MODE" = dry ]; then
  echo "DRY RUN: nothing is extracted, no test runs, nothing is written. repo $REPO, python $PY, root $ROOT (exists: $([ -e "$ROOT" ] && echo yes || echo no)), workers $WORKERS"
  echo "selfcheck passed above (a failure aborts every mode)"
  "$PY" -I -B "$HERE/driver.py" plan $COMMON
  echo "free on /data: $(df -BG --output=avail /data | tail -1 | tr -d ' ') ; each heavy step inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 taskset -c $CPUS ..."
  host_ok || echo "(host would refuse a run now)"
  exit 0
fi

KDRV="$ROOT/kit/held_rows_reanchor/driver.py"
if [ "$MODE" = pilot ]; then
  [ -e "$ROOT" ] && abort "$ROOT exists (a used root is never reused)"
  host_ok || abort "host not free"
  mkdir -p "$OUT" "$ROOT/kit/held_rows_reanchor" || abort "cannot create $ROOT"
  cp "$HERE"/*.py "$HERE"/*.tsv "$HERE"/launch.sh "$ROOT/kit/held_rows_reanchor/" && cp "$HERE/../person_attack_tree_check.py" "$ROOT/kit/" || abort "kit copy failed"
  ( cd "$ROOT/kit" && find . -type f | sort | xargs sha256sum ) > "$OUT/KIT_SHA256"
  say "== pilot GO $GO, kit $(sha256sum "$OUT/KIT_SHA256" | cut -d' ' -f1), kit commit $KIT_COMMIT, base $(git -C "$REPO" rev-parse "${HRR_BASE:-f0d28e5561e5509cf531d27292c094c091d487da}^{commit}"), repo $REPO, $(date -Is)"
  contained extract env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" extract $COMMON || abort "extract or version check failed (see extract.out)"
  host_ok || abort "host not free before the pilot"
  contained pilot env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" pilot $COMMON; rc=$?
  say "pilot rc=$rc; projection: $(cat "$OUT/projection.json" 2>/dev/null | tr -d '\n')"
  [ "$rc" -eq 0 ] && say "gate ok: the root is ready for: launch.sh run <go-ref>" || say "STOP: the gate failed or the pilot failed: tell the planner before anything else runs"
  exit "$rc"
fi

# run
[ -d "$OUT" ] && [ -f "$OUT/projection.json" ] || abort "no root with a projection: run the pilot first"
host_ok || abort "host not free"
say "== run GO $GO, kit commit $KIT_COMMIT, base ${HRR_BASE:-f0d28e5561e5509cf531d27292c094c091d487da}, $(date -Is)"
STATUS=OK
contained cells env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" runs $COMMON || STATUS="PARTIAL: a worker exited non-zero (see cells.out; out/ABORT means free disk fell under 3 GB)"
if [ -n "${HRR_OFFSETS:-}" ]; then say "HRR_OFFSETS=$HRR_OFFSETS HRR_FULL_KEYS=${HRR_FULL_KEYS:-}: filtered plan, so summary.py (it assumes k0..k8 for every key) is skipped; read out/rows_w*.jsonl"; fi
if [ ! -e "$OUT/ABORT" ] && host_ok; then
  contained tests env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" tests $COMMON || STATUS="$STATUS; the tests stage exited non-zero (see tests.out)"
fi
[ -n "${HRR_OFFSETS:-}" ] || "$PY" -I -B "$ROOT/kit/held_rows_reanchor/summary.py" --out "$OUT" --repo "$REPO" >> "$OUT/summary.out" 2>&1 || STATUS="$STATUS; summary failed"
echo "out root size: $(du -sh "$OUT" | cut -f1)" >> "$OUT/summary.out"
[ -f "$OUT/tests.json" ] && STATUS="$STATUS; tests problems: $("$PY" -I -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["problems"] or "none")' "$OUT/tests.json")" || STATUS="$STATUS; no tests.json (the tests stage did not finish)"
say "STATUS $STATUS $(date -Is)"
echo "STATUS $STATUS" > "$OUT/STATUS"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
