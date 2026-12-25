#!/usr/bin/env bash
# Checks 1-6, 8 and the disk-rule proof (9) of the ticket's run plan, each to $RUN/checks_<n>_*.txt (check 7 is mem_summary.py over the sampler CSV).
# Usage: source env.sh first, then: checks.sh <1|2|3|4|5|6|8|9|all> (all = 1-6). Read-only against the running stack, except check 6's two ntfy publishes.
# Grafana's API calls share gapi(), which keeps the admin password off argv.
# Secrets (Grafana admin password, ntfy topic and token) stay in shell variables and reach curl over stdin (-K -); nothing prints them.
set -u; : "${RUN:?source env.sh}"; cd "$WT"
stamp(){ echo "== $(date -u +%FT%TZ) $1"; }
pq(){ curl -s -G "$PROM/api/v1/query" --data-urlencode "query=$1" | python3 -c 'import json,sys
for r in json.load(sys.stdin)["data"]["result"]: print(r["metric"], r["value"][1])'; }
gapi(){ local pw; pw=$(tr -d '[:space:]' < docker/secrets/grafana_admin_password); curl -s -K - <<<"url = \"$GRAF$1\"
user = \"admin:$pw\""; }

c1(){ stamp "running image ids vs the 10 pins"
  for s in redis prometheus ntfy redis-exporter node-exporter grafana loki alloy docker-socket-proxy tempo; do
    pin=$($DC config --format json | python3 -c "import json,sys;print(json.load(sys.stdin)['services']['$s']['image'])")
    run=$(docker inspect -f '{{.Image}}' "platform-$s-1"); want=sha256:${pin##*@sha256:}
    echo "$s pin=$pin running_image_id=$run $([ "$run" = "$want" ] && echo MATCH || echo MISMATCH)"
  done; } > "$RUN/checks_1_images.txt"

c2(){ stamp "exporter v1.100.0 reads redis 8.12.2"; pq 'redis_instance_info'; pq 'redis_up'; } > "$RUN/checks_2_redis_exporter.txt"

c3(){ stamp "ai_worker health, stream group, AOF"
  echo "ai_worker health: $(docker inspect -f '{{.State.Health.Status}} restarts={{.RestartCount}}' platform-ai_worker-1)"
  docker exec platform-ai_worker-1 python -c "import urllib.request;print([l for l in urllib.request.urlopen('http://127.0.0.1:9108/metrics',timeout=3).read().decode().splitlines() if l.startswith('sim_stream_consumer_up')])"
  echo "-- XINFO GROUPS simulation:events"; docker exec platform-redis-1 redis-cli XINFO GROUPS simulation:events
  echo "-- CONFIG GET appendonly"; docker exec platform-redis-1 redis-cli CONFIG GET appendonly
  echo "-- INFO server/persistence (selected)"; docker exec platform-redis-1 redis-cli INFO | grep -E '^(redis_version|aof_enabled|aof_last_write_status|aof_last_bgrewrite_status|loading|rdb_last_bgsave_status):'
  echo "-- redis log, AOF load lines"; docker logs platform-redis-1 2>&1 | grep -iE 'aof|ready to accept|error|version' | head -20; } > "$RUN/checks_3_ai_worker_redis.txt" 2>&1

c4(){ stamp "prometheus targets"
  curl -s "$PROM/api/v1/targets?state=active" | python3 -c 'import json,sys
t=json.load(sys.stdin)["data"]["activeTargets"]
for x in sorted(t,key=lambda x:x["labels"]["job"]): print(x["labels"]["job"],x["scrapeUrl"],x["health"],repr(x["lastError"]))
print("up",sum(x["health"]=="up" for x in t),"of",len(t))'
  stamp "prometheus log, WAL replay"; docker logs platform-prometheus-1 2>&1 | grep -iE 'wal|replay|level=(warn|error)' | head -30
  stamp "grafana rules"
  gapi /api/prometheus/grafana/api/v1/rules | python3 -c 'import json,sys
g=json.load(sys.stdin)["data"]["groups"]; r=[x for y in g for x in y["rules"]]
print("groups",len(g),"rules",len(r))
for x in r: print(x["name"],x.get("health"),x.get("state"),repr(x.get("lastError","")))'
  stamp "datasources"; gapi /api/datasources | python3 -c 'import json,sys
for d in json.load(sys.stdin): print(d["name"],d["type"],d["uid"])'
  stamp "dashboards"; gapi '/api/search?type=dash-db' | python3 -c 'import json,sys
for d in json.load(sys.stdin): print(d["uid"],d["title"])'
  echo "-- provisioned dashboard files"; ls docker/grafana/dashboards; } > "$RUN/checks_4_targets_rules.txt" 2>&1

c5(){ stamp "alloy -> loki"
  pq 'sum by (status_code) (loki_write_request_duration_seconds_count)'; pq 'loki_write_sent_entries_total'; pq 'loki_write_dropped_entries_total'
  stamp "probe stream (level and component labels) and lines per container, last 10 min"
  local from; from="start=$(( $(date +%s) - 600 ))000000000"
  curl -s -G "$LOKI/loki/api/v1/query_range" --data-urlencode 'query={level=~".+",component=~".+"}' --data-urlencode "$from" --data-urlencode limit=1000 \
    | python3 -c 'import json,sys
d=json.load(sys.stdin)["data"]["result"]; print("labelled streams",len(d),"entries",sum(len(s["values"]) for s in d))
for s in d: print("labels",s["stream"]); print("first line",s["values"][0][1])'
  curl -s -G "$LOKI/loki/api/v1/query" --data-urlencode 'query=sum by (container) (count_over_time({container=~".+"}[10m]))' \
    | python3 -c 'import json,sys
r=json.load(sys.stdin)["data"]["result"]; print("containers",len(r))
for x in sorted(r,key=lambda x:x["metric"]["container"]): print(x["metric"]["container"],x["value"][1])'
  echo "alloy health (its healthcheck reads /-/ready): $(docker inspect -f '{{.State.Health.Status}} restarts={{.RestartCount}}' platform-alloy-1)"; } > "$RUN/checks_5_loki.txt" 2>&1

c6(){ stamp "ntfy v2.38.4 deny-all (topic and credentials redacted)"
  TOPIC=$(tr -d '[:space:]' < docker/secrets/ntfy_topic); TOKEN=$(tr -d '[:space:]' < docker/secrets/ntfy_token)
  echo "anonymous publish -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC\"
data = \"proof run anon publish\"")"
  echo "anonymous read -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC/json?poll=1&since=10m\"")"
  echo "token publish (grafana write-only token) -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC\"
header = \"Authorization: Bearer $TOKEN\"
data = \"TCK-20261224 proof run: token publish check\"")"
  unset TOPIC TOKEN; } > "$RUN/checks_6_ntfy_auth.txt" 2>&1

c8(){ stamp "grafana 13.4 start: health, restarts, plugin and error lines"
  docker inspect -f 'health={{.State.Health.Status}} restarts={{.RestartCount}} started={{.State.StartedAt}}' platform-grafana-1
  echo "-- health log (first probes)"; docker inspect -f '{{range .State.Health.Log}}{{.Start}} exit={{.ExitCode}}{{println}}{{end}}' platform-grafana-1
  echo "-- plugin lines"; docker logs platform-grafana-1 2>&1 | grep -i 'plugin' | grep -iE 'install|download|error|fail|timeout|assistant' | head -30
  echo "-- level=error"; docker logs platform-grafana-1 2>&1 | grep -c 'level=error'; docker logs platform-grafana-1 2>&1 | grep 'level=error' | head -20
  echo "-- HTTP Server Listen"; docker logs -t platform-grafana-1 2>&1 | grep -m1 'HTTP Server Listen'; } > "$RUN/checks_8_grafana_start.txt" 2>&1

c9(){ local M='node_filesystem_avail_bytes{mountpoint=~"^(/|/data)$"}' S='node_filesystem_size_bytes{mountpoint=~"^(/|/data)$"}'
  local U="predict_linear($M[6h], 86400)"
  stamp "rule as Grafana loaded it"
  gapi /api/v1/provisioning/alert-rules/base-disk-will-fill | python3 -c 'import json,sys
r=json.load(sys.stdin); print(r["title"],"for",r["for"],"noData",r["noDataState"]); print(r["data"][0]["model"]["expr"])'
  gapi /api/prometheus/grafana/api/v1/rules | python3 -c 'import json,sys
for g in json.load(sys.stdin)["data"]["groups"]:
  for x in g["rules"]:
    if x["name"]=="DiskWillFillIn24h": print("state",x.get("state"),"health",x.get("health"),repr(x.get("lastError","")))'
  stamp "free percent"; pq "100 * $M / $S"
  stamp "unguarded"; pq "$U"
  stamp "guarded at 25 (the rule)"; pq "$U and (100 * $M / $S < 25)"
  stamp "negative control, bound 10"; pq "$U and (100 * $M / $S < 10)"
  stamp "positive control, bound 101 (every mount passes the guard)"; pq "$U and (100 * $M / $S < 101)"
  stamp "synthetic falling series: predict_linear below 0, unguarded"
  local F="vector(1e9 - (time() - $(date +%s)) * 1e6)"
  pq "predict_linear($F[10m:10s], 86400)"
  stamp "same, guarded by /data's live free percent (kept only if it is under 25)"; pq "predict_linear($F[10m:10s], 86400) and on() (100 * node_filesystem_avail_bytes{mountpoint=\"/data\"} / node_filesystem_size_bytes{mountpoint=\"/data\"} < 25)"
  stamp "lowest unguarded value over the run"; pq "min_over_time(($U)[20m:15s])"
  stamp "oldest node_filesystem sample kept (15 d range, 180 s step)"
  curl -s -G "$PROM/api/v1/query_range" --data-urlencode "query=$M" --data-urlencode "start=$(( $(date +%s) - 15*86400 ))" --data-urlencode "end=$(date +%s)" --data-urlencode step=180 \
    | python3 -c 'import json,sys,datetime
for r in json.load(sys.stdin)["data"]["result"]:
  v=r["values"]; f=lambda t: datetime.datetime.fromtimestamp(float(t), datetime.timezone.utc).strftime("%FT%TZ")
  print(r["metric"]["mountpoint"],"first",f(v[0][0]),"last",f(v[-1][0]),"points",len(v))'; } > "$RUN/checks_9_disk_rule.txt" 2>&1

case "${1:?1-6, 8, 9 or all}" in all) c1; c2; c3; c4; c5; c6;; [1-689]) "c$1";; *) echo "unknown check $1" >&2; exit 2;; esac
