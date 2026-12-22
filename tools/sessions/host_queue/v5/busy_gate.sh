# Shared host gates for rpg measurement runners (rpg-planner, 2026-11-16; from D1 runner a87a54af line 23; v2 adds keep_events_child).
# Source it: `. /mnt/data2/rpg-measure/lib/busy_gate.sh`, then call `rpg_host_gate || exit 9` before EACH heavy process.
# - Heavy job = a python command line naming one of these tools AND a path of this project. Long-lived knowledge-search
#   MCP servers (search_mcp.py, search_shared.py) and other projects' pytests (e.g. /mnt/data2/Work/algo-ai) do not match.
# - keep_events_child (the M1-base child wrapper) is listed so a running M1-base cell is visible. fill_cache is NOT listed:
#   it calls rpg_host_gate itself (fill_cache.py:88), so listing it would make the gate see its own caller. Only the
#   seconds between M1-base cells are blind; that is accepted (rpg-designer, 2026-11-16).
# - Do not put these words plus a project path in the launch line of the runner itself, or in any shell command run while it runs.
# - v3 (rpg-planner, 2026-11-18): '_spy' and '_probe' replace the per-kit spy names. v2 listed only d1_own_job_spy/hold_spy/tally_spy,
#   so lane A's failreason_spy cells were invisible and lane D's gate read free while they ran (lane A driver rc=9 at 02:05).
#   Name every measurement kit *_spy.py or *_probe.py.
# - v4 (rpg-planner, 2026-11-18): rpg_busy counts a match only when argv[0]'s basename starts with 'python' (an interpreter: python -m pytest,
#   a console-script shebang, uv's python child, the runner's python under systemd-run/timeout). v3 matched any process whose full command
#   line held the words, so lane B's waiting bash loop blocked every lane, itself included.
# - The memory gate is unchanged: MemAvailable >= 3500 MB.
RPG_HEAVY_WORDS='arm_child|keep_events_child|_spy|_probe|v3_trace|d1_step0|pytest|run_cells|paired\.py|smoke_wrapcount|dying_window'
RPG_PROJECT_PATHS='rpg-based-simulation|rpg-measure|rpg-wt'
rpg_busy() {  # v4: a process counts only if its OWN executable (argv[0]) is a python interpreter, so a launcher shell whose text mentions kit words never self-matches
  local pid a0
  for pid in $(pgrep -f "python.*(${RPG_HEAVY_WORDS})"); do
    a0=$(tr '\0' '\n' < "/proc/$pid/cmdline" 2>/dev/null | head -n 1)
    case "${a0##*/}" in python*) ;; *) continue ;; esac
    tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null | grep -qE "${RPG_PROJECT_PATHS}" && return 0
  done
  return 1
}
rpg_mem_ok() { [ "$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)" -ge 3500 ]; }
rpg_host_gate() {
  local i; for i in 1 2 3 4 5 6; do rpg_busy || break; sleep 5; done
  rpg_busy && { echo "STOP: a heavy job of this project is running (after ~30 s)"; return 9; }
  rpg_mem_ok || { echo "STOP: MemAvailable < 3500 MB"; return 9; }
  return 0
}
