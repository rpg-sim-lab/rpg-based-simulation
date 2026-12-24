---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261224-M1-R3C-ADVENTURING-AND-JOB-CHOICE-READ-THE-OCCUPATION-NOT-A-ROLE-NUMBER
phase: done
date: 2026-12-24
artifact_type: test_plan
tags: []
---

# Test plan

Written at close from the accepted plan draft (rpg-planner, rpg-designer) and the work as done.

- Real kernel, default flags: the same body is routed with the hero occupation and not with guard; a child coming of age and a newborn taking a job write the occupation.
- Unit: load validation; who may take a job; fills_job against the old role numbers; quest match follows the occupation; assembled archetype-less bodies (merchant not routed, hero routed).
- Affected test files and tests/architecture at the branch head, mypy, code-health; corpus failures compared with main.
