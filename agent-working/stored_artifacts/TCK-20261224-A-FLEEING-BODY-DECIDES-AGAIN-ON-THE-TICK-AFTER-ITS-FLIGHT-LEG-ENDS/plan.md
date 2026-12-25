---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS
artifact_type: plan
date: 2026-12-24
tags: [cognition]
---

# Plan: flight leg done wakes the brain

Written at close of the code step, not before it. The approved plan is the section "Pre-core PR (c)" of the plan in TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA; the ticket Scope repeats it. One change to the plan's placement: the end of the leg is `MovementCandidateSelector.end_finished_flight_leg`, called by `execute_brain`; it keeps a target the decision itself set.
