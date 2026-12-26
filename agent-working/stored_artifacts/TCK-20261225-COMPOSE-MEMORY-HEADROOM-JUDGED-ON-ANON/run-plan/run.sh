#!/usr/bin/env bash
# The long memory run. usage: run.sh gate | up | down
# gate: reads only. up: preflight, guard, stack, sampler, probe, load, and a detached deadline that runs `down` after
# HOLD_S (default 3720 s: at least 60 min up, never past 70). down: idempotent, never -v.
set -u; KITDIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; . "$KITDIR/env.sh"; mkdir -p "$RUN"
log(){ echo "$(date -u +%FT%TZ) $*" | tee -a "$RUN/run.txt"; }

gate(){
  local mem load idle pct py miss=0 img
  mem=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  load=$(cut -d' ' -f1-3 /proc/loadavg)
  idle=$(vmstat 5 3 | tail -2 | awk '{s+=$15} END{print int(s/NR)}')
  pct=$(df -P /data | awk 'NR==2{gsub("%","",$5); print $5}')
  py=$(pgrep -cf '^[^ ]*python[0-9.]* (.* )?-m pytest|^[^ ]*/pytest ')
  for img in $($DC config --images $SERVICES); do docker image inspect "$img" >/dev/null 2>&1 || { miss=$((miss+1)); echo "not local: $img"; }; done
  log "gate mem_avail_mib=$mem load=$load idle_pct=$idle data_use_pct=$pct pytest_procs=$py images_missing=$miss"
  df -h / /data >> "$RUN/run.txt"
  # load1 >= 1.5 is waived when it is falling (1 < 5 min) and idle is at least 60 %.
  awk -v m="$mem" -v l="$load" -v i="$idle" -v d="$pct" -v p="$py" 'BEGIN{split(l,a," "); ok=(m>=3584 && d<80 && p==0 && (a[1]<1.5 || (a[1]<a[2] && i>=60)));
    print (ok ? (a[1]<1.5 ? "gate HOLDS" : "gate HOLDS with the load waiver") : "gate does NOT hold"); exit !ok}' | tee -a "$RUN/run.txt"
  return "${PIPESTATUS[0]}"
}

down(){
  [ -e "$RUN/down_done" ] && return 0
  touch "$RUN/sampler.stop"; sleep 12
  docker ps -a --filter label=com.docker.compose.project=platform -q | xargs -r docker inspect -f '{{.Name}} restarts={{.RestartCount}} oom_killed={{.State.OOMKilled}} status={{.State.Status}}' > "$RUN/end_state.txt"
  bash "$KIT/probe.sh" stop >> "$RUN/run.txt" 2>&1
  $DC down > "$RUN/down.txt" 2>&1; log "down rc=$?"
  touch "$RUN/guard/guard.stop"
  python3 "$KIT/mem_summary.py" "$RUN/cgroup_mem.csv" > "$RUN/memory_summary.txt"
  [ -L docker/secrets ] && rm docker/secrets
  { df -h / /data; docker volume ls --filter label=com.docker.compose.project=platform; } >> "$RUN/end_state.txt"
  touch "$RUN/down_done"
}

up(){
  [ -z "$(docker ps -q --filter label=com.docker.compose.project=platform)" ] || { log "platform containers already running; stop"; return 1; }
  gate || return 1
  log "head $(git rev-parse --short HEAD)"
  [ -e docker/secrets ] || ln -s "$SECRETS" docker/secrets
  MIN_AVAIL_MIB=999999 GUARD_INTERVAL=1 tools/loadtest/stack_guard.sh "$RUN/guard_dry" dry >> "$RUN/run.txt" 2>&1
  setsid nohup tools/loadtest/stack_guard.sh "$RUN/guard" real > "$RUN/guard.stdout" 2>&1 < /dev/null &
  $DC up -d --no-build --pull never ntfy >> "$RUN/up.txt" 2>&1 || { log "ntfy up failed"; touch "$RUN/guard/guard.stop"; down; return 1; }
  sleep 8
  # Counts only; the topic is read from the file by sed and grep and never reaches argv or the terminal.
  local n; n=$(docker exec platform-ntfy-1 ntfy access grafana 2>&1 | grep -cxF -f <(sed 's/^/- write-only access to topic /' "$SECRETS/ntfy_topic"))
  log "ntfy grant lines matching the topic file: $n (must be 1)"
  [ "$n" = 1 ] || { down; return 1; }
  # shellcheck disable=SC2086
  $DC up -d --no-build --pull never $SERVICES >> "$RUN/up.txt" 2>&1 || { log "up failed"; down; return 1; }
  log "up $(docker ps -q --filter label=com.docker.compose.project=platform | wc -l) containers"
  setsid nohup bash "$KIT/sampler.sh" > "$RUN/sampler.stdout" 2>&1 < /dev/null &
  bash "$KIT/probe.sh" start >> "$RUN/run.txt" 2>&1
  sleep 60
  setsid nohup bash "$KIT/load.sh" > "$RUN/load.stdout" 2>&1 < /dev/null &
  setsid nohup bash -c 'sleep "${HOLD_S:-3720}"; bash "$KIT/run.sh" down' > "$RUN/deadline.stdout" 2>&1 < /dev/null &
  log "sampler, probe, load started; deadline in ${HOLD_S:-3720} s"
}

case "${1:?gate|up|down}" in gate) gate;; up) up;; down) down;; *) echo "gate|up|down" >&2; exit 2;; esac
