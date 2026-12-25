---
status: active
layer: world
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261225-A-BODY-THAT-AGREES-TO-HELP-DOES-NOT-GO-TO-THE-ONE-WHO-ASKED
phase: open
date: 2026-12-25
tags: []
---

# Test plan

## Proof Plan

- level: real-kernel scenario (`tests/helpers/scenario.py`, `run_with_control`), default flags
- proof kind: state after the run, with a control arm
- oracle source: SOC-05 and rpg-planner's criteria
- expected effect: below
- selected commands: the new scenario file, `tests/unit/domains/cooperation`, `tests/unit/social`, `tests/architecture`, the health check and the mypy gate

## Scenario (two kinds that can ask)

| # | stage | expect | control |
|---|---|---|---|
| 1 | helper 13 tiles from the asker, asker has a task with a place | helper takes the task, goes there, is in the band once within 10 | no need: no offer, no band |
| 2 | same | the pair holds one agreement, one record on each side | |
| 3 | helper starving | it eats first | fed helper starts at once |
| 4 | asker dies on the way | helper drops the task; record FAILED on both | |
| 5 | final state of 1 | no helper objective targets the asker's position or id | |
| 6 | expiry | the social outcome is applied once | |
| 7 | need without a place (healer, carry) | no offer | a guide need offers |
| 8 | helper has the lower id | the asker leads the band | |

A proves 2, 4 (record), 6, 7, 8 and the scorer half of 5; B proves 1, 3, 4 (task) and 5.

Existing tests expected to change: those that assert the one-sided record, or a recruitment goal from `SocialContractGoalScorer`. Each goes to rpg-planner before it is edited.
