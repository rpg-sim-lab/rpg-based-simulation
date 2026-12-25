---
status: historical
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER
phase: done
date: 2026-12-24
artifact_type: test_plan
tags: [combat]
---

# TCK-20261215-SERIALIZED-SIMULATION-EVENTS-DROP-TARGET-ID-SO-ENGAGEMENTS-NAME-NO-ATTACKER: test_plan

Written at close.

Unit: set, unset, stream. Real kernel: one fight and one control with the orc out of reach. SimQ extraction equal before and after on one anchor world (host job).

## Proof Plan

- level: unit and real-kernel scenario
- proof kind: behaviour with a control
- oracle source: the event shaper (entity is the defender, target the attacker)
- expected effect: the written engagement row names the attacker; the control writes none
- selected commands: pytest on the two new test files (run by CI)
