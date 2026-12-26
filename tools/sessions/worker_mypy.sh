#!/usr/bin/env bash
# A worker's type check on a host with no queue (ubuntu), the same gate as CI: worker_mypy.sh <worktree>
# Checks all of src/ and shows only errors that are not in the baseline; the other files' known errors stay out.
# PY and WORKER_TEST_TMP come from the environment (registries/headless/limits.yaml). It shares the lock of
# worker_tests.sh, so tests and types never run together. MemoryMax 2G (about 0.4G measured on src/).
# rc 0 = no new error, 1 = new errors, 2 = not checked (refused, or mypy could not run): never a pass.
set -u
refuse() { echo "REFUSED: $*"; exit 2; }
[ -n "${PY:-}" ] && [ -x "$PY" ] || refuse "set PY to an interpreter"
[ -n "${WORKER_TEST_TMP:-}" ] || refuse "set WORKER_TEST_TMP"
[ $# -eq 1 ] || refuse "usage: worker_mypy.sh <worktree>"
cd -- "$1" || refuse "no such worktree: $1"
[ -f codebase/gates/mypy_gate.py ] || refuse "no worktree of this repository: $1"
mkdir -p "$WORKER_TEST_TMP" || refuse "cannot make $WORKER_TEST_TMP"
exec 9>>"$WORKER_TEST_TMP/worker_tests.lock"
flock -n 9 || refuse "another worker check holds $WORKER_TEST_TMP/worker_tests.lock"
export MYPY_CACHE_DIR="$WORKER_TEST_TMP/mypy_cache"  # kept: the next run is faster
systemd-run --user --scope --quiet --collect -p MemoryMax=2G -p MemorySwapMax=0 -- \
  "$PY" -m codebase.gates.mypy_gate
rc=$?
case $rc in 0|1) exit $rc ;; *) echo "NOT CHECKED: the type check ended with rc $rc"; exit 2 ;; esac
