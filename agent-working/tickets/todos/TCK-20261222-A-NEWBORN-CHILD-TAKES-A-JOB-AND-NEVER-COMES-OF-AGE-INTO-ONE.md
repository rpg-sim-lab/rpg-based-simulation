---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-NEWBORN-CHILD-TAKES-A-JOB-AND-NEVER-COMES-OF-AGE-INTO-ONE
phase: open
date: 2026-12-22
tags: [agency]
---

# TCK-20261222-A-NEWBORN-CHILD-TAKES-A-JOB-AND-NEVER-COMES-OF-AGE-INTO-ONE

## Title
A newborn child takes a job, because the job-change goal never checks the life stage; its coming-of-age roll is then skipped

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src S; layers 2

## Request Summary
Found while reviewing stage 8a (TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION). It is on main and is not caused by 8a.

`OccupationChangeGoalScorer.score` (src/ai/goals/occupation_change_scorer.py) asks only for role CITIZEN, an open slot and a fitting attribute. It never reads `life_stage`. The Mechanics Bible 04 section 9, first paragraph, names that scorer as serving adults: "A genuinely weighted (not fixed-priority) occupation-selection roll fires once when a citizen child reaches adulthood, filling the same `role_set` slot `OccupationChangeGoalScorer` (...) later reads for adult occupation changes".

**Measured** (urban_political, seed 42, 5,000 ticks, base a166462ad and 8a's head alike): body 31 is born at tick 2910, has life stage CHILD, and changes from CITIZEN to WORKER at tick 3030, aged 119 ticks. A child becomes an adult at 3,456,000 ticks. It was the only job change in the three seed-42 worlds measured. The body then joined party formations and died in combat at tick 3684, still a CHILD.

**Second effect** (by reading, not run): the coming-of-age roll (`LifecycleSystem.resolve_lifecycle`) needs role CITIZEN, so a child that already took a job never gets that roll.

**Other work paths** (read on origin/main 8858107a3, nothing run):
- Paid shift: no life-stage check. `shift_takeable`, `shift_startable` and `work_update` (src/engine/work_shift.py) ask about the building, the wage, survival and threat; the hunger goal's earn step (src/ai/goals/opening_steps.py) uses the same tests. A hungry child without coin can work a shift for its meal.
- Harvesting: no check in `HarvestScorer` (src/ai/goals/scorers.py), but the goal's score is halved for a CHILD (`LifeStageService.get_goal_multipliers`, "harvesting": 0.5), so a child gathers less by design.
- Hauling: src/ has no hauling work.
- The job-change goal has no life-stage multiplier either ("occupation_change" is not in that table).

With 8a merged, the child also carries the occupation label, for example `worker`.

## Scope
1. A body that is a CHILD never scores the job-change goal. The life stage is read from the body, with no per-kind or per-role exception.
2. Leave the paid shift and harvesting as they are (designer ruling 2026-12-22, relayed by rpg-planner). A shift sets no role; it is an ordinary way to get meal money (SURV-06, EXCH-02). The 0.5 harvesting multiplier applies to the HARVESTING goal only; a hungry child's forage step is scored under HUNGER, with no child multiplier.
3. State the rule in Bible 04 beside section 9, and update parity STRAT-259. Add this limits line: "A child still earns a meal by a paid shift: no parent feeds its young yet (TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG)."

## Out of Scope
- The coming-of-age roll itself, and the open-job table of 8a.
- Whether a child may join a party or fight.

## Acceptance Criteria
- A child citizen beside an open, fitting job keeps role and occupation in a real-kernel scenario; an adult in the same place takes the job (control).
- A hungry CHILD with no coin that knows an inn still gets the EARN_THEN_BUY step, and its role and occupation are unchanged after the shift.
- A child that comes of age as a citizen still gets its roll.
- The number of job changes by children in the comparison run above is 0.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION: its PR body discloses this.
- TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG: takes feeding by parents into its scope (rpg-planner files that text)
- TCK-20260824-OCCUPATION-CHANGE-TRIGGER, TCK-20260902-COMING-OF-AGE-ARCHETYPE-CHOICE

## Related Docs
- docs/mechanics/04_strategic_cognition.md section 9
- docs/parity_ledger/strategic_cognition.yaml (STRAT-259, STRAT-267)

## Related Stored Artifacts
- none

## Related Code Areas
- src/ai/goals/occupation_change_scorer.py, src/systems/lifecycle_systems/lifecycle.py, src/ai/life_stage.py

## Assumptions / Open Questions
- Once fixed, no job change is left in the measured seed-42 worlds, so 8a's writer is shown there only by its staged scenario.
- Decided: no job (role change) for a CHILD; paid shifts stay open to it (Scope 2).

## Durable state, lifecycle and clocks
None new. It reads `identity.life_stage`, which the lifecycle system owns.

## Problem
A newborn becomes a worker within 120 ticks of its birth, and loses the choice of work it should get on growing up.

## Approach
One life-stage check in the job-change goal, a scenario with a child and an adult, and the rule in the Bible.

## Revert Path
Revert the PR; no state shape changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
