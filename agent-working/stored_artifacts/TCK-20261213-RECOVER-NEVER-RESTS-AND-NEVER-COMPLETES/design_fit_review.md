---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
date: 2026-12-25
tags: []
---

# Design-fit review (rerun on the revised plan)

```
DESIGN-FIT TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
Identity: task action REST_AWAKE; no new stored field
Lifecycle: created on arrival or own tile; ends on recover's end lines, a walking step, a lost bed or a new goal's task; cleared in the action phase
Consumers: adventure recovery route unchanged yes (act), no (end rule keyed to recover); no second one found
Coupling: none in the act or bed seams; recovery_* functions are recover's own policy
Accepted coupling: none
Seams: none tied in shared seams
Principles: P1, P2, P5, P6, P7 met
Verdict: FIT
Reason: The act and its bed properties are named neutrally, and the start and end lines sit in recover's policy and data.
```

Conditions on this reading (not a change of verdict):
- `recovered_rest_ends` must act only when the current project is recover, and leave any other holder's act alone.
- The winner floor 20 should be read from where it is already defined, not copied (P7).

# Design-fit review of the plan section "No rest on land that harms the body" (points 14 to 20, read at 107bb835e, 2026-12-27)

```
DESIGN-FIT TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES (points 14-20)
Identity: no new record or field
Lifecycle: none; computed on read
Consumers: A-BODY-LEAVES-LAND unchanged yes (condition 1); HAZARD-TOLERANCE unchanged yes (scales inside)
Coupling: none
Accepted coupling: none
Seams: none tied
Principles: P3, P5, P6, P7 met
Verdict: FIT
Reason: hazard_rate names land and body, not rest.
```

Conditions, each with its answer in the plan:
1. State the unit, health points per tick, and keep the float order. Taken, point 21.
2. An import of the world package from `rest_tile.py` breaks the layers contract; the review proposed a new baseline pair. Not taken: the function lives in a lower layer instead, point 21.
3. The hazard of remembered land is read from today's region: write the limit; decide on closed places and hostile holders. Taken, point 22. A closed building is not refused, because the body rests beside it and not in it.
4. A building tile can never be rested on, so the walk must be retargeted: test it. Taken, point 23.
5. The cost claim was wrong. Corrected, point 24.
6. Count sleep too. Taken, point 26.
7. One old test states the opposite rule. Taken, point 25.

Checked in code by the reviewer: the callers of `may_rest_at`, and that asleep and lodged bodies keep their place. Assumed: the counts, ENV-08 for every town, how often goals are scored again, the cost per tick.
