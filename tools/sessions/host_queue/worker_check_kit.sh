#!/usr/bin/env bash
# Queue kit for a worker's heavier checks, run at one exact commit (TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET).
#   host_ask.sh <installed kit> <full sha> [RUFF_WANT=a:b] [MYPY_WANT=a:b] [TESTS_WANT=a:b] [MEM_WANT=3G] [MEASURE_WANT=script.py]
# Installed beside the queue scripts; the job folder is the one that holds this copy. The checks run in bubblewrap with
# everything read-only except <job folder>/work, so they cannot touch the kit's copy, the log or the queue.
# rc 21 = refused, nothing run. Else the last line is VERDICT: ... and rc is 0 only when every given part is 0.
# With tests, that line ends with their counts: a worker may not open the log to look for them.
# The tests run in two processes, as in CI, which halves a large check. Together they get 2 GB, or 3 GB with MEM_WANT=3G, which only
# rpg-planner approves. OOMPolicy=stop ends the whole step when one process runs out: otherwise it would show as one failed test.
# Written for the planner-path kit reader (classify.py): no command substitution, no helper functions, no arrays of
# options, and every step that is not on its allowlist has a gate and a memory-capped scope.
set -u
if [ -z "${WCK_INNER:-}" ]; then
  exec env WCK_INNER=1 timeout -k 30 3300 bash "$0"
fi
. "${QUEUE_LIB:-${0%/*}/../..}/busy_gate_with_light_jobs.sh" || { echo "REFUSED: gate file not readable"; exit 21; }

repo=${HOST_QUEUE_REPO:-/mnt/data/Working/rpg-based-simulation}
PY=${PY:-/mnt/data/venv-sync2/bin/python}
job=${0%/*}
[[ $job == /* ]] || job=$PWD/$job
work=$job/work
tree=$work/tree

# inside the sandbox "python3" is the one beside PY: the kit reader judges a named interpreter, not a variable
[ -x "${PY%/*}/python3" ] || { echo "REFUSED: no python3 beside PY=$PY"; exit 21; }
[ -n "${RUFF_WANT:-}${MYPY_WANT:-}${TESTS_WANT:-}${MEASURE_WANT:-}" ] ||
  { echo "REFUSED: no part asked (RUFF_WANT, MYPY_WANT, TESTS_WANT or MEASURE_WANT)"; exit 21; }
[ "${MEM_WANT:-3G}" = 3G ] || { echo "REFUSED: MEM_WANT takes only 3G: $MEM_WANT"; exit 21; }
[[ ${HEAD_WANT:-} =~ ^[0-9a-f]{40}$ ]] || { echo "REFUSED: HEAD_WANT must be a full 40-character sha"; exit 21; }
git -C "$repo" cat-file -e "$HEAD_WANT^{commit}" || { echo "REFUSED: $HEAD_WANT is not a commit of $repo"; exit 21; }

IFS=: read -r -a ruff_paths <<<"${RUFF_WANT:-}"
IFS=: read -r -a mypy_paths <<<"${MYPY_WANT:-}"
IFS=: read -r -a test_paths <<<"${TESTS_WANT:-}"
for p in ${ruff_paths[@]+"${ruff_paths[@]}"} ${mypy_paths[@]+"${mypy_paths[@]}"} ${test_paths[@]+"${test_paths[@]}"} ${MEASURE_WANT:+"$MEASURE_WANT"}; do
  [ -n "$p" ] || { echo "REFUSED: empty path"; exit 21; }
  [[ $p != /* ]] || { echo "REFUSED: absolute path: $p"; exit 21; }
  [[ $p != -* ]] || { echo "REFUSED: an option, not a path: $p"; exit 21; }
  [[ /$p/ != */../* ]] || { echo "REFUSED: path with ..: $p"; exit 21; }
done
for p in ${test_paths[@]+"${test_paths[@]}"}; do
  # tests/. and tests// are the whole suite too
  [[ $p == tests/?* ]] || { echo "REFUSED: TESTS_WANT takes paths under tests/, never the whole suite: $p"; exit 21; }
  [[ /$p/ != */./* ]] || { echo "REFUSED: path with a . part: $p"; exit 21; }
  [[ $p != *//* ]] || { echo "REFUSED: path with an empty part: $p"; exit 21; }
done
if [ -n "${MEASURE_WANT:-}" ]; then
  [[ $MEASURE_WANT == *.py ]] || { echo "REFUSED: MEASURE_WANT must be a committed .py file: $MEASURE_WANT"; exit 21; }
fi
for p in ${ruff_paths[@]+"${ruff_paths[@]}"} ${mypy_paths[@]+"${mypy_paths[@]}"} ${test_paths[@]+"${test_paths[@]}"} ${MEASURE_WANT:+"$MEASURE_WANT"}; do
  git -C "$repo" cat-file -e "$HEAD_WANT:$p" || { echo "REFUSED: not at $HEAD_WANT: $p"; exit 21; }
done

[ ! -e "$work" ] || { echo "REFUSED: $work exists already"; exit 21; }
mkdir -p "$work/tmp"
rpg_host_gate || exit 9
systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- git clone -q --shared --no-checkout "$repo" "$tree" ||
  { echo "STOP: clone failed"; exit 1; }
rpg_host_gate || exit 9
systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- git -C "$tree" checkout -q --detach "$HEAD_WANT" ||
  { echo "STOP: checkout failed"; exit 1; }
read -r got < <(git -C "$tree" rev-parse HEAD)
[ "$got" = "$HEAD_WANT" ] || { echo "REFUSED: the tree is at $got, not at $HEAD_WANT"; exit 21; }
if [ -n "${MEASURE_WANT:-}" ]; then
  [ -f "$tree/$MEASURE_WANT" ] || { echo "REFUSED: MEASURE_WANT is not a file: $MEASURE_WANT"; exit 21; }
fi

ruff_rc=- mypy_rc=- tests_rc=- measure_rc=- counts=

if [ -n "${RUFF_WANT:-}" ]; then
  rpg_host_gate || exit 9
  systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- \
    bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --die-with-parent --bind "$work/tmp" /tmp --bind "$work" "$work" \
    --setenv TMPDIR /tmp --setenv PYTHONPATH "$tree" --setenv PATH "${PY%/*}:/usr/bin:/bin" --chdir "$tree" -- \
    python3 -B -m ruff check --no-cache "${ruff_paths[@]}" >"$job/ruff.log" 2>&1
  ruff_rc=$?
  echo "--- ruff rc=$ruff_rc"; tail -n 40 "$job/ruff.log"
fi

if [ -n "${MYPY_WANT:-}" ]; then
  rpg_host_gate || exit 9
  systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- \
    bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --die-with-parent --bind "$work/tmp" /tmp --bind "$work" "$work" \
    --setenv TMPDIR /tmp --setenv PYTHONPATH "$tree" --setenv PATH "${PY%/*}:/usr/bin:/bin" --chdir "$tree" -- \
    python3 -B -m mypy --cache-dir "$work/mypy_cache" --explicit-package-bases --no-error-summary "${mypy_paths[@]}" >"$job/mypy.log" 2>&1
  mypy_rc=$?
  # a missing module ends with 1 too: without an error line nothing was checked
  if [ "$mypy_rc" = 1 ]; then
    grep -q ': error:' "$job/mypy.log" || mypy_rc=2
  fi
  # 0 and 1 mean mypy checked: the CI gate's filter then decides. Any other code is kept and never read as a pass.
  if [ "$mypy_rc" = 0 ] || [ "$mypy_rc" = 1 ]; then
    rpg_host_gate || exit 9
    # the log is bound again: a job folder under /tmp is hidden by the private /tmp
    systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- \
      bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --die-with-parent --bind "$work/tmp" /tmp --bind "$work" "$work" \
      --ro-bind "$job/mypy.log" "$job/mypy.log" \
      --setenv TMPDIR /tmp --setenv PYTHONPATH "$tree" --setenv PATH "${PY%/*}:/usr/bin:/bin" --chdir "$tree" -- \
      python3 -B -m codebase.gates.mypy_gate --mypy-output "$job/mypy.log" >"$job/mypy_new.log" 2>&1
    mypy_rc=$?
    echo "--- mypy rc=$mypy_rc (known errors of the baseline are left out)"; tail -n 40 "$job/mypy_new.log"
  else
    echo "--- mypy rc=$mypy_rc"; tail -n 40 "$job/mypy.log"
  fi
fi

if [ -n "${TESTS_WANT:-}" ]; then
  rpg_host_gate || exit 9
  systemd-run --user --scope --quiet --collect -p MemoryMax=${MEM_WANT:-2G} -p MemorySwapMax=0 -p OOMPolicy=stop -- \
    bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --die-with-parent --bind "$work/tmp" /tmp --bind "$work" "$work" \
    --setenv TMPDIR /tmp --setenv PYTHONPATH "$tree" --setenv PATH "${PY%/*}:/usr/bin:/bin" --chdir "$tree" -- \
    python3 -B -m pytest "${test_paths[@]}" -q -n 2 --dist loadgroup -o cache_dir="$work/pytest_cache" >"$job/tests.log" 2>&1
  tests_rc=$?
  tail -n 20 "$job/tests.log" | grep -aE '^=* ?[0-9]+ [a-z]+.* in [0-9.]+s' | tail -n 1 | \
    sed -e 's/ in [0-9.]*s.*//' -e 's/^=* *//' >"$job/counts.txt"
  counts=
  read -r counts <"$job/counts.txt"
  # 143: systemd stopped the step because a process ran out of memory; 137: the kernel killed the step's first process
  if [ "$tests_rc" = 143 ] || [ "$tests_rc" = 137 ]; then
    counts="OUT OF MEMORY at ${MEM_WANT:-2G}: ask again with MEM_WANT=3G, or with fewer paths"
  fi
  counts=" counts=\"${counts:--}\""
  echo "--- tests rc=$tests_rc"; tail -n 60 "$job/tests.log"
fi

if [ -n "${MEASURE_WANT:-}" ]; then
  rpg_host_gate || exit 9
  systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- \
    bwrap --ro-bind / / --dev-bind /dev /dev --proc /proc --die-with-parent --bind "$work/tmp" /tmp --bind "$work" "$work" \
    --setenv TMPDIR /tmp --setenv PYTHONPATH "$tree" --setenv PATH "${PY%/*}:/usr/bin:/bin" --chdir "$tree" -- \
    python3 -B "$MEASURE_WANT" >"$job/measure.log" 2>&1
  measure_rc=$?
  echo "--- measure rc=$measure_rc"; tail -n 60 "$job/measure.log"
fi

# the logs and what a measurement script wrote to /tmp stay in the job folder; the clone, the caches and the folders of pytest go
if rpg_host_gate; then
  systemd-run --user --scope --quiet --collect -p MemoryMax=512M -p MemorySwapMax=0 -- \
    rm -rf -- "$tree" "$work/mypy_cache" "$work/pytest_cache" "$work"/tmp/pytest-of-*
fi
rc=0
for part in "$ruff_rc" "$mypy_rc" "$tests_rc" "$measure_rc"; do
  if [ "$part" != - ]; then
    [ "$part" = 0 ] || rc=1
  fi
done
echo "VERDICT: ruff=$ruff_rc mypy=$mypy_rc tests=$tests_rc measure=$measure_rc$counts"
exit "$rc"
