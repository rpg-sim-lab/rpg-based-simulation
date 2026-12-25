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
| 1 | helper 13 tiles from the asker, asker's task has a place | helper takes it, goes there, is in the band once within 10 | no need: no offer, no band |
| 2 | same | the pair holds one agreement, on the asker; no second offer while live | |
| 3 | helper starving | it eats first, then takes the task up | fed helper starts at once |
| 4 | asker dies on the way, out of the helper's sight | the agreement is CANCELLED at once, trust and reputation unchanged; the helper drops the task when it perceives the body, arrives or the time runs out, and does not walk on | asker in sight: drops at once |
| 5 | final state of 1 | no helper objective targets the asker's position or id | |
| 6 | expiry | the outcome is applied once | |
| 7 | hurt asker with no objective and no need place | no offer | hurt asker walking to rest offers, and the helper goes there |
| 8 | asker already in a band | that leader stays | otherwise the asker leads, also with the higher id |
| 9 | asker changes its aim out of sight | helper walks to the told place | in sight: follows the new place |

Also: serialise and replay round trip of `agreed_tasks`; a worker-packet run equals the sequential one.

Existing tests expected to change: those that assert a recruitment goal from `SocialContractGoalScorer` or a party goal from `apply_leadership_influence`. Each goes to rpg-planner before it is edited.
