---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL

## Title
The four campaign death readers stop reading payload entity_role, which nothing writes (item 8 stage 8c steps 3-4)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 10; src 1-150; layers 2

## Request Summary
A stage of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (item 8), filed as its own child ticket by rpg-planner-ubuntu on 2026-12-16 so that the stage's PR closes a completed ticket (delivery_process.md, "PR size"). The parent stays open until its last stage. Spec: the parent's plan.md, section 8c, steps 3-4 only. Rulings: #634 7739331577, #634 7740252357.

## Scope
Plan section 8c steps 3-4: remove the four dead payload["entity_role"] death readers and update their unit tests to 'label adds nothing'; file the todo ticket 'renown from deeds has no reader at death' (ID-02); replace the ch05 posthumous-fame row near 05_world_evolution.md:736 with a Known gap: line citing it; parity rows named in plan 8c Docs. Not 8c steps 1-2.

## Out of Scope
Every other item 8 stage; see the parent plan's Dependency Map.

## Acceptance Criteria
- No reader in src reads payload["entity_role"].
- The PR shows the writer grep for "entity_role" and its output (no writer).
- Run-neutral: final canonical hash equal before and after on urban_political, frontier_living_world and crowded_frontier at s42 (ruling Q6, #634 7740252357).
- The ID-02 gap ticket is filed and cited by the ch05 Known gap: line.

## Related Tickets
- Parent: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ (plan.md section 8c, steps 3-4 only, investigation.md, test_plan.md)

## Related Code Areas
the four derivers under src/domains/{chronicle,culture,fame,belief_institution}/

## Assumptions / Open Questions
None beyond the parent's.

## Durable state, lifecycle and clocks
No durable state change.

## Problem
Four death readers weigh a death by a payload entity_role label that no code writes: dead branches that encode a role privilege (ID-02).

## Approach
Delete the readers with no-writer evidence, prove run-neutral by hash, record the missing renown-from-deeds reader as a known gap with a ticket.

## Revert Path
Revert the PR. The stage is run-neutral, so nothing downstream depends on it before the next stage.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
