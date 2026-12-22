#!/usr/bin/env bash
# Start ONE light test job that may run beside a measurement.
#   PY=<python> rpg_light.sh <tree> <pytest args...>
# Paths must be under tests/tools or tests/static of <tree>. The job runs in the user scope rpg-light-<pid>.scope
# with MemoryMax=1G and no swap. rc 2 = refused, nothing started; otherwise pytest's rc.
# It is light only for gates that source busy_gate_with_light_jobs.sh. The pytest cache is put under rpg-measure, so the
# command line always names a project path: a gate that does not know the light exception, and LIGHT_OK=0, see the job even with relative paths.
# v6: the cache dir is not named here. RPG_LIGHT_CACHE_DIR must be set, and its path must contain a project word (rpg-measure,
# rpg-based-simulation or rpg-wt), for the reason above.
set -u
unset LIGHT_OK   # the launcher never takes the kit's shared lock
here=$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")
. "$here/busy_gate_with_light_jobs.sh" || { echo "REFUSED: gate file not readable"; exit 2; }
refuse() { echo "REFUSED: $*"; exit 2; }
[ -n "${PY:-}" ] && [ -x "$PY" ] || refuse "set PY to an interpreter"
[ -n "${RPG_LIGHT_CACHE_DIR:-}" ] || refuse "set RPG_LIGHT_CACHE_DIR (a pytest cache dir whose path contains rpg-measure, rpg-based-simulation or rpg-wt)"
[[ $RPG_LIGHT_CACHE_DIR =~ ($RPG_PROJECT_PATHS) ]] || refuse "RPG_LIGHT_CACHE_DIR must contain one of: $RPG_PROJECT_PATHS"
case "${PY##*/}" in python*) ;; *) refuse "PY must be a python interpreter" ;; esac
[ $# -ge 2 ] || refuse "usage: PY=<python> rpg_light.sh <tree> <pytest args...>"
tree=$1; shift
cd "$tree" || refuse "no such tree: $tree"
unset PYTEST_ADDOPTS
rpg_light_args_ok "$PWD" "$@" || refuse "only known options and paths under tests/tools or tests/static: $*"
exec 9>>"$RPG_LIGHT_LOCK"
flock -n 9 || refuse "rpg-light.lock is held (a light job, or a LIGHT_OK=0 kit is running)"
[ -z "$(systemctl --user list-units --type=scope --state=running --no-legend 'rpg-light-*' 2>/dev/null)" ] ||
  refuse "an rpg-light scope is already running"
avail=$(rpg_mem_avail_mb)
[ "$avail" -ge $((RPG_LIGHT_MEM_FLOOR_MB + 1024)) ] || refuse "MemAvailable ${avail} MB < 2560 MB (1G job + 1.5G floor)"
exec systemd-run --user --scope --quiet --collect --unit="rpg-light-$$" \
  -p MemoryMax=1G -p MemorySwapMax=0 -- "$PY" -B -m pytest "$@" -o cache_dir="$RPG_LIGHT_CACHE_DIR"
