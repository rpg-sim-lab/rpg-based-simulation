---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261224-TWO-BODIES-THAT-CLOSE-ON-EACH-OTHER-SIDESTEP-THE-SAME-WAY-AND-NEVER-MEET
artifact_type: plan
tags: [combat]
---

# Plan (as approved by rpg-planner by message, written down with the code)

1. `src/engine/closing_step.py`: the quarry of a closing move and its tile this tick; rule A (arrived because the target came) and rule B (wait out a claim beside the target). A before B.
2. The phase hands the quarry to the ladder through the existing per-call `SlidingTick`; the sidestep reads it through `StepQuery`. No new stored field.
3. Guards: closing modes only; rule B below wait count 2; rule A through `in_attack_reach` with the effective range.
4. Docs: Combat Laws, "Two Closing Bodies Meet", cited from the combat spec's ladder. No divergence or parity edit before the milestone.
