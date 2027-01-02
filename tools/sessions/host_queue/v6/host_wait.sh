#!/usr/bin/env bash
# Block until a queued job ends, then print its line. Usage: host_wait.sh <id> [max-wait-seconds]   (run it as one background command)
# Exit 0 = ended, 1 = stopped, 2 = no such job or bad use, 3 = max wait reached, 4 = dead job (ended rc=dead),
# or runner dead with the kit still running (3 and that last case print the line as it is).
# A headless worker ends at HEADLESS_DEADLINE (epoch seconds): the wait stops RESERVE_S before it, with 3 and what to do next on stderr.
# A job that ran and did not end with rc 0 also gets the end of its log on stderr; stdout stays the one line.
set -u
HQ_CLIENT=1
. "$(dirname "${BASH_SOURCE[0]}")/host_queue_common.sh"

[ $# -eq 1 ] || [ $# -eq 2 ] || hq_die "usage: host_wait.sh <id> [max-wait-seconds]"
id=$1; max=${2:-}; warned=0
[ -z "$max" ] || [[ $max =~ ^[0-9]+$ ]] || hq_die "max wait must be whole seconds"
start=$SECONDS
RESERVE_S=720   # a wait of 540 s must not be followed by a kill: time to commit and to report
last_wait=0
if [[ ${HEADLESS_DEADLINE:-} =~ ^[0-9]+$ ]]; then
  left=$((10#$HEADLESS_DEADLINE - EPOCHSECONDS - RESERVE_S))
  [ $left -lt 0 ] && left=0
  if [ -z "$max" ] || [ $((10#$max)) -ge $left ]; then max=$left; last_wait=1; fi
fi
show_log_end() {
  local log; log=$(cut -f9 <<<"$1")
  [ -f "$log" ] || return 0   # never ran, or pruned
  echo "--- end of the log of $id:" >&2
  grep -a -v '^[[:space:]]*$' "$log" | tail -n 100 | tr -d '\000-\010\013-\037\177' | cut -c1-400 >&2
}
while true; do
  line=$(hq_line "$id")
  [ -n "$line" ] || hq_die "no job $id in $HQ_TSV"
  case "$(cut -f7 <<<"$line")" in
    ended) echo "$line"; [ "$(cut -f8 <<<"$line")" = dead ] && { show_log_end "$line"; exit 4; }; exit 0 ;;
    stopped|cancelled|timed_out|oom_killed|expired) echo "$line"; show_log_end "$line"; exit 1 ;;
  esac
  if flock -n "$HQ_DIR/host_runner.lock" true; then
    line=$(hq_line "$id")   # read again: the runner may have finished the job and exited since the first read
    case "$(cut -f7 <<<"$line")" in
      ended|stopped|cancelled|timed_out|oom_killed|expired) continue ;;
      running)
        hq_locked hq_mark_dead_unlocked "$id"
        case $? in
          0) continue ;;   # now "ended rc=dead": printed above, exit 4
          1) echo "runner dead: $id is still 'running', its kit process is alive and no runner holds the lock" >&2; echo "$line"; exit 4 ;;
        esac ;;
      *) [ $warned -eq 0 ] && { echo "note: no runner is running; $id stays '$(cut -f7 <<<"$line")' until one is launched" >&2; warned=1; } ;;
    esac
  fi
  nap=30
  if [ -n "$max" ]; then
    left=$((10#$max - (SECONDS - start)))
    if [ $left -le 0 ]; then
      echo "$line"
      [ $last_wait -eq 0 ] ||
        echo "your time is nearly up: do not wait again. Commit what you have, then report waiting_host with --waiting-job $id" >&2
      exit 3
    fi
    [ $left -lt $nap ] && nap=$left
  fi
  sleep $nap
done
