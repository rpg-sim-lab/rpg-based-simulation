---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS
date: 2026-12-25
tags: []
---

# Investigation

## Findings
- A goal pass that ends the current project clears it and returns; the body waits for its next pass.
- A second choice made with the view but the stored state adopted a copy of the finished goal: `cnt_recruit_22_45_1`, RECRUITMENT, source 22, target 45, ACTIVE, is held by subject 22, its own source, so `apply_leadership_influence` read the subject's own pre-ending objective as a leader's (host job q514 trace, contract printed by q516).
- The view must also hold the turning points an ending adds: goal scoring reads them.
- Three A4 rows (40, carried, goblin 42/43/49) part on work-queue order alone: the held body is served at tick 0, the twin at tick 3.
- 6-True-goblin-43: the step at tick 19 goes to the group anchor, the same with the second choice disabled; not traced further.
- 11 second choices in 100 ticks of frontier_living_world seed 42, mean 1.04 ms.
- Fresh-eyes review: the goal pass after the first half of the fused pass read the stored state and had no repeat guard; both fixed.
