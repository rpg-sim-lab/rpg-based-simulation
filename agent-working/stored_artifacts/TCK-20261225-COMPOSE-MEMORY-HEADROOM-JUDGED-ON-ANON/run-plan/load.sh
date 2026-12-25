#!/usr/bin/env bash
# Light load until $RUN/sampler.stop exists: every 180 s, what an operator looking at Grafana does (both dashboards, one
# Prometheus and one Loki query through Grafana). The admin password reaches curl over stdin (-K -).
set -u; : "${RUN:?}"; cd "$WT"
gapi(){ local pw; pw=$(tr -d '[:space:]' < docker/secrets/grafana_admin_password); curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$GRAF$1\"
user = \"admin:$pw\""; }
uid(){ local pw; pw=$(tr -d '[:space:]' < docker/secrets/grafana_admin_password); curl -s -K - <<<"url = \"$GRAF/api/datasources\"
user = \"admin:$pw\"" | python3 -c 'import json,sys;print(next(d["uid"] for d in json.load(sys.stdin) if d["type"]==sys.argv[1]))' "$1"; }
P=$(uid prometheus); L=$(uid loki)
while [ ! -e "$RUN/sampler.stop" ]; do
  now=$(date +%s); from=$((now - 900))
  echo "$(date -u +%FT%TZ) dash_sim=$(gapi /api/dashboards/uid/sim-v2) dash_api=$(gapi /api/dashboards/uid/api-v1)" \
    "prom=$(gapi "/api/datasources/proxy/uid/$P/api/v1/query_range?query=up&start=$from&end=$now&step=15")" \
    "loki=$(gapi "/api/datasources/proxy/uid/$L/loki/api/v1/query_range?query=%7Bcontainer%3D~%22.%2B%22%7D&start=${from}000000000&end=${now}000000000&limit=1000")" >> "$RUN/load.txt"
  for _ in $(seq 18); do [ -e "$RUN/sampler.stop" ] && break; sleep 10; done
done
