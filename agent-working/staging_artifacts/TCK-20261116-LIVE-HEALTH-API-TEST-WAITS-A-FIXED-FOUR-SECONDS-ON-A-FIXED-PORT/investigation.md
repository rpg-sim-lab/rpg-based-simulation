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

# Investigation
Written at implementation time (2026-12-24), after the edit was drafted.

- `tests/api/test_live_health_api.py` on main still had port 8021, `time.sleep(4.0)` and `os.remove` of the log in `finally`.
- `tests/api/server_readiness.py::wait_for_server_ready` (TCK-20261004-TEST-ARCH-MAINT3-API-SERVER-READINESS-POLL) already polls `/health` with a 30 s bound and fails fast on an exited process. It is reused unchanged.
- The server's output is block-buffered into a file, so a killed server can leave the log empty: `PYTHONUNBUFFERED=1` is set.
- Q1 (other fixed ports in `tests/api`, outside this ticket): `test_rest_parity.py` 8002, 8003; `test_ws_protocol.py` 8004-8008; `test_live_observability_status.py` 8011; `test_live_entity_inspection.py` 8012; `test_observability_websocket.py` 8019.
- `docs/testing/regression_policy.md` names this test in its "server not up" row; that row stays true.
