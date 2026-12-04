# Sourced by every run step (TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF). Nothing here starts a container.
# Project "platform" (-p): the existing platform_* volumes are reused, so redis 8.12 opens the 8.10.3 AOF in place (check 3) and no new volume is created.
# docker/secrets is gitignored and absent in this worktree: step 0 links it to the platform worktree's copy (names only, contents never read or printed).
export WT=/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/platform-implementer-compose
cd "$WT" || return 1
export RUN="${RUN:?set RUN=$WT/agent-working/stored_artifacts/TCK-20261204-COMPOSE-IMAGE-BUMPS-REDIS-8-12-WITH-STACK-PROOF/run-2026-12-<dd>}"
export COMPOSE_ARGS="-p platform --profile observability"
export DC="docker compose $COMPOSE_ARGS"
export SERVICES="backend redis ai_worker prometheus grafana loki alloy docker-socket-proxy node-exporter ntfy redis-exporter tempo"
# stack_guard: memory defaults kept; disk stop line 85 % on the image store and volumes (/data: docker root /data/docker, containerd root /data/containerd) and /.
export MIN_AVAIL_MIB=1500 MAX_SWAP_MIB=7500 MAX_DISK_PCT=85 DISK_PATHS="/ /data/docker /data/containerd"
export PROM=http://127.0.0.1:9090 LOKI=http://127.0.0.1:3100 GRAF=http://127.0.0.1:3000 NT=http://127.0.0.1:2586
