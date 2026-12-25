---
status: active
layer: platform
authority: P2
audience: agent
tags: [platform, observability]
---

# Runbooks (local observability stack)

Every alert rule in `docker/grafana/provisioning/alerting/rules-base.yaml` has a `runbook_url` pointing here. Alerts go from Grafana to the local ntfy (no Alertmanager, ADR D5). Evidence labels follow ADR D7.

| Alert | Rule `for` | Runbook | Drill record |
|---|---|---|---|
| `TargetDown` | 2m | [target-down.md](target-down.md) | [2026-10-18 target-down drill](records/2026-10-18-target-down-drill.md) (stop Loki) |
| `PrometheusUnreachable` | 2m | [alerting-pipeline.md](alerting-pipeline.md) | not drilled |
| `GrafanaAlertingFailures` | 0s | [alerting-pipeline.md](alerting-pipeline.md) | not drilled |
| `DiskSpaceLow` | 10m | [disk-space.md](disk-space.md) | proven by query only ([drill record](records/2026-10-18-target-down-drill.md), section 5) |
| `DiskWillFillIn24h` | 30m | [disk-space.md](disk-space.md) | proven by query only |
| `ApiLatencyP95High` | 2m | [api-latency-slo.md](api-latency-slo.md) | fire test: a Locust step above the knee (see the SLO record) |
| `ApiErrorRateHigh` | 2m | [api-latency-slo.md](api-latency-slo.md) | not drilled |
| `LogShippingErrors` | 10m | [log-shipping.md](log-shipping.md) | live proof: a stopped alloy, a fresh alloy against the 403, and a quiet stack (see the [alloy record](records/2026-10-28-alloy-log-shipping.md)); with Loki's named volume, 3,885 and 2,076 entries sent with no 500 and the alert inactive in two runs, and the Loki disk-throttle cause ([2026-11-12 record](records/2026-11-12-loki-volume-and-api-dashboard.md)) |
| `RedisDown` (cause alert) | 30s | [redis-down.md](redis-down.md) | the Redis-stop drill under load (see `records/`) |
| `AiWorkerLagHigh` | 2m | [ai-worker-lag.md](ai-worker-lag.md) | stop ai_worker while the engine publishes ([2026-10-26 record](records/2026-10-26-ai-worker-lag-alert.md)) |
| `AiWorkerPendingHigh` | 2m | [ai-worker-lag.md](ai-worker-lag.md) | not drilled |

Records of measured runs and drills are in `records/`.

Owner-run procedures (nothing an agent runs): [docker-image-store-move.md](docker-image-store-move.md), moving Docker's containerd image store off the root disk (planned, not yet run).

Compose stack API keys (fail-closed by default; two gitignored files hold the pair; nginx adds the key): [compose-api-key.md](compose-api-key.md).

Owner-run: rotating the local ntfy alert topic: [ntfy-topic-rotation.md](ntfy-topic-rotation.md).

## Common steps

- **A container near or over its memory limit:** judge the limit by [memory-limits.md](memory-limits.md).
- **Silence an alert:** Grafana, Alerting, Silences, New silence. Match `alertname` (and `job` or `mountpoint`) and set an end time. A silence stops the ntfy message, not the evaluation.
- **Escalation:** the owner. These alerts watch one local host; there is no on-call rotation.
- **Where the messages go:** the local ntfy on `127.0.0.1` (port `NTFY_PORT`, default 2586). The topic is in the gitignored `docker/secrets/ntfy_topic`; never paste it into a document.
