---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261228-FRIENDS-NEAR-THE-ENEMY-COUNT-AS-COMPANY-TOO
date: 2026-12-28
tags: [cognition, combat]
---

# Test plan

**Scene, real kernel, default flags** (`tests/mechanic_scenarios/test_friends_on_the_far_side_of_an_enemy_count.py`, with `run_with_control`, built like the scene of the own companions):
- Holder beside the attacker; two companions on the attacker's other side, 4 to 6 tiles from the attacker and more than 4 from the holder. Same bands, so alone the holder cannot win.
- Guards against a wolf, and wolves against a person. The holder lands the first blow. Control: the second distance off (set equal to a value that brings nobody in): nobody strikes.
- Setup check: the judgement counts 2 own companions, all are seen, and the distances are as stated.
- The companions may walk. If they come within 4 tiles before the first blow in the control arm, wall them or shorten the run; never change the rule or a value.

**Unit** (`tests/unit/engine/test_power_judgement_own_company.py`, `tests/unit/engine/test_power_judgement.py`, `tests/unit/content/test_power_settings.py`):
- 6 tiles from the enemy counts, 7 does not; 4 from the friend still counts; 5 from the friend and 7 from the enemy does not.
- The other's side by the same table, its friends beside the observer.
- Third faction beside the enemy: both counts 0.
- An unseen friend does not count. A friend that just stepped away from the enemy does not count.
- The data field is required, whole and at least 1.

**Related, by the queued check:** every test naming `judge_power`, `power_settings` or `own_company`; `tests/unit/engine`, `tests/unit/content`, `tests/unit/ai`, `tests/mechanic_scenarios`; the perception, closure and tuning-literal checks in tests/architecture. Slow tests in touched areas are run by the planner.
