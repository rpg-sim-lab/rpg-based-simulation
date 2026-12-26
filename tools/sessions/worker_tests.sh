#!/usr/bin/env bash
# A worker's tests on a host with no queue and no light script (ubuntu):
#   worker_tests.sh <worktree> <pytest paths under its tests/ folder>
# PY and WORKER_TEST_TMP come from the environment (registries/headless/limits.yaml). One run at a time, MemoryMax 3G,
# no options. rc 2 = refused, nothing run; otherwise pytest's rc. Its own temporary folder is removed afterwards.
set -u
refuse() { echo "REFUSED: $*"; exit 2; }
[ -n "${PY:-}" ] && [ -x "$PY" ] || refuse "set PY to an interpreter"
[ -n "${WORKER_TEST_TMP:-}" ] || refuse "set WORKER_TEST_TMP"
[ $# -ge 2 ] || refuse "usage: worker_tests.sh <worktree> <test paths>"
cd "$1" || refuse "no such worktree: $1"
tree=$(pwd -P); shift
for path in "$@"; do
  case "$path" in -*|@*) refuse "no options, only test paths: $path" ;; esac
  full=$(realpath -m -- "${path%%::*}") || refuse "unreadable path: $path"
  [[ $full == "$tree"/tests/?* ]] || refuse "only paths under $tree/tests/, never the whole folder: $path"
done
mkdir -p "$WORKER_TEST_TMP" || refuse "cannot make $WORKER_TEST_TMP"
exec 9>>"$WORKER_TEST_TMP/worker_tests.lock"
flock -n 9 || refuse "another worker test run holds $WORKER_TEST_TMP/worker_tests.lock"
base=$(mktemp -d "$WORKER_TEST_TMP/run.XXXXXXXX") || refuse "cannot make a run folder in $WORKER_TEST_TMP"
unset PYTEST_ADDOPTS
systemd-run --user --scope --quiet --collect -p MemoryMax=3G -p MemorySwapMax=0 -- \
  "$PY" -m pytest "$@" -n 2 -q --basetemp="$base"
rc=$?
rm -rf -- "$base"
exit $rc
