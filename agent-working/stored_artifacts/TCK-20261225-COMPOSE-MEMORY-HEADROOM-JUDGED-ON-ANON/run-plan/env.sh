# Sourced by every run step (TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON). Nothing here starts a container.
# docker/secrets is gitignored: `run.sh up` links it to $SECRETS, outside git and every worktree (contents never printed).
export WT=/data/vboxuser/Work/rpg-based-simulation/.claude/worktrees/platform-implementer
cd "$WT" || return 1
export KIT=$WT/agent-working/stored_artifacts/TCK-20261225-COMPOSE-MEMORY-HEADROOM-JUDGED-ON-ANON/run-plan
export RUN="${RUN:-${KIT%/run-plan}/run-$(date +%F)}"
export SECRETS=/data/vboxuser/platform-secrets
export COMPOSE_ARGS="-p platform --profile observability"
export DC="docker compose $COMPOSE_ARGS"
export SERVICES="backend redis ai_worker prometheus grafana loki alloy docker-socket-proxy node-exporter ntfy redis-exporter tempo"
export MIN_AVAIL_MIB=1500 MAX_SWAP_MIB=7500 MAX_DISK_PCT=85 DISK_PATHS="/ /data"
export GRAF=http://127.0.0.1:3000
