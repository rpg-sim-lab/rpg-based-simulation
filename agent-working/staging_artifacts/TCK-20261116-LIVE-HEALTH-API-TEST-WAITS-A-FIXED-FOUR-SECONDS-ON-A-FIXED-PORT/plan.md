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

# Plan
1. Pick a free port by binding port 0 and pass it with `--port`.
2. Replace the fixed sleep with `wait_for_server_ready`, inside the `try`.
3. Write the server log under `tmp_path`; on any failure add its last 40 lines to the exception as a note; delete nothing.

Scope guard: one test file; no `src/`, endpoint or helper change. The other fixed ports are listed, not changed.
