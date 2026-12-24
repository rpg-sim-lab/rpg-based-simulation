---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261116-LIVE-HEALTH-API-TEST-WAITS-A-FIXED-FOUR-SECONDS-ON-A-FIXED-PORT
phase: inprogress
date: 2026-12-24
tags: [testing]
---

# Test plan

| AC | Check |
|---|---|
| AC1 | the test serial, and `-n 2 --dist loadgroup` over `tests/api` |
| AC2 | a server command that exits at once: the test fails quickly and shows the log tail |
| AC3 | no fixed port in the file |

## Proof Plan
No Bible section or parity-ledger entry applies (test-only change); the oracle is the ticket's acceptance criteria.

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| AC1 | API | regression | ticket AC1 | green serial and under xdist | host job q378: `pytest tests/api/test_live_health_api.py`; `pytest -n 2 --dist loadgroup tests/api` |
| AC2 | API | forced failure | ticket AC2 | red within the timeout, message holds the log line | host job q378, the `boom` archive |
| AC3 | API | inspection | ticket AC3 | no port literal | grep of the test file |
