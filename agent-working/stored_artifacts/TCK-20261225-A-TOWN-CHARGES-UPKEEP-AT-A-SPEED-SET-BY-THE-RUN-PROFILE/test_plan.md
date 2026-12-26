---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
date: 2026-12-25
tags: [determinism]
---

# Test plan

- Real kernel, one town, profiles differing only in `town_resolution` (1, 3, 10): same purses, debts, shift counts and closures at the same tick. Control main: they differ.
- State hash under PROD_SMALL, base against head, two worlds, short runs: equal.
- Unit: a value below 1 and a missing record are refused; the heal's candidates and ticks are unchanged.
- Existing upkeep tests, visual_assets and api (data change), tests/unit/tools (new src files), mypy gate, health check.

## Proof Plan
level: real kernel. proof kind: scenario with control, hash equality, unit. oracle source: the ticket and rpg-designer's ruling. expected effect: upkeep on ticks 20, 40, ... in every profile. selected commands: the scene script and the touched test files.
