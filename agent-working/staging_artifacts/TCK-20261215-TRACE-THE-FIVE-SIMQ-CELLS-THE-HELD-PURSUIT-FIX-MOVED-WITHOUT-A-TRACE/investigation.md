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

# Investigation: the five cells

Written at start; the findings are added at close. Known before the run: #1139's q44 arms (b63b86b11 against b18564299) kept only the scored events, no killers, so a fresh paired run with raw events is needed. The merge commit differs from b63b86b11 in 6 refactor src files (+37/-75); the parent of the merge has the same src/ and data/ as q44's base. Reuse of the q44 arms is decided by the kit's validity check (A), not assumed.
