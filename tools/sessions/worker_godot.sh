#!/usr/bin/env bash
# A worker's Godot checks (host ubuntu). The worker may not start the engine or a virtual screen itself.
#   worker_godot.sh <worktree> test [res://test/<path>]      imports the project and runs the gdUnit4 tests
#   worker_godot.sh <worktree> run res://tools/<script>.gd [words]   runs one script of the project, e.g. to save a picture
# GODOT and XVFB come from the environment (registries/headless/limits.yaml). It always uses a virtual screen, because
# clicks and pictures do not exist in `--headless`. One run at a time, 9 minutes (a script 3), MemoryMax 3G.
# rc 2 = refused, nothing run; otherwise the engine's rc (gdUnit4: 0 good, 100 a test failed),
# or 1 when a script error or no test at all would else pass as good.
set -u
refuse() { echo "REFUSED: $*"; exit 2; }
[ -x "${GODOT:-}" ] || refuse "set GODOT to the engine"
[ -x "${XVFB:-}" ] || refuse "set XVFB to the virtual screen"
[ -n "${WORKER_TEST_TMP:-}" ] || refuse "set WORKER_TEST_TMP"
[ $# -ge 2 ] || refuse "usage: worker_godot.sh <worktree> test|run ..."
cd "$1/viewer" 2>/dev/null && [ -f project.godot ] || refuse "no viewer project in $1"
project=$(pwd -P); mode=$2; shift 2
[ "$mode" = run ] && limit=180 || limit=540  # a script that breaks off before quit() never ends by itself
case "$mode" in
  test) what=${1:-res://test}; [ $# -le 1 ] || refuse "one test path"
        [[ $what =~ ^res://test(/[A-Za-z0-9_/.]+)?$ && $what != *..* ]] || refuse "only paths under res://test: $what" ;;
  run)  what=${1:-}; [[ $what =~ ^res://tools/[A-Za-z0-9_/.]+\.gd$ && $what != *..* ]] || refuse "only scripts under res://tools: $what"
        shift; for w in "$@"; do case "$w" in -*) refuse "no options, only words: $w" ;; esac; done ;;
  *) refuse "test or run, not $mode" ;;
esac
mkdir -p "$WORKER_TEST_TMP" || refuse "cannot make $WORKER_TEST_TMP"
exec 9>>"$WORKER_TEST_TMP/worker_godot.lock"
flock -n 9 || refuse "another worker check holds $WORKER_TEST_TMP/worker_godot.lock"
base=$(mktemp -d "$WORKER_TEST_TMP/godot.XXXXXXXX") || refuse "cannot make a run folder"
screen=
trap '[ -n "$screen" ] && kill "$screen" 2>/dev/null; rm -rf -- "${base:?}"' EXIT
"$XVFB" -displayfd 3 -screen 0 1280x720x24 -nolisten tcp 3>"$base/display" >"$base/xvfb.log" 2>&1 9>&- &
screen=$!
for _ in $(seq 50); do [ -s "$base/display" ] && break; sleep 0.1; done
[ -s "$base/display" ] || { cat "$base/xvfb.log"; refuse "the virtual screen did not start"; }
export DISPLAY=":$(cat "$base/display")" HOME="$base/home" NO_COLOR=1; mkdir -p "$HOME"
engine() {
  timeout "$limit" systemd-run --user --scope --quiet --collect -p MemoryMax=3G -p MemorySwapMax=0 -- \
    "$GODOT" --path "$project" --audio-driver Dummy "$@" 9>&-
}
engine --headless --import >"$base/import.log" 2>&1 || { cat "$base/import.log"; exit 1; }
grep -E "SCRIPT ERROR|Parse Error" "$base/import.log"
if [ "$mode" = test ]; then
  engine -s res://addons/gdUnit4/bin/GdUnitCmdTool.gd -c -a "$what" -rd "$base/reports" </dev/null 2>&1 | tee "$base/out.log"
else
  engine -s "$what" -- "$@" </dev/null 2>&1 | tee "$base/out.log"
fi
rc=${PIPESTATUS[0]}
# The engine and gdUnit4 end with 0 when a script does not parse, breaks off in the middle, or no test was found.
if grep -qE "SCRIPT ERROR|Parse Error" "$base/out.log"; then echo "FAILED: a script error, see above"; [ "$rc" -ne 0 ] || rc=1; fi
if [ "$mode" = test ] && ! grep -qE "Overall Summary:.*[^0-9][1-9][0-9]* test cases" "$base/out.log"; then
  echo "FAILED: no test ran"; [ "$rc" -ne 0 ] || rc=1
fi
exit "$rc"
