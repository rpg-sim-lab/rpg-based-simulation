#!/usr/bin/env bash
# Checks 1-6 of the ticket's run plan, each to $RUN/checks_<n>_*.txt (check 7 is mem_summary.py over the sampler CSV).
# Usage: source env.sh first, then: checks.sh <1|2|3|4|5|6|all>. Read-only against the running stack, except check 6's two ntfy publishes.
# Secrets (Grafana admin password, ntfy topic and token) stay in shell variables and reach curl over stdin (-K -); nothing prints them.
set -u; : "${RUN:?source env.sh}"; cd "$WT"
stamp(){ echo "== $(date -u +%FT%TZ) $1"; }
pq(){ curl -s -G "$PROM/api/v1/query" --data-urlencode "query=$1" | python3 -c 'import json,sys
for r in json.load(sys.stdin)["data"]["result"]: print(r["metric"], r["value"][1])'; }

c1(){ stamp "running image ids vs the 5 pins"
  for s in redis ntfy redis-exporter grafana loki; do
    pin=$(docker compose -p platform --profile observability config --format json | python3 -c "import json,sys;print(json.load(sys.stdin)['services']['$s']['image'])")
    run=$(docker inspect -f '{{.Image}}' "platform-$s-1"); want=sha256:${pin##*@sha256:}
    echo "$s pin=$pin running_image_id=$run $([ "$run" = "$want" ] && echo MATCH || echo MISMATCH)"
  done; } > "$RUN/checks_1_images.txt"

c2(){ stamp "exporter v1.99.0 reads redis 8.12"; pq 'redis_instance_info'; pq 'redis_up'; } > "$RUN/checks_2_redis_exporter.txt"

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
  stamp "grafana rules"
  pw=$(tr -d '[:space:]' < docker/secrets/grafana_admin_password)
  curl -s -K - <<<"url = \"$GRAF/api/prometheus/grafana/api/v1/rules\"
user = \"admin:$pw\"" | python3 -c 'import json,sys
g=json.load(sys.stdin)["data"]["groups"]; r=[x for y in g for x in y["rules"]]
print("groups",len(g),"rules",len(r))
for x in r: print(x["name"],x.get("health"),x.get("state"),repr(x.get("lastError","")))'; unset pw; } > "$RUN/checks_4_targets_rules.txt" 2>&1

c5(){ stamp "alloy -> loki"
  pq 'sum by (status_code) (loki_write_request_duration_seconds_count)'; pq 'loki_write_sent_entries_total'; pq 'loki_write_dropped_entries_total'
  stamp "loki streams, last 10 min"
  curl -s -G "$LOKI/loki/api/v1/query_range" --data-urlencode 'query={container=~".+"}' --data-urlencode "start=$(( $(date +%s) - 600 ))000000000" --data-urlencode limit=1000 \
    | python3 -c 'import json,sys
d=json.load(sys.stdin)["data"]["result"]; print("streams",len(d),"entries",sum(len(s["values"]) for s in d)); print(sorted({s["stream"].get("container") for s in d}))'; } > "$RUN/checks_5_loki.txt" 2>&1

c6(){ stamp "ntfy v2.38.3 deny-all (topic and credentials redacted)"
  TOPIC=$(tr -d '[:space:]' < docker/secrets/ntfy_topic); TOKEN=$(tr -d '[:space:]' < docker/secrets/ntfy_token)
  echo "anonymous publish -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC\"
data = \"proof run anon publish\"")"
  echo "anonymous read -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC/json?poll=1&since=10m\"")"
  echo "token publish (grafana write-only token) -> HTTP $(curl -s -o /dev/null -w '%{http_code}' -K - <<<"url = \"$NT/$TOPIC\"
header = \"Authorization: Bearer $TOKEN\"
data = \"TCK-20261204 proof run: token publish check\"")"
  unset TOPIC TOKEN; } > "$RUN/checks_6_ntfy_auth.txt" 2>&1

case "${1:?1-6 or all}" in all) c1; c2; c3; c4; c5; c6;; [1-6]) "c$1";; *) echo "unknown check $1" >&2; exit 2;; esac
