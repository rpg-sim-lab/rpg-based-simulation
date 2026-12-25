#!/usr/bin/env bash
# Run approved host jobs one at a time, oldest first. Usage: host_runner.sh            (loops until killed)
#                                                          host_runner.sh --dry-run [seconds]   (one no-op job, sleeping that long, in its own scratch queue)
# Launch only on rpg-planner's GO. A job runs only if its line says "approved", has a cap row, and the copy it runs has the approved sha.
# v6: short lane first (cap <= 15 min) with aging, a time and memory cap per job, cancel by flag file, SIGTERM then a grace then SIGKILL.
#   host_runner.sh --drain      (scratch root only: run every approved job, then exit)
set -u
dry=0; drain=0
case "${1:-}" in
  "") [ $# -eq 0 ] || { echo "usage: host_runner.sh [--dry-run [seconds] | --drain]" >&2; exit 2; } ;;
  --drain) drain=1 ;;
  --dry-run) dry=1; nap=${2:-0}; [[ $nap =~ ^[0-9]+$ ]] || { echo "usage: host_runner.sh --dry-run [seconds]" >&2; exit 2; } ;;
  *) echo "usage: host_runner.sh [--dry-run [seconds] | --drain]" >&2; exit 2 ;;
esac
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
if [ $dry -eq 1 ]; then
  export HOST_QUEUE_DIR="$here/host_dry_runs/$(date -u +%Y%m%dT%H%M%SZ)-$$"
  mkdir -p "$HOST_QUEUE_DIR" || exit 2
else
  unset HOST_QUEUE_DIR   # a live runner reads only the real queue
fi
. "$here/host_queue_common.sh"
[ $drain -eq 0 ] || hq_scratch || hq_die "--drain runs only on a scratch root"
. "$here/busy_gate_with_light_jobs.sh" || hq_die "busy_gate_with_light_jobs.sh not readable"
cap_unit=60; if hq_scratch; then cap_unit=${HQ_CAP_UNIT_SECONDS:-60}; fi   # test only: a "minute" of this many seconds
# A job starts with an empty environment plus these names, each only if the runner has it set, and its HEAD_WANT and *_WANT
# values. Shell and login basics (HOME PATH LANG USER LOGNAME); the user manager that systemd-run --user and the light lock
# need (XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS); the large caches kept on the data disks (UV_CACHE_DIR RPG_MEASURE_CACHE).
job_env_names=(HOME PATH LANG USER LOGNAME XDG_RUNTIME_DIR DBUS_SESSION_BUS_ADDRESS UV_CACHE_DIR RPG_MEASURE_CACHE)

exec {lockfd}>>"$HQ_DIR/host_runner.lock" || hq_die "cannot open the runner lock"
flock -w 2 "$lockfd" || hq_die "another runner holds $HQ_DIR/host_runner.lock"   # -w: host_wait.sh probes this lock for a moment
# Every job inherits a lock on host_job.lock, so a kit that outlives its runner still holds it.
job_free() { flock -n "$HQ_DIR/host_job.lock" true; }
job_free || hq_die "a process of an earlier job is still running (it holds $HQ_DIR/host_job.lock)"
echo "$$ $(hq_now)" > "$HQ_DIR/host_runner.pid"
say() { echo "$(hq_now) $*"; }
say "runner start pid $$ queue $HQ_TSV busy_gate $(hq_sha "$here/busy_gate_with_light_jobs.sh" | cut -c1-8) dry=$dry"

# hq_set, retried until the queue accepts it, so a lock timeout never leaves a job "running".
must_set() { until hq_set "$@"; do say "queue write failed for $1, retrying"; sleep 10 {lockfd}>&-; done; }
in_quiet_minutes() { [ $dry -eq 0 ] && ! hq_scratch && [ $((10#$(date +%M))) -lt 10 ]; }
host_gate() { hq_scratch || rpg_host_gate >/dev/null 2>&1; }

current=""; child=""
# The job is its own session; end it by session, since a kit's "timeout" children leave the process group, and a scope a kit
# opens with systemd-run --scope keeps its processes in this session. TERM, then KILL after the grace (kits trap EXIT to
# delete multi-GB scratch trees; HQ_KILL_GRACE_SECONDS, 120 by default).
end_session() {
  pkill -TERM -s "$1" 2>/dev/null
  local i; for i in $(seq 1 "$HQ_KILL_GRACE_SECONDS"); do pgrep -s "$1" >/dev/null 2>&1 || break; sleep 1 {lockfd}>&-; done
  pkill -KILL -s "$1" 2>/dev/null
}
# Cancel and timeout end the job the same way: ONE TERM to every process of the job's session (kits run their work in the
# foreground, so bash defers its EXIT trap until the child ends; the child must get the TERM too), then the whole grace for the
# session to empty (the EXIT trap deletes scratch trees), then KILL. A second TERM would cut the trap short.
stop_job() {
  end_session "$1"
}
on_signal() {
  trap '' INT TERM HUP
  if [ -n "$child" ]; then end_session "$child"; wait "$child" 2>/dev/null; fi
  [ -n "$current" ] && { hq_set "$current" 7 stopped 10 "runner was stopped by a signal" 14 "$(hq_now)" || say "$current not marked stopped"; }
  say "runner stopped by a signal"; exit 1
}
trap on_signal INT TERM HUP

# Between jobs no "running" line is this runner's own: mark those whose kit process is gone.
reap_dead() {
  local rid
  for rid in $(awk -F'\t' '$7 == "running" { print $1 }' "$HQ_TSV" 2>/dev/null); do
    hq_locked hq_mark_dead_unlocked "$rid" && say "$rid ended rc=dead (left over)"
  done
}

if [ $dry -eq 1 ]; then
  noop="$here/host_noop_kit.sh"
  head=$(git -C "$HQ_REPO" rev-parse --verify -q "origin/main^{commit}") || hq_die "no origin/main"
  id=$(SEAT=dry-run "$here/host_ask.sh" "$noop" "$head" BASE_WANT="$head" NOOP_SLEEP_WANT="$nap") || hq_die "dry ask failed"
  SEAT=rpg-planner "$here/host_approve.sh" "$id" --cap-minutes 5 --cap-mem-mb 512 >/dev/null || hq_die "dry approve failed"
  say "dry run: minute $(date +%M); busy gate says: $(rpg_host_gate >/dev/null 2>&1 && echo free || echo busy) (a dry run does not wait)"
fi

waited=""
note_wait() { [ "$waited" = "$1" ] || { say "waiting: $1"; waited=$1; }; }

# Under the queue lock: approved -> running, only if every field still passes the ask-time rules. 0 = claimed,
# and CLAIM holds the checked fields (column n is CLAIM[n-1]).
claim() {
  CLAIM=()
  local id=$1 line why="" a
  local -a f envs
  line=$(hq_line "$id"); IFS=$'\t' read -r -a f <<<"$line"
  [ "${f[6]:-}" = approved ] || return 1
  if [[ ! $id =~ ^q[0-9]+$ ]]; then why="bad id"
  elif [ ${#f[@]} -ne 14 ]; then why="line does not have 14 columns"
  elif [[ ! ${f[3]} =~ ^[0-9a-f]{64}$ ]]; then why="bad kit sha"
  elif ! hq_caps "$id" >/dev/null; then why="no cap declared for this job"
  else
    why=$(hq_ok_seat "${f[1]}" && hq_ok_kit "${f[2]}" && hq_ok_head "${f[4]}") && why=""
    if [ -z "$why" ] && [ "${f[5]}" != - ]; then
      read -r -a envs <<<"${f[5]}"
      for a in "${envs[@]}"; do why=$(hq_ok_env "$a") || break; why=""; done
    fi
  fi
  why=$(printf '%s' "$why" | tr -d '\000-\037\177')
  if [ -n "$why" ]; then hq_set_unlocked "$id" 7 stopped 10 "$why" 14 "$(hq_now)"; say "$id stopped: $why"; return 1; fi
  hq_set_unlocked "$id" 7 running 9 "$HQ_DIR/host_runs/$id/console.log" 13 "$(hq_now)" || return 1
  CLAIM=("${f[@]}")
}

# 0 = the job ran (or was stopped before its start); 1 = nothing was claimed.
run_job() {
  local id=$1 seat kit sha head envtext rdir copy rc last status jobfd v capmin capmem lane cap_s t0 elapsed oomf oomn cancelled=0 timedout=0 acted st cwho creason cat
  local -a envs=() scope=() jobvars=() names=()
  local tree="" jobdir a n
  exec {jobfd}>>"$HQ_DIR/host_job.lock" || { say "cannot open the job lock"; return 1; }
  if ! flock -n "$jobfd"; then note_wait "a process of an earlier job still holds host_job.lock ($id is next)"; exec {jobfd}>&-; return 1; fi
  if ! hq_locked claim "$id"; then exec {jobfd}>&-; return 1; fi
  current=$id
  seat=${CLAIM[1]}; kit=${CLAIM[2]}; sha=${CLAIM[3]}; head=${CLAIM[4]}; envtext=${CLAIM[5]}
  [ "$envtext" = - ] || read -r -a envs <<<"$envtext"
  rdir="$HQ_DIR/host_runs/$id"; copy="$rdir/kit.sh"
  if ! { mkdir -p "$HQ_DIR/host_runs" && mkdir -p "$rdir" && cp -- "$kit" "$copy"; }; then   # -p: `cli cancel` may have made the dir already
    must_set "$id" 7 stopped 10 "could not make $rdir or copy the kit" 14 "$(hq_now)"; say "$id stopped: no run dir or no kit"
    current=""; exec {jobfd}>&-; return 0
  fi
  if [ "$(hq_sha "$copy")" != "$sha" ]; then
    must_set "$id" 7 stopped 10 "kit sha changed after approval" 14 "$(hq_now)"; say "$id stopped: kit sha changed"
    current=""; exec {jobfd}>&-; return 0
  fi
  for a in ${envs[@]+"${envs[@]}"}; do [[ $a == TREE_WANT=* ]] && tree=${a#TREE_WANT=}; done
  if [ -n "$tree" ] && ! { [[ $tree == /* ]] && [ -d "$tree" ]; }; then
    must_set "$id" 7 stopped 10 "TREE_WANT is not an absolute path to an existing folder: $tree" 14 "$(hq_now)"; say "$id stopped: bad TREE_WANT $tree"
    current=""; exec {jobfd}>&-; return 0
  fi
  jobdir=${tree:-$rdir}
  read -r capmin capmem lane < <(hq_caps "$id")
  cap_s=$((capmin * cap_unit))
  if hq_scratch && [ -n "${HQ_TEST_PRELAUNCH_SLEEP:-}" ]; then sleep "$HQ_TEST_PRELAUNCH_SLEEP" {lockfd}>&- {jobfd}>&-; fi   # test only: a long gate wait
  while in_quiet_minutes; do   # busy_gate may have slept into :00-:09; after waiting it out, ask the gate again
    while in_quiet_minutes; do sleep 5 {lockfd}>&- {jobfd}>&-; done
    until host_gate; do note_wait "busy_gate rc 9 ($id is claimed)"; sleep 60 {lockfd}>&- {jobfd}>&-; done
  done
  if [ -e "$rdir/cancel" ]; then   # asked to cancel while claimed and not yet started
    IFS=$'\t' read -r cwho creason cat < "$rdir/cancel"
    must_set "$id" 7 cancelled 10 "cancelled before start by $cwho: $creason" 14 "$(hq_now)"; say "$id cancelled before start"
    current=""; exec {jobfd}>&-; return 0
  fi
  oomf="$rdir/oom"
  # The cap clock starts here, at launch: the claim, the kit copy and every wait above are not part of it.
  say "$id start seat=$seat lane=$lane cap=${capmin}min/${capmem}MB head=$head env=$envtext kit=$kit"
  if ! { hq_scratch && [ "${HQ_NO_SCOPE:-0}" = 1 ]; }; then
    scope=(systemd-run --user --scope --quiet --collect --unit="hq-$id-$$" -p "MemoryMax=${capmem}M" -p MemorySwapMax=0 -p OOMPolicy=continue --)
  fi
  for n in "${job_env_names[@]}"; do [ -z "${!n+set}" ] || { jobvars+=("$n=${!n}"); names+=("$n"); }; done
  jobvars+=("HEAD_WANT=$head" ${envs[@]+"${envs[@]}"})
  names+=(HEAD_WANT); for a in ${envs[@]+"${envs[@]}"}; do names+=("${a%%=*}"); done
  # What the job was started with: the folder and the passed names, never values. Not in console.log, whose last line is the summary.
  printf 'folder=%s\nnames=%s\n' "$jobdir" "${names[*]}" > "$rdir/job_env" || say "$id: could not write job_env"
  # bash runs the checked copy. setsid gives the job its own session; it keeps the job lock and not the runner lock.
  # Inside the scope: the kit runs in the foreground of a wrapper that ignores nothing but survives TERM (trap :), so it can write the
# scope's oom_kill count to $oomf after the kit is gone. OOMPolicy=continue keeps the wrapper alive when the kernel kills the kit.
  # The deadline is the runner's own (below); it writes $rdir/timeout when it fires.
  (
    cd -- "$jobdir" || exit 2
    exec setsid -w env -i "${jobvars[@]}" ${scope[@]+"${scope[@]}"} bash -c '
      trap : TERM
      bash "$1"; rc=$?
      cg=$(sed -n "s/^0:://p" /proc/self/cgroup); n=$(awk "/^oom_kill /{print \$2}" "/sys/fs/cgroup$cg/memory.events" 2>/dev/null)
      echo "${n:-0}" > "$2"; exit $rc' _ "$copy" "$oomf"
  ) </dev/null >"$rdir/console.log" 2>&1 {lockfd}>&- &
  child=$!; t0=$SECONDS
  hq_record_pid "$id" "$child" || say "$id: could not record the kit pid"
  # `cli cancel` writes $rdir/cancel while the row is still "running"; the deadline is checked here too. Whichever comes first ends
  # the job by session; the other is then ignored (a cancel in the timeout grace keeps timed_out, and no second TERM goes out).
  while st=$(hq_pid_stat "$child") && [ "${st%% *}" != Z ]; do
    if [ -e "$rdir/cancel" ]; then
      acted=0; pgrep -s "$child" >/dev/null 2>&1 && acted=1
      if [ $acted -eq 1 ]; then cancelled=1; stop_job "$child"; fi
      break
    fi
    if [ $((SECONDS - t0)) -ge "$cap_s" ]; then timedout=1; : > "$rdir/timeout"; stop_job "$child"; break; fi
    sleep "${HQ_POLL_SECONDS:-2}" {lockfd}>&- {jobfd}>&- & wait $!
  done
  wait "$child"; rc=$?
  elapsed=$((SECONDS - t0))
  if [ $rc -ne 0 ]; then end_session "$child"; fi   # a dead, timed-out or cancelled kit can leave processes that keep the job lock
  child=""
  oomn=$(cat "$oomf" 2>/dev/null); oomn=${oomn:-0}
  last=$(grep -a -v '^[[:space:]]*$' "$rdir/console.log" | tail -n 1 | tr '\t' ' ' | tr -d '\000-\037\177' | cut -c1-200)
  status=ended; [ $rc -ne 0 ] && status=stopped
  if [ $rc -eq 0 ] && [ -z "$last" ]; then status=stopped; last="rc 0 but the kit printed nothing"; fi
  if [ $timedout -eq 0 ] && [ $cancelled -eq 1 ] && [ $rc -ne 0 ]; then
    IFS=$'\t' read -r cwho creason cat < "$rdir/cancel"
    status=cancelled; last=$(printf 'cancelled by %s at %s: %s' "$cwho" "$cat" "$creason" | tr -d '\000-\037\177' | cut -c1-200)
  elif [ $timedout -eq 1 ] && [ -e "$rdir/timeout" ]; then
    status=timed_out; last="time cap ${capmin} min reached (rc $rc after ${elapsed}s): $last"; last=${last:0:200}
  elif [ "$oomn" -gt 0 ] && [ $rc -ne 0 ]; then
    status=oom_killed; last="memory cap ${capmem} MB reached (oom_kill $oomn, rc $rc): $last"; last=${last:0:200}
  elif [ $rc -gt 128 ]; then status=ended; last="killed or exited rc $rc: $last"; rc=dead
  fi
  must_set "$id" 7 "$status" 8 "$rc" 10 "$last" 14 "$(hq_now)"
  current=""; exec {jobfd}>&-
  say "$id $status rc=$rc: $last"
  return 0
}

# The next approved job: the oldest short-lane job first, but after HQ_AGING_AFTER_SHORTS short jobs in a row while a long one
# waits, the oldest long one. A job with no cap row counts as long (it is stopped at its claim). The count lives in this process.
shorts_in_row=0
pick_next() {
  local id lane first_short="" first_long=""
  while read -r id; do
    lane=$(hq_caps "$id" 2>/dev/null | cut -d' ' -f3)
    if [ "$lane" = short ]; then [ -n "$first_short" ] || first_short=$id; else [ -n "$first_long" ] || first_long=$id; fi
  done < <(awk -F'\t' '$7 == "approved" { print $1 }' "$HQ_TSV" 2>/dev/null)
  PICK_SHORT=0
  if [ -n "$first_short" ] && { [ -z "$first_long" ] || [ "$shorts_in_row" -lt "$HQ_AGING_AFTER_SHORTS" ]; }; then PICK=$first_short; PICK_SHORT=1
  else PICK=${first_long:-}; fi
  PICK_LONG_WAITS=0; [ -n "$first_long" ] && PICK_LONG_WAITS=1
}

while true; do
  reap_dead
  pick_next; id=$PICK
  if [ -z "$id" ]; then
    [ $dry -eq 1 ] || [ $drain -eq 1 ] && break
    sleep 30 {lockfd}>&- & wait $!; continue
  fi
  if [ $dry -eq 0 ]; then
    if in_quiet_minutes; then note_wait "minute is in :00-:09 ($id is next)"; sleep 30 {lockfd}>&- & wait $!; continue; fi
    if ! host_gate; then note_wait "busy_gate rc 9, host busy or low memory ($id is next)"; sleep 60 {lockfd}>&- & wait $!; continue; fi
    if in_quiet_minutes; then continue; fi
  fi
  if run_job "$id"; then
    waited=""
    if [ $PICK_SHORT -eq 1 ] && [ $PICK_LONG_WAITS -eq 1 ]; then shorts_in_row=$((shorts_in_row + 1)); else shorts_in_row=0; fi
  elif [ $dry -eq 0 ] && [ $drain -eq 0 ]; then sleep 30 {lockfd}>&- & wait $!
  elif [ $drain -eq 1 ]; then [ "$(hq_field "$id" 7)" = approved ] && break; fi   # still approved = not claimed (job lock busy)
  [ $dry -eq 1 ] && break
done
if [ $dry -eq 1 ]; then echo "--- dry run result ($HQ_DIR)"; cat "$HQ_TSV"; [ "$(hq_field "$id" 7) $(hq_field "$id" 8)" = "ended 0" ]; fi
