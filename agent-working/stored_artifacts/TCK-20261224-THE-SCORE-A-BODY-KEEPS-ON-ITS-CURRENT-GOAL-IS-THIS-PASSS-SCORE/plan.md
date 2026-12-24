---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE
artifact_type: plan
phase: inprogress
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE: plan

The approved plan is section "Pre-core PR (d)" of the parent ticket's plan.md (v2.2); the ticket repeats it.
One choice made in code: the outer part is a decorator (`_refreshes_current_score`) on `evaluate_strategic_intent`; the body puts the goal scores in `scored`. Every return after scoring passes through it.
