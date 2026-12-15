---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE
phase: inprogress
date: 2026-12-15
tags: [simulation-quality, combat]
---

# Test plan

No code change, so no test change. The measurement is the kit: 6 audit runs (3 keys x parent and merge), no pytest while it runs (busy gate), run data cleaned by id. Checks: (A) fresh scored events equal q44's audit1 scored events per arm (else the q44 arms are not reused and the fresh arms are the evidence); the spy errors list is empty; every run exits 0.
