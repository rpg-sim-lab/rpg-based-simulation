---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT
artifact_type: investigation
phase: done
date: 2026-12-26
tags: []
---

# Investigation

- Two effects, both only under `suppression_active`: the town pass wrote -20% attack, -20% defence, -10% speed onto a stranger's stored values at every pass; the apply step took 5 readiness a tick from everybody.
- Two things served only them: the wake-up of every body in a suppressed region (apply plan) and the suppressed half of the town pass's region list.
- Nothing in src, tools, data or config sets `suppression_active`; only tests do.
- The legality gate (SABOTAGE, RECRUIT, THEFT) reads the field and is independent.
