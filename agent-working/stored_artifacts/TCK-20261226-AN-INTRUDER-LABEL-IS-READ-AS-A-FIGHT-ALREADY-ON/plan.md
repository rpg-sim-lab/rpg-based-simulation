---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-AN-INTRUDER-LABEL-IS-READ-AS-A-FIGHT-ALREADY-ON
artifact_type: plan
tags: [cognition]
---

# Plan

Written at close (2026-12-26), from the work as done.

1. `noticing_context` in `src/engine/body_verdicts.py`: hostility as if a fight were on, with `intruding=False` unless the pair `is_engaged`.
2. The six noticing sites pass it to their own `are_entities_hostile` call. `src/systems/` takes it through `src/ai/goals/perceived_view.py`.
3. Chapter 04 and divergence 2.293 say the same.

Not in scope: trespass detection, contextual threat rows, the attack law.
