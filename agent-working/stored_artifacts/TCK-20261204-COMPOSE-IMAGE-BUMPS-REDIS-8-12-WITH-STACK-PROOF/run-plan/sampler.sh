#!/usr/bin/env bash
# Memory sampler, every 10 s, cgroup v2 (systemd driver): appends to $RUN/cgroup_mem.csv until $RUN/sampler.stop exists. Reads only memory.* files.
set -u; OUT="$RUN/cgroup_mem.csv"; MiB=1048576
[ -s "$OUT" ] || echo "utc,container,current_mib,anon_mib,active_file_mib,inactive_file_mib,file_mib,peak_mib,limit_mib" > "$OUT"
while [ ! -e "$RUN/sampler.stop" ]; do
  t=$(date -u +%H:%M:%S)
  for id in $(docker ps -q --filter label=com.docker.compose.project=platform); do
    name=$(docker inspect -f '{{.Name}}' "$id" | tr -d /); full=$(docker inspect -f '{{.Id}}' "$id")
    cg=/sys/fs/cgroup/system.slice/docker-$full.scope; [ -d "$cg" ] || continue
    awk -v t="$t" -v n="$name" -v M=$MiB -v cur="$(cat $cg/memory.current)" -v pk="$(cat $cg/memory.peak 2>/dev/null || echo 0)" -v lim="$(cat $cg/memory.max)" \
      '$1=="anon"{a=$2} $1=="active_file"{af=$2} $1=="inactive_file"{inf=$2} $1=="file"{f=$2}
       END{printf "%s,%s,%.1f,%.1f,%.1f,%.1f,%.1f,%.1f,%s\n",t,n,cur/M,a/M,af/M,inf/M,f/M,pk/M,(lim=="max"?"max":sprintf("%.1f",lim/M))}' $cg/memory.stat >> "$OUT"
  done
  sleep 10
done
