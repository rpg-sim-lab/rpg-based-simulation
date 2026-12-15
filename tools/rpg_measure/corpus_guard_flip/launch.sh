#!/bin/bash
# Corpus-guard flip measurement launcher (kit branch evidence/corpus-guard-flip-kit). Read-only measurement: 4 fresh git archives x 5 slow guards = 20 cells, one at a time.
# Usage: launch.sh dry | --dry-run     the planned commands and host checks; extracts nothing, runs no test, writes nothing
#        launch.sh run <GO-ref>        extract, versions check, 20 cells, CI extract, summary, seal. The GO reference (u24 rpg-planner GO, relayed by lead) is recorded.
# Each heavy step runs in its own scope: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0, taskset -c 4-5. Refuses to start below MemAvailable 3 GB or while another
# process is pinned to cpus 4-5. The out root is on /data and is never reused; TMPDIR, --basetemp and MYPY_CACHE_DIR are under it. Nothing is written into data/runs, the main checkout or a worktree.
# Seal: SHA256SUMS over out/ and a STATUS line, last. No edits after the seal.
set -u
MODE=${1:-}
GO=${2:-}
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=${CGF_REPO:-$(cd "$HERE/../../.." && pwd)}          # read only: git archive / rev-parse / show / ls-tree
PY=${CGF_PY:-/data/vboxuser/Work/rpg-based-simulation/.venv/bin/python}
ROOT=${CGF_ROOT:-/data/vboxuser/corpus-guard-flip}
OUT=$ROOT/out
CPUS=4-5
case "$MODE" in dry|--dry-run) MODE=dry ;; run) [ -n "$GO" ] || { echo "ABORT: run needs the GO reference"; exit 3; } ;; *) echo "usage: $0 dry | run <go-ref>"; exit 2 ;; esac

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
  setsid systemd-run --user --scope --quiet --unit="cgf-$label-$$" -p MemoryMax=3G -p MemorySwapMax=0 taskset -c "$CPUS" "$@" >> "$OUT/$label.out" 2>&1
  local rc=$?
  say "END $label rc=$rc $(date +%T) last: $(tail -1 "$OUT/$label.out" | cut -c1-200)"
  return $rc
}

if [ "$MODE" = dry ]; then
  echo "DRY RUN: nothing is extracted, no test runs, nothing is written. repo $REPO, python $PY, root $ROOT (exists: $([ -e "$ROOT" ] && echo yes || echo no))"
  "$PY" -I -B "$HERE/driver.py" plan --repo "$REPO" --root "$ROOT" --python "$PY"
  echo "each heavy step inside: setsid systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 taskset -c $CPUS ..."
  host_ok || echo "(host would refuse a run now)"
  exit 0
fi

[ -e "$ROOT" ] && abort "$ROOT exists (a used root is never reused)"
host_ok || abort "host not free"
mkdir -p "$OUT" "$ROOT/kit/corpus_guard_flip" || abort "cannot create $ROOT"
cp "$HERE"/*.py "$ROOT/kit/corpus_guard_flip/" && cp "$HERE/../person_attack_tree_check.py" "$ROOT/kit/" && cp "$HERE/launch.sh" "$ROOT/kit/corpus_guard_flip/" || abort "kit copy failed"
( cd "$ROOT/kit" && find . -type f | sort | xargs sha256sum ) > "$OUT/KIT_SHA256"
KDRV="$ROOT/kit/corpus_guard_flip/driver.py"
say "== run GO $GO, kit $(sha256sum "$OUT/KIT_SHA256" | cut -d' ' -f1), repo $REPO @ $(git -C "$REPO" rev-parse HEAD), $(date -Is)"
STATUS=OK
contained extract env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" extract --repo "$REPO" --root "$ROOT" --python "$PY" || { STATUS="ABORT: extract or version check failed (see extract.out)"; }
if [ "$STATUS" = OK ]; then
  host_ok || STATUS="ABORT: host not free before the cells"
fi
if [ "$STATUS" = OK ]; then
  contained cells env PYTHONDONTWRITEBYTECODE=1 "$PY" -B "$KDRV" cells --repo "$REPO" --root "$ROOT" --python "$PY" || STATUS="PARTIAL: the cell driver exited non-zero (see cells.out)"
  "$PY" -I -B "$ROOT/kit/corpus_guard_flip/ci_extract.py" --out "$OUT/ci_extract.json" >> "$OUT/ci_extract.out" 2>&1 || say "CI extract failed (see ci_extract.out): Q2 is not answered"
  "$PY" -I -B "$ROOT/kit/corpus_guard_flip/summary.py" --out "$OUT" --ci "$OUT/ci_extract.json" >> "$OUT/summary.out" 2>&1 || STATUS="$STATUS; summary failed"
fi
say "STATUS $STATUS $(date -Is)"
echo "STATUS $STATUS" > "$OUT/STATUS"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "sealed $OUT/SHA256SUMS"
