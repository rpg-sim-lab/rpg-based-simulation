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
Removed: the `hero_bonus` in `src/domains/chronicle/significance.py` (score is now `min(1.0, base)`); the `entity_role == "HERO"` branch in `src/domains/culture/deriver.py` (hero_veneration now has no source); the `entity_death` + HERO branch in `src/domains/fame/deriver.py`; the role-keyed origin selection in `src/domains/belief_institution/deriver.py` (`_select_origin_events` now uses `best_quest` only, over `sorted(best_quest)`). Tests now say a label adds nothing. Docs: ch05 hero_veneration row, the posthumous-fame source row replaced by a `Known gap:` line citing TCK-20261216-RENOWN-FROM-DEEDS-HAS-NO-READER-AT-DEATH; fame_legend and culture_drift contracts; parity rows SOC-CHRON-001 and WORLD-FAME-001 text (status stays verified) and the belief row's test_path.

Writer grep on head 46d1836883f7 (`git grep -nE "[\"']entity_role[\"']" -- src tools scripts frontend`, minus three unrelated tools/mechanism_registry mapping files that use the word as a card name): four hits, all docstring lines saying the key has no writer (belief_institution/deriver.py:137, chronicle/significance.py:13, culture/deriver.py:11, fame/deriver.py:10). No dict-literal key, subscript assign, kwarg or `.get` of it remains in src, tools, scripts or frontend. Earlier grep at 1bb36d42d found no writer either (the campaigns orchestrator copies world-event payloads unchanged); one false hit, `identity_role =` in entity_inspector.py, because "identity" contains "entity".

allowlist row CultureDeriver.derive 'HERO' removed with its switch; approved by testing-planner (tests/architecture/name_switch_allowlist.yaml, 6 lines; no other edit under tests/architecture/; test_no_name_switches_in_decision_paths.py 58 passed).

Base: merged the 8a0 branch 84b077c84 (which includes origin/main after #1140 and #1143) into this branch; merge, no rebase.

## Test Summary

## Files Changed

## Completion Summary
