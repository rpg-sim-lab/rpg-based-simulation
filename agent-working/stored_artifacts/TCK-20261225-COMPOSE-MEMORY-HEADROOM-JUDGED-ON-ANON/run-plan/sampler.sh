#!/usr/bin/env bash
# Memory sampler, every 10 s, cgroup v2 (systemd driver): appends to $RUN/cgroup_mem.csv until $RUN/sampler.stop exists.
# Reads only memory.* files. memory.events counters are cumulative since the container's cgroup was created; the first and
# last row of a container are its start and end reads.
set -u; : "${RUN:?}"; OUT="$RUN/cgroup_mem.csv"; MiB=1048576
[ -s "$OUT" ] || echo "utc,container,current_mib,anon_mib,active_file_mib,inactive_file_mib,limit_mib,ev_high,ev_max,ev_oom,ev_oom_kill" > "$OUT"
while [ ! -e "$RUN/sampler.stop" ]; do
  t=$(date -u +%FT%TZ)
  for id in $(docker ps -q --no-trunc --filter label=com.docker.compose.project=platform); do
    name=$(docker inspect -f '{{.Name}}' "$id" | tr -d /)
    cg=/sys/fs/cgroup/system.slice/docker-$id.scope; [ -d "$cg" ] || continue
    awk -v t="$t" -v n="$name" -v M=$MiB -v cur="$(cat $cg/memory.current)" -v lim="$(cat $cg/memory.max)" \
      'FILENAME ~ /memory.stat$/ {s[$1]=$2; next} {e[$1]=$2}
       END{printf "%s,%s,%.1f,%.1f,%.1f,%.1f,%s,%d,%d,%d,%d\n",t,n,cur/M,s["anon"]/M,s["active_file"]/M,s["inactive_file"]/M,(lim=="max"?"max":sprintf("%.1f",lim/M)),e["high"],e["max"],e["oom"],e["oom_kill"]}' \
      "$cg/memory.stat" "$cg/memory.events" >> "$OUT"
  done
  sleep 10
done
