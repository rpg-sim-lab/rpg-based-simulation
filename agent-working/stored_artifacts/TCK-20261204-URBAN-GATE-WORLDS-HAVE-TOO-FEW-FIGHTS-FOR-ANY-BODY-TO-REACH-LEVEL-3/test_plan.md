---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3
artifact_type: test_plan
tags: [progression]
---

# Test plan: urban fight-count investigation

This is an investigation only: no behaviour changes, so no unit test is added or changed.
- **Evidence checks:**
  - Step A's output is valid only when it is non-empty, ends with all 15 cell sections, and names its input directory.
  - Each cited file is quoted by sha256.
- **Pre-registered readings** for H1, H2 and H3 are in plan.md, Step A. They are fixed before the read.
- **If a later fix ticket follows** (O2 or O3): it carries its own measured works/doesn't signal, which is urban fights survived per active fighter, and a revert path.
