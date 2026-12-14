---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE
phase: done
date: 2026-11-17
tags: []
---

# TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE

## Title
Recover sends a body to an inn at any distance

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Deeper issue 8. RecoverScorer's fallback destination is the town centre with no distance bound, so a wounded subject anywhere may be sent across the map. Related: TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT (the sentinel default) and TCK-20261029-HUNGER-SIDE-WAYS-HAVE-NO-DISTANCE-BOUND (the same shape for hunger).

Source: rpg-designer M1 items 2-6 rule text (main-checkout .claude/handover/drafts/rpg-designer-m1-items-2-6-rule-text.md, sha256 800027b5), section 'Deeper issues'. Filed by rpg-planner under owner ruling #715 6936893143 (deeper issues found in Phase 1 are filed now and fixed in Phase 3 unless they are hard errors).

## Scope
Widened and picked up 2026-12-13 (rpg-planner dispatch and ruling A), in the day/night PR. Route R2. Estimate: files 8; src under 50 lines; layers 1.

1. The recover goal uses the sleep goal's place rule through one shared helper (`_bed_is_a_way`, `src/ai/goals/scorers.py`): the nearest inn is a target only when it admits the subject (`admits_at`), is within `SLEEP_DEBT.bed_reach` and passes `way_in_range`; otherwise the subject rests where it stands (`rest_here`, its own tile). The town-centre fallback is gone.
2. A recover project resting where the body stands follows the body (`retarget_search_objective`), as the sleep project does.
No utility, factor or threshold changes; no kind, faction or day/night branch (SURV-06, divergence 2.103).

## Out of Scope
- The sentinel-default question (its own ticket).
- TownScorer and CombatRetreatScorer send every kind to the town centre (TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN).
- Recover never rests and never completes (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES).

## Acceptance Criteria
- A hurt body the inn refuses rests where it stands; one admitted within reach walks to it; one admitted but too far rests where it stands.
- Through the real kernel, a hurt body far from the inn stays home at night.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/mechanics/ (the chapter for this subsystem)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE/

## Related Code Areas
- as named in the Request Summary

## Assumptions / Open Questions
- The line numbers are on main bb26e4e5f, from the designer's reading; re-check them before acting.

## Durable state, lifecycle and clocks
No new persisted state type: the records are the existing tasks, projects and objectives (`rest_here` is a new objective target string, `REST_HERE_TARGET_ID`). Clocks: time of day from the world tick; the interruption check every 10 ticks, a hit the next tick; a sleep ends below a debt of 5 and a new one starts from 20.

## Implementation Notes
- **Cause, traced** (`orc_trace_v1`, crowded_frontier seed 42, 600 ticks, on the day/night head): orcs #34 and #38 are held at their stronghold on base by region_stabilization (100); at night it scores 20, recover (22 and 20.8, at stamina 0.44-0.47) wins and targets the one inn, in the human village 178 tiles away. Two other orcs walk there on base too (guild, then recover), so the fault is older than day/night.
- **What keeps them home is distance, not admission:** orcs, goblins, elves, dwarves, lizardfolk and humans all carry `keeps_coin_and_trades`, so the inn refuses them only for gold under 10 or no free bed.
- **Known effect, accepted by rpg-planner:** a hurt villager more than 30 tiles from the inn now stays where it is; read in stage 2 (human deaths and where they happen).
- **A rested wake ends the fatigue project** (rpg-planner 2026-12-13, same rest path; found by `orc_nap_v1` on stage 2's crowded head cells): with the rested debt 5 as both the line that ends a rest and the line a held fatigue project rests from, the strategic pass could miss the gap, and orc #35 (seed 45) rested 3 or 4 ticks every 10, 226 times. `_rested_sleep_ends_fatigue` (`pipeline_phases/actions.py`) completes the project on the tick the sleep ends rested; STRAT-371.
- Binding M1 rule: new species reads use species_of(), label reads use occupation_of(); never read `kind`.

- 2026-12-14 (close): Recover names an inn only when it admits the subject, is within bed reach and inside its range; otherwise the subject's own tile.

## Test Summary
check_v5 on 91f09c1e4: mypy 0; code health OK (2 new, 2 worse, report-only); import contracts 17 kept, 0 broken; 23 test files naming actions.py or touched: 228 passed, 1 xfail; access audit 78; architecture 273. check_v4 on 5c16f75fe: unit engine 2063, core 442, strategic 1122, tactical 124, ai 212, observability 1391 passed, scenarios 240, guards 549; four DuckDB / pattern-mining tests fail in the full chunk and pass alone on head and main.

## Files Changed
`src/ai/goals/scorers.py` (`RecoverScorer`), `src/ai/goals/live_record_route.py`, `src/engine/pipeline_phases/actions.py` (`_rested_sleep_ends_fatigue`), `src/engine/access_audit/declarations.py`; ch01, ch04, divergences 2.267 and 2.268, parity STRAT-370 and STRAT-371.

## Completion Summary
- Recover names an inn only when it admits the subject, is within bed reach and inside its range; otherwise the subject's own tile.
- Found while measuring it, and fixed here: a sleep that ended rested did not complete its fatigue project, so a body rested 3-4 ticks every 10 (one orc, 226 such rests). The tick a sleep ends rested now completes the current, active fatigue project (STRAT-371). On 91f09c1e4 (orc_nap_v3, seeds 44-46): rested sleeps under 20 ticks 0, sleep starts 10 ticks apart 0.
- Not covered: a suspended fatigue project (divergence 2.267 limit 9, TCK-20261213-A-SLEEPING-BODY-DOES-NOT-CHANGE-ITS-PROJECT). Recovering still never rests or completes (TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES).
