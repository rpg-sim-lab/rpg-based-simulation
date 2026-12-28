---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261226-A-SUSPENDED-PROJECT-IS-RESUMED-WITHOUT-A-MARGIN-OVER-THE-CURRENT-ONE
date: 2026-12-27
tags: []
---

# Design-fit reply (architecture-reviewer, on the plan, before code)

Verdict: FIT_WITH_CONDITIONS. No new record, key or lifecycle; no coupling to one use case.

| # | Condition | Settled |
|---|---|---|
| 1 | Two held quests: the running one gets the paused one's bid, because the live score is matched by kind | limit until TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES lands (rpg-planner) |
| 2 | A goal that bids best and loses leaves the running goal without its next step | in the plan, point 4 (rpg-planner: yes) |
| 3 | The detour's return is a second door: it matches any old completed detour when nothing is current | text corrected; settled by TCK-20261227-A-GOAL-NAMES-THE-RECORD-IT-PURSUES |
| 4 | The margin does not protect a running adventure route or contract (small score scale) | stated as a limit |
| 5 | A resume that returns nothing would crash | guard in the plan |
| 6 | A paused retreat meets the lock | test row |

Checked and true: one caller of the route, two uses of the resume (route, detour), two callers of the switch check, no other reader of the removed argument; the paused record is weighed at today's worth; a loss renews no lock; the need rule sees the record; the capacity count is unchanged.

# Check of the finished code (same reviewer, 2026-12-27)

First read, on 7152ee798: DEVIATES. A goal paused by a won flight or strike could be written ACTIVE again by the goal pass of the same tick. Fixed (`behind_suspension`), with rows through the fused pass; the wording and the missing rows it named are in too.

Second read, on 4ac831eb9: **FOLLOWS**, no open finding. Known side effect: a rejection count staged in the same pass for the paused goal is lost (harmless).
