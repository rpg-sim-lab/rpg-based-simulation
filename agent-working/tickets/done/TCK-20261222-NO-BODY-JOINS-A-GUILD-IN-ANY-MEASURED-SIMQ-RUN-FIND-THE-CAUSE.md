---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE
phase: done
date: 2026-12-22
tags: [cognition, social]
---

# TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE

## Title
No body joins a guild in any measured SimQ run: find the cause

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 5; src 0; layers 1

## Request Summary
Child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. #1206 (stage 8b) shipped the join lifecycle, but its 137 SimQ treatment cells record no join. rpg-planner ruled on 2026-12-22 that unexplained zero joins do not meet item 8, and that this diagnosis starts now as part of item 8.

## Scope
Diagnosis only.
1. Cross-check the zero: read the open and closed members of `state.guilds` in a final state (cells on hand, or one short rerun). An empty `guild_updates` list alone could be a capture fault.
2. A focused scenario through the real kernel: one body with occupation hero, needs met, no threat, a hall within walking distance. Does it take a guild_join project, walk there and get a record? Control: the same body with no hall.
3. Per world: eligible bodies (occupation with `guild_affinity`) and the hall's walking distance. For one eligible body in crowded_frontier, the scored goals on each brain tick: how often GUILD_JOIN is above 0, what beats it, and by how much.
4. Name the cause: tie order, utility, wake or cadence, no route, or eligibility.

## Out of Scope
- Any src/ or data/ change, including raising `join_utility` to make a count appear.
- The fix. The cause goes to rpg-planner first; how much a body should want to join is rpg-designer's question.
- GuildNeedScorer, GuildVisitPhase and the quest flag.

## Acceptance Criteria
- The zero is confirmed or refuted from `state.guilds`, not only from the update stream.
- The kernel scenario and its control are committed as tests, and state truthfully whether the join happens. If it does not, the test records the defect under the repo's existing pattern for a known defect, citing this ticket; it is not written to pass.
- A table per world of eligible bodies and hall distance, and the crowded_frontier goal scores.
- One named cause with its evidence, or an explicit statement of what remains open.
- If a defect is confirmed, a limits line citing this ticket in the affected doc.

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent; does not close until this is answered)
- TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH (8b, merged in #1206)
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (related)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md §3 point 5
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/ai/goals/guild_join_scorer.py, src/ai/goals/scorers.py (GuildNeedScorer)
- src/engine/pipeline_phases/guild_join.py, src/engine/pipeline.py
- src/content/guild_affinity.py, data/content/strategy/guild_settings.yaml, data/content/social/roles.yaml
- src/core/strategic.py (GoalKind tie order)

## Assumptions / Open Questions
- Leads, not findings: GUILD_JOIN has a flat utility of 25.0 that hunger, rest and danger outscore by design; it loses an exact tie to GUILD; eligible bodies may not wake or may have no route.
- rpg-planner read, not measured, at a166462ad: crowded_frontier, urban_political and hero_guild_routing each resolve a hall and three hero bodies. frontier_living_world has no hall, so zero is correct there.

## Durable state, lifecycle and clocks
None added. Reads `AuthoritativeState.guilds`.

## Problem
A membership record exists, but nobody has been shown to join in a full run, so the ticket's own mechanic is unproven in play. The join want (src/ai/goals/guild_join_scorer.py:32) ties with the quest visit and loses the tie.

## Approach
Prove the route in a focused kernel scenario first, then read why full runs differ.

## Revert Path
Tests and docs only; revert the commit.

## Implementation Notes
Evidence at filing (rpg-planner-ubuntu, 2026-12-22): all 137 cells in `/data/vboxuser/8b-treat/out/cells/*/runs.tar.gz`, about 85,800 ticks. `guild_updates` is empty on every tick, no `joined_tick` appears, and `guild_join` appears about once per tick as the phase counter `run_guild_join`. Control: in two cells checked, other projects are recorded, including the flagged `guild` visit in hero_guild_routing. The 5000-tick floor records do not hold joins, so longer runs are unknown.

Reading pass (rpg-implementer-ubuntu, 2026-12-22; no runs):
- Records (137 8b treatment cells, 85,800 ticks, streamed): no tick with a non-empty guild_updates, no guild_join project in any strategic update. `state.guilds` is not in the records (end_state.json holds hashes), so step 1's cross-check needs a run.
- HERO-role bodies (a proxy for eligibility; mage, hunter and shaman also declare guild_affinity) hold many `guild` visit projects: urban_political 451. Almost all score 5.0 (25 x the 0.2 rest factor).
- Read, not measured: GUILD_JOIN and GUILD both score 25.0 with the same time factor; `_rank_tier5_candidates` breaks the tie by kind and "guild" sorts first; only the first eligible candidate is tried. The kernel turns ENABLE_GUILD_QUEST_GENERATION on by default. GUILD is 0 while GUILD_JOIN is not only when project capacity is full, and then admission refuses the join.
- Corrected by the runs: the reading pass said the HERO bodies of unit_selfmodel_pilot hold neither project. They do hold `guild` visits (run 4), so the tie covers them too. lifecycle_full_coverage_world and the two selfmodel probes were not traced.
- Written, unrun: tests/mechanic_scenarios/test_guild_join_through_kernel.py; probe at /data/vboxuser/guild-join-probe/probe.py (not in the repo).

### Runs (2026-12-22, seed 42; head 4c71f3349; probe and outputs in /data/vboxuser/guild-join-probe/, not in the repo)
**Cause (confirmed by rpg-planner-ubuntu):** with `ENABLE_GUILD_QUEST_GENERATION` ON, the kernel's default, `GUILD` and `GUILD_JOIN` score the same and `guild` sorts first.
- The visit won an exact tie with the join 35 times in crowded_frontier (bodies 31, 32; 2000 ticks) and 23 times in unit_selfmodel_pilot (bodies 15, 14; 1000 ticks). The tie alone costs joins.
- In every competition where both were above 0 they were equal (86 of 86 and 30 of 30).
- When the visit scores 0 and the join does not, the join is refused for project capacity or outranked: crowded_frontier 107 rows (68 resolve_blocker with no capacity, 18 hunger continued, 8 hunger with no capacity, 7 town_return, 6 resolve_blocker continued). In unit_selfmodel_pilot the one competition the join ranked to win (tick 865, body 15) had capacity 3 of 3.
- The zero is confirmed from `state.guilds`: no membership, open or closed, at the end of both long runs. The state of the 137 8b cells was not checked.
- Scenario: flag OFF joins, the no-hall control takes no join, flag ON never holds a join project (now a strict xfail).

**What 8b proved:** its acceptance criterion and tests set the quest flag OFF only, while full runs have it ON.

**Stale texts for the fix (src, not edited here):** the `GuildNeedScorer` docstring (src/ai/goals/scorers.py) and the `ENABLE_GUILD_QUEST_GENERATION` comment (src/domains/optimization/feature_flags.py) say the default does not reach a run; the kernel merges it. docs/guides/feature_flags.md had four rows saying OFF for flags the registry sets ON and no row for seven flags; fixed here.

**Halls:** generated_frontier_3_42, simq_scale_stress_seed42 and swamp_border_world do not list `hero_adventurers`, so their eligible bodies have no guild, which is correct by G7; frontier_marches has one eligible body 230 tiles from its hall.

**Open:** (1) whether a full run joins with the flag OFF (not measured); (2) why some eligible bodies rarely compete (unit_selfmodel_pilot 2 and 4 competitions in 1000 ticks; crowded_frontier body 33, 8 in 2000, all won by combat_engage).

## Test Summary
- `tests/mechanic_scenarios/test_guild_join_through_kernel.py`: 2 passed, 1 failed (flag ON) before the strict xfail was added. Rerun at c604b06ae with the strict xfail: 2 passed, 1 xfailed, 7.15 s.

## Files Changed
- tests/mechanic_scenarios/test_guild_join_through_kernel.py (new)
- docs/mechanics/07_social_political_dynamics.md, docs/guidelines/intentional_divergences.md (2.280), docs/parity_ledger/social_narrative.yaml (SOC-282), docs/guides/feature_flags.md (every row now matches the registry)

## Completion Summary
Known gap: whether a full run joins with the quest flag OFF is not measured.
Known gap: why some eligible bodies rarely compete is open.
Halls: generated_frontier_3_42, simq_scale_stress_seed42 and swamp_border_world do not list `hero_adventurers`, so their eligible bodies have no guild, which is correct by G7; frontier_marches has one eligible body 230 tiles from its hall.

Cause found and confirmed: with the quest flag ON (the kernel default) the quest visit and the join both want 25.0, an exact tie broken by name order (`guild` before `guild_join`). No behaviour changed. One strict xfail test (the flag-ON case of tests/mechanic_scenarios/test_guild_join_through_kernel.py) holds the expected behaviour. Limits are recorded in the docs.

The fix waits for rpg-planner's ruling: (A) the join comes first on a tie, (B) the visit scores 0 until the body is a member, or (C) a utility changes. The fix is TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES (todos/, blocked on that ruling); the xfail cites it. After the c604b06ae rerun only the xfail reason string changed. Push and PR: decided by rpg-planner-ubuntu under the owner rule #1045 7580614369.
