---
status: active
layer: simulation
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE
phase: done
date: 2026-12-27
tags: [cooperation, social]
---

# Test plan

## Proof Plan

- level: unit test of the partner list, and the real-kernel scene of TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
- proof kind: the list with and without a record between the two
- oracle source: rpg-planner's ruling of 2026-12-25
- expected effect: one record at most, in either direction; a run-out record or another kind of contract does not block
- selected commands: tests/unit/domains/cooperation, tests/mechanic_scenarios/test_a_helper_walks_to_the_told_place.py
