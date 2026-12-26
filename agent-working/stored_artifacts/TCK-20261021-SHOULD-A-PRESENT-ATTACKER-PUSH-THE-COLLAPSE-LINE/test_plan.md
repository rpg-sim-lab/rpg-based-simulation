---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261021-SHOULD-A-PRESENT-ATTACKER-PUSH-THE-COLLAPSE-LINE
date: 2026-12-25
tags: []
---

# Test plan

- Scene: one tactical pass; a hostile on the next tile that struck the body this tick (staged on the record, asserted with `hostile_acts_on`).
- Main: debt at the collapse line, the body collapses. Person with a wolf attacker, wolf with a person attacker.
- Control: same scene, 0.5 below the line, no collapse (observed: both flee).
- Not covered: a kernel run; a held ATTACK that bypasses the pass.
