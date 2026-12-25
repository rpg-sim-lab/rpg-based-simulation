#!/usr/bin/env bash
# Check 5's JSON probe (as in docs/runbooks/records/2026-10-28-alloy-log-shipping.md section 3): a throwaway container that only prints JSON lines.
# Usage: probe.sh start|stop. It is not a compose service, so `down` leaves it: stop it before every `down`.
set -u
IMG=redis:8.12.2-alpine@sha256:7c001f908c1ff6b7cb87fabf75dce17abea4de0f4a4a1e26d94a43a7c2a4ddb2
case "${1:?start|stop}" in
  start) docker run -d --name platform-json-probe --network none --memory 32m --tmpfs /data --label com.docker.compose.project=platform --entrypoint sh "$IMG" \
      -c 'i=0; while :; do i=$((i+1)); echo "{\\"level\\":\\"INFO\\",\\"component\\":\\"probe\\",\\"tick\\":$i,\\"message\\":\\"json probe line\\"}"; sleep 2; done' ;;
  stop) docker rm -f platform-json-probe ;;
  *) echo "start|stop" >&2; exit 2 ;;
esac
