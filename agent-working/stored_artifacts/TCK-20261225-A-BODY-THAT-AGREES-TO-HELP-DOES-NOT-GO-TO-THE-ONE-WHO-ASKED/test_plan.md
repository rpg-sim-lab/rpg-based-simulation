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
| 1 | helper within sight of the asker; asker's task has a place | helper takes it and walks to the told place (asserted on its own); separately, it is in the band once within 10 | no need: no offer; outside sight: no offer |
| 2 | same | one agreement, on the asker; no second offer to the pair while live | |
| 3 | helper starving | eats first, then takes the task up | fed helper starts at once |
| 4 | asker dies out of the helper's sight | CANCELLED next tick, trust and reputation unchanged (also with a formed band); helper drops the task on perceiving the body, arriving or at until | in sight: drops at once |
| 5 | final state of 1 | no helper project has the asker's position or id as target | |
| 6 | expiry | outcome applied once; project RESOLVED | death and expiry in one pass: CANCELLED |
| 7 | hurt asker resting where it is (`rest_here`) | no offer | hurt asker walking elsewhere offers |
| 8 | trusted body out of sight; asker asleep or helper asleep | no offer | in sight and awake: offer |
| 9 | same task, new place | in sight: helper follows the new place | out of sight: walks to the old one |
| 10 | task names an enemy | helper walks to the told tile; the project does not end on the way; it may decline the fight | |
| 11 | helper with an agreed task has a need | no offer from that task | its own task: offers |
| 12 | helper arrives, nobody there | looks, task over, does not stand | |
| 13 | asker takes another task and ends the old project | the helper's task is over, not re-pointed | old project only suspended: stays |
| 14 | asker eats or sleeps (project SUSPENDED) | entry and place stay | |
| 14b | guide case: same key, the objective has no place of its own | the told place stays | |
| 15 | asker already in a band | no offer | not in a band: offer |
| 16 | helper cannot be told at acceptance | offer lapses, no entry | |

Also: LOAN project unaffected; save, load and replay round trip of `agreed_tasks`; old checkpoint still loads; worker-packet run equals sequential.

Existing tests expected to change: those asserting a recruitment goal from `SocialContractGoalScorer` or a party goal from `apply_leadership_influence` (`tests/unit/social/test_party_coordination.py`, `test_social_lifecycle.py`). Each goes to rpg-planner before it is edited.
