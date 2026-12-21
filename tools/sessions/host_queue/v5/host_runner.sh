#!/usr/bin/env bash
# Run approved host jobs one at a time, oldest first. Usage: host_runner.sh            (loops until killed)
#                                                          host_runner.sh --dry-run [seconds]   (one no-op job, sleeping that long, in its own scratch queue)
# Launch only on rpg-planner's GO. A job runs only if its line says "approved" and the copy it runs has the approved sha.
set -u
dry=0
case "${1:-}" in
  "") [ $# -eq 0 ] || { echo "usage: host_runner.sh [--dry-run [seconds]]" >&2; exit 2; } ;;
  --dry-run) dry=1; nap=${2:-0}; [[ $nap =~ ^[0-9]+$ ]] || { echo "usage: host_runner.sh --dry-run [seconds]" >&2; exit 2; } ;;
  *) echo "usage: host_runner.sh [--dry-run [seconds]]" >&2; exit 2 ;;
esac
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
if [ $dry -eq 1 ]; then
  export HOST_QUEUE_DIR="$here/host_dry_runs/$(date -u +%Y%m%dT%H%M%SZ)-$$"
  mkdir -p "$HOST_QUEUE_DIR" || exit 2
else
  unset HOST_QUEUE_DIR   # a live runner reads only the real queue
fi
. "$here/host_queue_common.sh"
. "$here/busy_gate.sh" || hq_die "busy_gate.sh not readable"

exec {lockfd}>>"$HQ_DIR/host_runner.lock" || hq_die "cannot open the runner lock"
flock -w 2 "$lockfd" || hq_die "another runner holds $HQ_DIR/host_runner.lock"   # -w: host_wait.sh probes this lock for a moment
# Every job inherits a lock on host_job.lock, so a kit that outlives its runner still holds it.
job_free() { flock -n "$HQ_DIR/host_job.lock" true; }
job_free || hq_die "a process of an earlier job is still running (it holds $HQ_DIR/host_job.lock)"
echo "$$ $(hq_now)" > "$HQ_DIR/host_runner.pid"
say() { echo "$(hq_now) $*"; }
say "runner start pid $$ queue $HQ_TSV busy_gate $(hq_sha "$here/busy_gate.sh" | cut -c1-8) dry=$dry"

# hq_set, retried until the queue accepts it, so a lock timeout never leaves a job "running".
must_set() { until hq_set "$@"; do say "queue write failed for $1, retrying"; sleep 10 {lockfd}>&-; done; }
in_quiet_minutes() { [ $dry -eq 0 ] && [ $((10#$(date +%M))) -lt 10 ]; }

current=""; child=""
# The job is its own session; end it by session, since a kit's "timeout" children leave the process group. TERM, then KILL after 10 s.
end_session() {
  pkill -TERM -s "$1" 2>/dev/null
  local i; for i in 1 2 3 4 5 6 7 8 9 10; do pgrep -s "$1" >/dev/null 2>&1 || break; sleep 1 {lockfd}>&-; done
  pkill -KILL -s "$1" 2>/dev/null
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
  SEAT=rpg-planner "$here/host_approve.sh" "$id" >/dev/null || hq_die "dry approve failed"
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
  local id=$1 seat kit sha head envtext rdir copy rc last status jobfd v
  local -a envs=()
  exec {jobfd}>>"$HQ_DIR/host_job.lock" || { say "cannot open the job lock"; return 1; }
  if ! flock -n "$jobfd"; then note_wait "a process of an earlier job still holds host_job.lock ($id is next)"; exec {jobfd}>&-; return 1; fi
  if ! hq_locked claim "$id"; then exec {jobfd}>&-; return 1; fi
  current=$id
  seat=${CLAIM[1]}; kit=${CLAIM[2]}; sha=${CLAIM[3]}; head=${CLAIM[4]}; envtext=${CLAIM[5]}
  [ "$envtext" = - ] || read -r -a envs <<<"$envtext"
  rdir="$HQ_DIR/host_runs/$id"; copy="$rdir/kit.sh"
  if ! { mkdir -p "$HQ_DIR/host_runs" && mkdir "$rdir" && cp -- "$kit" "$copy"; }; then
    must_set "$id" 7 stopped 10 "could not make $rdir or copy the kit" 14 "$(hq_now)"; say "$id stopped: no run dir or no kit"
    current=""; exec {jobfd}>&-; return 0
  fi
  if [ "$(hq_sha "$copy")" != "$sha" ]; then
    must_set "$id" 7 stopped 10 "kit sha changed after approval" 14 "$(hq_now)"; say "$id stopped: kit sha changed"
    current=""; exec {jobfd}>&-; return 0
  fi
  while in_quiet_minutes; do   # busy_gate may have slept into :00-:09; after waiting it out, ask the gate again
    while in_quiet_minutes; do sleep 5 {lockfd}>&- {jobfd}>&-; done
    until rpg_host_gate >/dev/null 2>&1; do note_wait "busy_gate rc 9 ($id is claimed)"; sleep 60 {lockfd}>&- {jobfd}>&-; done
  done
  say "$id start seat=$seat head=$head env=$envtext kit=$kit"
  # bash runs the checked copy. setsid gives the job its own session; it keeps the job lock and not the runner lock.
  (
    for v in $(compgen -e); do [[ $v == *_WANT ]] && unset "$v"; done
    unset PYTHONPATH HOST_QUEUE_DIR SEAT
    exec setsid -w env HEAD_WANT="$head" ${envs[@]+"${envs[@]}"} bash "$copy"
  ) </dev/null >"$rdir/console.log" 2>&1 {lockfd}>&- &
  child=$!
  hq_record_pid "$id" "$child" || say "$id: could not record the kit pid"
  wait "$child"; rc=$?
  if [ $rc -gt 128 ]; then end_session "$child"; fi   # a dead kit can leave processes that keep the job lock
  child=""
  last=$(grep -a -v '^[[:space:]]*$' "$rdir/console.log" | tail -n 1 | tr '\t' ' ' | tr -d '\000-\037\177' | cut -c1-200)
  status=ended; [ $rc -ne 0 ] && status=stopped
  if [ $rc -eq 0 ] && [ -z "$last" ]; then status=stopped; last="rc 0 but the kit printed nothing"; fi
  if [ $rc -gt 128 ]; then status=ended; last="killed or exited rc $rc: $last"; rc=dead; fi
  must_set "$id" 7 "$status" 8 "$rc" 10 "$last" 14 "$(hq_now)"
  current=""; exec {jobfd}>&-
  say "$id $status rc=$rc: $last"
  return 0
}

while true; do
  reap_dead
  id=$(awk -F'\t' '$7 == "approved" { print $1; exit }' "$HQ_TSV" 2>/dev/null)
  if [ -z "$id" ]; then
    [ $dry -eq 1 ] && break
    sleep 30 {lockfd}>&- & wait $!; continue
  fi
  if [ $dry -eq 0 ]; then
    if in_quiet_minutes; then note_wait "minute is in :00-:09 ($id is next)"; sleep 30 {lockfd}>&- & wait $!; continue; fi
    if ! rpg_host_gate >/dev/null 2>&1; then note_wait "busy_gate rc 9, host busy or low memory ($id is next)"; sleep 60 {lockfd}>&- & wait $!; continue; fi
    if in_quiet_minutes; then continue; fi
  fi
  if run_job "$id"; then waited=""; elif [ $dry -eq 0 ]; then sleep 30 {lockfd}>&- & wait $!; fi
  [ $dry -eq 1 ] && break
done
if [ $dry -eq 1 ]; then echo "--- dry run result ($HQ_DIR)"; cat "$HQ_TSV"; [ "$(hq_field "$id" 7) $(hq_field "$id" 8)" = "ended 0" ]; fi
