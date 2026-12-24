---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
phase: open
date: 2026-12-22
tags: [cognition, social]
---

# TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES

## Title
A body drawn to a guild joins it when the quest visit ties

## Status
BLOCKED

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 6; src 1-50; layers 1

## Request Summary
Fix the defect found by TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE. Child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. The design is ruled (rpg-designer, C, 2026-12-22). BLOCKED: the code waits for a landing window.

## Scope
rpg-designer ruled C (a utility changes) on 2026-12-22.
- `join_utility` 25 -> 26.0 in data/content/strategy/guild_settings.yaml.
- The visit's literal 25.0 moves from src into guild_settings.yaml beside it.
- A load check: join > visit, else the content fails to load with a clear message.
- No general tie rule.
- Text: the `GuildNeedScorer` docstring, the feature_flags.py comment, parity docs/parity_ledger/strategic_cognition.yaml (about line 3295) and the tests/unit/worldassembly/test_corpus_diversity.py comments that say the flag is OFF.

Confirmed on 2026-12-22 after the before-the-code reading (see Implementation Notes): C stands at 26 / 25, and this fix goes before the general ticket.
- A visit under way finishes first; the join comes after it. That is accepted, not a defect.
- "A hero whose hall cannot be reached still visits" moves to TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE. This PR carries it as a strict xfail that cites that ticket, plus a limits line in ch07.
- The kit reports, per body, the guild_join give-ups and the DESTINATION_GIVEN_UP project ends. Disclosed, not blocking.

Rejected:
- A (the join comes first on a tie) and B (the visit scores 0 until the body is a member): the order would still rest on a kind name, and only on an exact tie, which boredom can break by accident.

The PR for this change discloses that the join is now chosen first however far the hall is (230 tiles in frontier_marches), and that 26 also beats any goal scoring between 25 and 26. The change is behaviour and content: it needs a divergence entry, parity SOC-282, the ch07 limits line, and its tuning-literal rows go to rpg-planner-ubuntu.

## Out of Scope
Open points from the diagnosis, listed so they are not lost:
1. Whether a full run joins with the quest flag OFF (not measured).
2. Why some eligible bodies rarely compete (unit_selfmodel_pilot: 2 and 4 competitions in 1000 ticks; crowded_frontier body 33: 8 in 2000, all won by combat_engage).

Not a gap: generated_frontier_3_42, simq_scale_stress_seed42 and swamp_border_world do not list `hero_adventurers`, so their eligible bodies have no guild, which is correct by G7; frontier_marches has one eligible body 230 tiles from its hall.

## Acceptance Criteria
- The strict xfail in tests/mechanic_scenarios/test_guild_join_through_kernel.py is removed and the case passes with the flag ON.
- A full crowded_frontier run records a join, or this ticket states why not.
- The two stale texts are corrected: the `GuildNeedScorer` docstring (src/ai/goals/scorers.py) and the `ENABLE_GUILD_QUEST_GENERATION` comment (src/domains/optimization/feature_flags.py).
- With the quest flag ON, an eligible hero joins, then goes on visiting.
- A body in mid-visit joins after the visit ends (test).
- "A hero whose hall cannot be reached still visits" is a strict xfail citing TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE, and ch07 carries the limits line.
- The kit's report lists guild_join give-ups and DESTINATION_GIVEN_UP ends per body, and the PR body discloses them.
- A world without a guild is unchanged.
- The load check fails on join <= visit.
- Before the code, checked by reading and answered in this ticket: can a factor that applies to only one of the two (boredom, continuation, capacity) still put the visit above 26?
- The limits lines in ch07 section 7, divergence 2.280 and SOC-282 are updated.

## Related Tickets
- TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE (diagnosis, done)
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent)
- TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE (the unreachable hall)

## Related Docs
- docs/mechanics/07_social_political_dynamics.md
- docs/guidelines/intentional_divergences.md (2.280)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE/

## Related Code Areas
- src/ai/goals/guild_join_scorer.py, src/ai/goals/scorers.py
- src/core/strategic.py (GoalKind tie order), src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Answered 2026-12-22, yes: a one-sided factor can still put the visit above the join, and an unreachable hall starves visits (Implementation Notes). Ruled the same day: C stands, and the unreachable hall is the general ticket (Scope).
- This is a behaviour PR; it waits for a landing window.

## Durable state, lifecycle and clocks
No record is added; two utility values live in content.

## Problem
With `ENABLE_GUILD_QUEST_GENERATION` ON (the kernel's default) the quest visit and the join both score 25.0 (src/ai/goals/guild_join_scorer.py:32), and name order decides: `guild` sorts before `guild_join`. The visit won an exact tie with the join 35 times in crowded_frontier (bodies 31, 32) and 23 times in unit_selfmodel_pilot (bodies 15, 14).

## Approach
Raise the join above the visit in content and check the order at load. Waits for a landing window.

## Revert Path
Revert the fix commit and restore the strict xfail.

## Implementation Notes
### Can a one-sided factor still put the visit above the join at 26.0 against 25.0? (reading only, origin/main d4b3f3b4c, 2026-12-22)
**Yes, in the rules.** In shipped runs with the four PROD profiles, one case is routine: a visit already under way is not displaced by the join. No run or test was made for this answer. IS = src/systems/strategic_systems/intelligence.py, SM = src/ai/score_modifiers.py.

| Factor | file:line | Hits | Largest effect in points | Visit above join? |
|---|---|---|---|---|
| Continuation (retention margin of the current project) | project_switch_rules.py:49-51, 87; margin defaults src/core/strategic.py:742-743 | whichever of the two is current | +9.0 with the default profile (0.3 x 30) | **Yes.** A current visit counts as 34, so a join at 26 does not replace it. It lasts until the visit ends; with no current project the join wins the next decision. A join under way is protected the same way |
| Ten-tick lock of the current project | project_switch_rules.py:53-85; IS:1499 | whichever is current | no points; a challenger needs 80 of 100 while it holds | **Yes**, for up to 10 ticks, inside the case above |
| Committed intention | IS:144-148, 1297-1322; value IS:90 | visit only (`GUILD` is eligible, `GUILD_JOIN` is not) | visit competes at 50.0, so +25 | **Yes in the rule.** Not reached today: a text search of src found no code that creates a `CommittedIntention`; only a built or restored state could hold one |
| Boredom | SM:71-73; added IS:1058 and 1119; decays 0.05 a tick, src/engine/apply.py:227 | each kind has its own value, so one-sided | decision every 10 or 20 ticks: at most 0.075. Every 5 (PROD_STRESS): at most 0.2, only at the first decision after 20 rejected tries. Decision every tick: grows without a cap, 0.025 a tick, so 1 point after 40 ticks | **No** for PROD_SMALL, DEFAULT and LARGE. PROD_STRESS: only an exact tie, in deepest rest (see time of day), which the visit wins by name. **Yes** if decisions run every tick, which is `AuthoritativePipeline`'s default when no cadence is passed; the kernel passes the profile's |
| Capacity, in the scorer | src/ai/goals/scorers.py:382 | visit only | -25 (visit scores 0 when no slot is free) | No, it helps the join |
| Capacity, at the gate | IS:1506 | the winner; in practice the join | no points | No, but the join is **refused** while no slot is free, and an ongoing visit then goes on. The decision ends there, so no lower goal is tried |
| Blocker on the goal's target | SM:93-94; filed at blocker_lifecycle.py:172 | the goal whose target is that building | x0.1, so the join falls to 2.6 | **Yes in the rule.** Not reached with today's services: these blockers come from refused REST, EAT, SELL and REPAIR (building_services.py:36), and neither a guild hall nor a town hall offers one. A walking blocker names a tile, not a building id, so it never matches |
| Blocker on the goal's kind | SM:91-92 | either | up to x0 | No: no blocker writer read here uses `guild` or `guild_join` as its subject |
| Time of day | SM:54-58; activity_settings.yaml, `guild` and `guild_join` | both, same values | x0.2 at most | No, but it shrinks the lead from 1.0 to 0.2 points in deepest rest. The load check compares only the two utilities, so different values here could reverse the order |
| Personality, life stage, learning, routine and role boosts | personality.py:15-41, life_stage.py:62-79, learning.py:17-46, routine.py:103-128 | neither | 0 | No |
| Party leader's goal | src/systems/social_systems/party.py:64-79 | neither; adds a third candidate | 25 to 40 | Not the visit, but it can beat the join. Its kind is the objective kind (`reach_location`), so arriving completes neither a visit nor a join |
| Winner floor of 20 | IS:1328 | both, read before the time of day | none | No |

The join also scores 0, and the visit then wins, when the world has no guild, the occupation declares none, the body is already a member, or no hall stands. That is intended.

### Can a join that cannot reach its hall be chosen forever?
**Yes, by reading.** The criterion "the join does not starve visits" is not met by the value change alone.
- `GuildJoinScorer` (guild_join_scorer.py:19-32) reads no blocker, no navigation experience and no past failure. An unreachable hall still scores 26.0.
- A failed walk does not lower that score. Give-ups are stored as experiences of the place (blocker_lifecycle.py:383-403), which stop the walk target (IS:556) but not the goal.
- The project can end after 4 give-ups at the place (blocker_lifecycle.py:366-380) or 20 decisions in a row with only rejected intents (IS:1116). The next decision finds the join on top again and makes a new project with its count at zero.
- If the way is blocked by terrain only, the place is retried only when the body has moved more than 5 tiles (experience_due.py:29-30, 39). A body with nothing stronger to do stays where it is with the join project active, so even the 4 give-ups may never be reached.
- Meanwhile no new visit can start: 25 stays below 26. Any goal below 26 is shut out too, and below about 35 while the join is current. Hunger, sleep, danger and a resolve_blocker goal (80) still get through, but the join comes back after them.
- The reverse exists today: with the tie, an unreachable town hall would keep the join from starting.
- A join that reaches its hall completes. `_hall_reached` (guild_join.py:100) also needs the hall listed in the guild's `building_ids`; the world compiler lists every hall it places, and no other writer was found.

Not checked: how often a hall is unreachable in the shipped worlds, and the movement code that files a give-up.

No design change is proposed. The answer is yes, so the ruled values go back to rpg-designer through rpg-planner. (Answered 2026-12-22: C stands, see Scope.)

### Can the shipped halls be reached? (static check, rpg-planner-ubuntu, main d4b3f3b4c, 2026-12-22)
Yes, all of them. 24 worlds, seeds 42 to 46, no kernel run. 10 worlds have a guild and eligible bodies.
- Connected (4-neighbour flood fill over the engine's static obstruction rule, to a tile within 1 of the building): 155 of 155 body and guild hall pairs, and 155 of 155 body and town hall pairs. No open tile of these worlds is cut off from its hall.
- Walked by the real `MovementSystem.resolve_move` with the body alone in the world: all 310 arrive, with no give-up. The longest is 362 ticks, in frontier_marches, where one eligible body starts about 230 tiles from its hall.
- Not covered: other bodies in the way, and walls or buildings that appear during a run.

## Test Summary

## Files Changed

## Completion Summary
