# Shared host gates for rpg measurement runners, v5: one light test job may run beside a measurement.
# (rpg-planner 2026-12-14, owner go 12-14 01:40; v4 is busy_gate.sh b1b1bafc, unchanged and kept.)
# Source it, then call `rpg_host_gate || exit 9` before EACH heavy process, exactly as with v4.
# - v4 rules are unchanged for every process outside an rpg-light-*.scope: a python command line naming one of
#   RPG_HEAVY_WORDS AND a project path is heavy. MemAvailable >= 3500 MB.
# - Inside an rpg-light-*.scope no project path is needed: such a process is heavy unless ALL of these hold:
#     1. the scope's memory.max is <= 1G;
#     2. it is a pytest whose paths are only under tests/tools or tests/static (or a descendant of such a pytest);
#     3. it is the only light job (one top-level light pytest on the host);
#     4. MemAvailable >= 1536 MB.
# - A descendant of a light pytest is part of that job (tests under tests/tools start python subprocesses).
# - LIGHT_OK=0 in the kit's env: no light-job exception, every process is judged exactly as v4 does. Set it in any kit that
#   measures wall time or performance (CPU contention skews timings, not hashes). Such a kit also holds a shared flock on
#   rpg-light.lock from sourcing (or its first rpg_host_gate) until its shell exits, so no light job can start mid-run.
#   Call rpg_host_gate in the kit's own shell, not in $(...) or (...), or the lock ends with the subshell.
# - Start light jobs with rpg_light.sh, which applies the same path rule before anything starts.
RPG_HEAVY_WORDS='arm_child|keep_events_child|_spy|_probe|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window'
RPG_PROJECT_PATHS='rpg-based-simulation|rpg-measure|rpg-wt'
RPG_LIGHT_MEM_MAX=1073741824
RPG_LIGHT_MEM_FLOOR_MB=1536
RPG_LIGHT_LOCK="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/rpg-light.lock"   # rpg_light.sh takes it exclusively
RPG_LIGHT_LOCK_FD=

# rpg_hold_light_lock [seconds]: take the shared lock once and keep it. rc 1 = a light job still holds it.
rpg_hold_light_lock() {
  [ -z "$RPG_LIGHT_LOCK_FD" ] || return 0
  local fd
  exec {fd}>>"$RPG_LIGHT_LOCK" || return 1
  flock -s -w "${1:-0}" "$fd" || { exec {fd}>&-; return 1; }
  RPG_LIGHT_LOCK_FD=$fd
}
[ "${LIGHT_OK:-1}" != 0 ] || rpg_hold_light_lock || true   # rpg_host_gate retries and refuses

rpg_mem_avail_mb() { awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo; }

# rpg_light_args_ok <cwd> <pytest args...>: rc 0 only if every option is known and every path is under tests/tools|static.
# Unknown options, -n, -c, --rootdir, --pyargs and a run with no path are all refused.
rpg_light_args_ok() {
  local cwd=$1 a v paths=0 full; shift
  while [ $# -gt 0 ]; do
    a=$1; shift
    case "$a" in
      -q|-qq|-v|-vv|-x|-s|-l|-r?*|--strict-markers|--no-header|--co|--collect-only) ;;
      --tb=*|--durations=*|--maxfail=*|--basetemp=*|--junitxml=*) ;;
      -m|-k|--basetemp|--maxfail|--durations|--tb|--junitxml) [ $# -gt 0 ] || return 1; shift ;;
      -p) v=${1:-}; [[ $v == no:* ]] || return 1; shift ;;
      -o) v=${1:-}; [[ $v == cache_dir=* ]] || return 1; shift ;;
      -*|@*) return 1 ;;
      *)
        v=${a%%::*}
        case "$v" in /*) full=$v ;; *) full=$cwd/$v ;; esac
        full=$(realpath -m -- "$full") || return 1
        [[ $full =~ /tests/(tools|static)(/|$) ]] || return 1
        paths=$((paths + 1)) ;;
    esac
  done
  [ "$paths" -gt 0 ]
}

# rpg_scope_of <pid>: prints the cgroup path if its leaf is an rpg-light-*.scope.
rpg_scope_of() {
  local cg
  cg=$(sed -n 's/^0:://p' "/proc/$1/cgroup" 2>/dev/null)
  [[ ${cg##*/} == rpg-light-*.scope ]] && printf '%s' "$cg"
}

# rpg_is_light_pytest <pid>: a pytest interpreter whose arguments pass rpg_light_args_ok and has no PYTEST_ADDOPTS.
rpg_is_light_pytest() {
  local pid=$1 argv=() i=1 cwd
  mapfile -d '' -t argv < "/proc/$pid/cmdline" 2>/dev/null || return 1
  [[ ${argv[0]##*/} == python* ]] || return 1
  while [ $i -lt ${#argv[@]} ]; do
    case "${argv[i]}" in
      -m) [ "${argv[i+1]:-}" = pytest ] || return 1; i=$((i + 2)); break ;;
      -mpytest) i=$((i + 1)); break ;;
      -X|-W) i=$((i + 2)) ;;
      -c) return 1 ;;
      -*) i=$((i + 1)) ;;
      *) case "${argv[i]##*/}" in pytest|py.test) i=$((i + 1)); break ;; *) return 1 ;; esac ;;
    esac
  done
  [ $i -le ${#argv[@]} ] || return 1
  tr '\0' '\n' < "/proc/$pid/environ" 2>/dev/null | grep -q '^PYTEST_ADDOPTS=.' && return 1
  cwd=$(readlink "/proc/$pid/cwd") || return 1
  rpg_light_args_ok "$cwd" "${argv[@]:$i}"
}

rpg_parent_of() { awk '/^PPid:/ {print $2}' "/proc/$1/status" 2>/dev/null; }

# rpg_under_light_pytest <pid> <scope>: an ancestor in the same scope is a light pytest.
rpg_under_light_pytest() {
  local p
  p=$(rpg_parent_of "$1")
  while [ -n "$p" ] && [ "$p" -gt 1 ]; do
    [ "$(rpg_scope_of "$p")" = "$2" ] && rpg_is_light_pytest "$p" && return 0
    p=$(rpg_parent_of "$p")
  done
  return 1
}

rpg_busy() {  # a process counts only if its OWN executable (argv[0]) is a python interpreter (v4)
  local pid a0 scope max light=0
  for pid in $(pgrep -f "python.*(${RPG_HEAVY_WORDS})"); do
    a0=$(tr '\0' '\n' < "/proc/$pid/cmdline" 2>/dev/null | head -n 1)
    case "${a0##*/}" in python*) ;; *) continue ;; esac
    scope=""
    [ "${LIGHT_OK:-1}" = 0 ] || scope=$(rpg_scope_of "$pid")
    if [ -z "$scope" ]; then
      tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -qE "${RPG_PROJECT_PATHS}" && return 0
      continue
    fi
    [ -d "/proc/$pid" ] || continue
    max=$(cat "/sys/fs/cgroup${scope}/memory.max" 2>/dev/null)
    [[ $max =~ ^[0-9]+$ ]] && [ "$max" -le "$RPG_LIGHT_MEM_MAX" ] || return 0
    rpg_under_light_pytest "$pid" "$scope" && continue
    rpg_is_light_pytest "$pid" || return 0
    light=$((light + 1))
  done
  [ "$light" -le 1 ] || return 0
  [ "$light" -eq 0 ] || [ "$(rpg_mem_avail_mb)" -ge "$RPG_LIGHT_MEM_FLOOR_MB" ] || return 0
  return 1
}
rpg_mem_ok() { [ "$(rpg_mem_avail_mb)" -ge 3500 ]; }
rpg_host_gate() {
  if [ "${LIGHT_OK:-1}" = 0 ]; then
    rpg_hold_light_lock "${RPG_LIGHT_LOCK_WAIT:-30}" || { echo "STOP: a light job holds rpg-light.lock"; return 9; }
  fi
  local i; for i in 1 2 3 4 5 6; do rpg_busy || break; sleep 5; done
  rpg_busy && { echo "STOP: a heavy job of this project is running (after ~30 s)"; return 9; }
  rpg_mem_ok || { echo "STOP: MemAvailable < 3500 MB"; return 9; }
  return 0
}
