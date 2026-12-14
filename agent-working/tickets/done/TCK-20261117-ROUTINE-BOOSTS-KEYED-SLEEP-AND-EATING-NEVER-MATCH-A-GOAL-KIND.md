---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND
phase: done
date: 2026-11-17
tags: []
---

# TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND

## Title
The routine boosts keyed "sleep" and "eating" never match a GoalKind value, so they are dead

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Deeper issue 3. The routine boosts in src/systems/world_systems/routine.py are keyed by the strings "sleep" and "eating", which never equal a GoalKind value, so the boosts never apply.

Source: rpg-designer M1 items 2-6 rule text (main-checkout .claude/handover/drafts/rpg-designer-m1-items-2-6-rule-text.md, sha256 800027b5), section 'Deeper issues'. Filed by rpg-planner under owner ruling #715 6936893143 (deeper issues found in Phase 1 are filed now and fixed in Phase 3 unless they are hard errors).

## Scope
1. Confirm read-only (GoalKind values vs the keys).
2. Rule, through the designer: remove the dead boosts, or key them to the real GoalKinds (a behaviour change).

## Out of Scope
- Retuning the routine.

## Acceptance Criteria
- A test pins the decision: no unmatched key exists, or the boost applies to its GoalKind.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/mechanics/ (the chapter for this subsystem)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND/

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- The line numbers are on main bb26e4e5f, from the designer's reading; re-check them before acting.

## Durable state, lifecycle and clocks
No new persisted state type: the records are the existing tasks, projects and objectives (`rest_here` is a new objective target string, `REST_HERE_TARGET_ID`). Clocks: time of day from the world tick; the interruption check every 10 ticks, a hit the next tick; a sleep ends below a debt of 5 and a new one starts from 20.

## Implementation Notes
- Phase 3.
- 2026-12-12: the designer's day/night change list rules "remove". Confirmed by reading: "sleep" and "eating" are neither GoalKind nor ProjectKind values. The third boost, "exploration", is NOT dead: it is `ProjectKind.EXPLORATION` and reaches young bodies through `apply_role_based_biasing` (called from `src/systems/strategic_systems/intelligence.py`); only the GoalKind caller never matches it, so it stays.
- Binding M1 rule: new species reads use species_of(), label reads use occupation_of(); never read `kind`.

- 2026-12-14 (close): The "sleep" and "eating" boosts, which no goal or project kind could receive, are removed. The exploration boost is live through ProjectKind and stays.

## Test Summary
check_v5 on 91f09c1e4: mypy 0; code health OK (2 new, 2 worse, report-only); import contracts 17 kept, 0 broken; 23 test files naming actions.py or touched: 228 passed, 1 xfail; access audit 78; architecture 273. check_v4 on 5c16f75fe: unit engine 2063, core 442, strategic 1122, tactical 124, ai 212, observability 1391 passed, scenarios 240, guards 549; four DuckDB / pattern-mining tests fail in the full chunk and pass alone on head and main.

## Files Changed
`src/systems/world_systems/routine.py`; `tests/unit/core/test_biological_needs.py`.

## Completion Summary
- The "sleep" and "eating" boosts, which no goal or project kind could receive, are removed. The exploration boost is live through ProjectKind and stays.
