---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
phase: done
date: 2026-12-08
tags: []
---

# TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD

## Title
Bodies pursue the quests they hold

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 40; src 200-400; layers 3

## Request Summary
Quests are created but nobody ever pursues one. The goal-variety baseline (#1045 7505307378; 3 gate worlds, s42, 5000 ticks on main 64a9bd5e4) shows quests created vs ever current at 15/0, 17/0 and 8/0, and an ambition share of 0.6-1.3%.

Lane B's code read (inspected, a1b596a52; plan /mnt/data2/rpg-measure/three-view-kit/guild_quest_plan.md, sha 18a002b6) found three problems:
- No goal can make a quest record current, because route_live_record matches on GoalKind and the adventure candidate is ADVENTURE_ROUTE.
- Guild quests carry no objectives.
- A REWARDED quest's project stays ACTIVE.

The two defects (the typed kind, and COMPLETED on REWARDED) are fixed now, in TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT. Pursuit is new behaviour.

Owner placement: #1045 7505422615 (ask 7505350867). "Defects now, pursuit later": pursuit is designed for the post-M1 cognition milestone (ambition layer), not during M1.

## Scope
Build quest pursuit as rpg-designer's design sets it out: `.claude/handover/drafts/rpg-designer-quest-pursuit-design.md`, sha256 a374c283ddb8551f306f8650ba25554a6524b122c681ca0d7d1e12b04a1306c3, inspected on a1b596a52. In summary:
1. The guild offers only quests that can be pursued (no slime; explore targets snapped to a passable tile; templates in data).
2. Quest taking is gated on a kind trait, never a role.
3. quest_hold_max 1.
4. A new QUEST goal and scorer continues THAT quest record (same id). It weighs value to the next level, progress, urgency, believed risk and distance. It is 0 under an act-now need or threat. Quest records are exempt from SUSPENSION_TTL.
5. An objective per quest kind (EXPLORE reach; HUNT defeat, or the last seen place; GATHER a known open place, plus a harvest progress rule). No hand-in walk.
6. Abandon (ABANDONED with a typed ProjectEnd) after 2 days, 3 path failures, or when the target is extinct.

Added by rpg-planner, 2026-12-26 (owner #1093 8086210617; two pull requests):
- PR 1, quests that can be done and are paid. Read on b62a4b05f: quests carry no objectives, the slime cull can never be completed, and a dummy building id means no payer, so no coin is ever paid. The reward coin comes from a payer with a purse; no payer, no offer. Experience is one plain number in data, about a third of a level for a level 1 quest (owner, 2026-12-26: "use simple, soon, we will rework the leveling system"); today one survey pays 80 of the 100 points level 2 needs.
- PR 2, pursuit. The bid goes up to 40; its value is the larger of the experience as a share of the next level and the coin as a share of coin wanted. Taking an offer uses the same function and the guild's flat 25 goes away.

## Out of Scope
- The two defects (the typed kind, and COMPLETED on REWARDED): the guild-quest ticket above.
- Any balance tuning beyond the owner's Q1-Q3 answers.

## Acceptance Criteria
As in design §5-6:
- quests current > 0 AND completed > 0 on at least 2 of the 3 gate worlds;
- the hold-max and no-duplicate-record checks pass;
- the hunger and starvation guard rows show no rise;
- tests for each rule above.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1 (parent milestone)
- TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT (the defects)
- TCK-20261207-A-GOAL-VARIETY-BASELINE-ON-THE-THREE-GATE-WORLDS (the "before")
- TCK-20261123-A-BROKE-BODY-CAN-EARN-BY-TAKING-A-QUEST

## Related Docs
docs/mechanics/04_strategic_cognition.md; docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
- Baseline tables: #1045 7505307378.
- Designer draft, sha a374c283.
- Lane B plan, sha 18a002b6.

## Related Code Areas
src/systems/world_systems/quests.py, src/domains/adventure/generator.py, src/ai/goals/, src/ai/goals/live_record_route.py, src/core/strategic.py, certification/scenarios.py

## Assumptions / Open Questions
- Possible quest sources, kept from the generator that is being cut (rpg-designer, 2026-12-24): scarred regions and missing materials.
These are held for the cognition milestone and are NOT put to the owner now (owner 7505422615):
- Q1, quest XP against the levelling target: (a) recommended, XP in data at about 1/3 level per quest; (b) today's values; (c) gold only.
- Q2: which kind trait gates quest taking (recommended keeps_coin_and_trades).
- Q3: the values.

Pre-read to run when the ticket opens: a holder-by-kind and template table from the baseline runs (its own S9).

Not dispatched until M1 ends.

## Durable state, lifecycle and clocks
The quest project record: created, current, completed (REWARDED), abandoned (expiry 2 days, path failures, target extinct). It is exempt from SUSPENSION_TTL. Design §-rules 3, 4 and 6.

## Problem
Bodies hold quests they never pursue, so the ambition share stays near zero.

## Approach
rpg-designer's design (sha a374c283), built after M1 inside the cognition milestone.

## Revert Path
Revert the PR's commits; there is no off switch (#1093 8024911069).

## Implementation Notes
PR 1 (plan in stored_artifacts, approved at 40132849a): templates and numbers in the catalog, offer rules in `src/town/quest_offer.py`, the visited hall pays, an objective per offered quest. Old saves: a slime cull or an objective-less quest keeps its slot until PR 2.
Design-fit: not triggered, because no new durable field, no shared mechanism and no cross-domain seam.

Project kind types: `ProjectState.kind` is `ProjectKind | GoalKind | Literal["detour"]`.
- `intelligence.py` opens a detour as the plain string "detour", which no kind comparison by class matches: it is scored on the goal scale and printed as written. Kept, because making it a member would change its scale and its printed name.
- `events.py` used the plain string "exploration" and now uses `ProjectKind.EXPLORATION`. Nothing calls `interpret_scar_detection` in play; its score, trauma x 50, is on the wrong scale for whoever wires it up.

The free-place rule (#1438) asks `same_kind_record` whether a goal needs a new place. It is right for a quest: the quest goal bids only for a record the body already holds and that is live, and a held quest is its own record, so a quest goal never needs a new place. A SUSPENDED quest picked because a higher goal was left out contests the current project through the switch check and walks to its own place when it wins.

## Test Summary
Changed rows (old, new, why):
- tier 1 names: slime or woods -> survey only. Slime cull is removed (no such species).
- tier 3, level 15: a bounty or outpost -> nothing. No progress rule for either.
- reward scaling: level 100 XP and gold above level 1 -> survey at 8 against 1: gold 51 against 30, XP 33 both. XP is one number.
- duplicate suppression: level 1 -> level 6, the lowest band with two templates.
- scarcity favours gather -> scarcity draws no gather. Gather is not offered.
- slime has no target_kind -> no offered hunt lacks one.
- non-explore metadata empty at level 15 -> level 9 hunt names only the species.
- guild pipeline quest rows: a hero in an unowned world -> a human at a held hall with a treasury. A quest needs a coin keeper and a payer.
- guild need scorer world: gains a held region and a treasury, same assertions.
- feature flag propagation: the patched visit passes the hall id through.
- tuning literal rows: the frozen baseline was left as it was.

PR 2 changed rows (old, new, why):
- hunt objective DEFEAT_ENEMY naming the species -> REACH_LOCATION. The goal walks to the sighting; the fight is the engage goal's.
- guild quest record kind `ProjectKind.QUEST` -> `GoalKind.QUEST` ("quest_pursuit"). The kind is the goal that pursues it.
- join 26, flat visit 25 -> join 31, visit worth the best quest (base 25). `visit_utility` is removed; the catalog check is join above `quest_bid_base`.
- scene "a quest record that is not current moves nobody": removed. Pursuit makes it current.
- scene "walk staged, then paid": the body walks on its own, for human and elf, control with the pursuit bid off.

PR 2 plan rows and their tests (`tests/unit/quest/test_quest_pursuit.py`):
- another goal wins on the expiry tick and stays current: `test_a_goal_that_wins_on_the_deadline_tick_stays_current`.
- two held quests, the other left alone: `test_the_better_of_two_held_quests_is_bid_and_the_other_is_left_alone`.
- give-up of a closed way ends a current quest: the existing `DESTINATION_GIVEN_UP` rule for the current project; no new test.

Limits (design-fit notes not done here):
- `GoalScore.target_id` carries both record and place; a duty to a moving body or a multi-step plan needs a separate record id (not saved).
- The deadline is a guild setting, not on the record; promises need their own deadline. `TIME_SPENT` nearly duplicates `EXPIRED`.
- Two held quests may flip between each other; settle before `quest_hold_max` exceeds 1.
- `quest_gated` vetoes instead of competing; not a pattern for duties.
- A reward still unpayable at the quest deadline is never paid.

Guild join scenes (`tests/mechanic_scenarios/test_guild_join_through_kernel.py`, all but one `@slow`): two were red on a702cf33b (q909; first seen in q905), missed because q894 and q899 ran `-m "not slow"`.
- Old: a hero always joined before a quest visit, so the scenes ran it with an empty purse. New: a hero short of its coin reserve takes paid work first, then joins. Why: coin it is short of is part of a quest's worth, and a join pays none (2.306).
- `test_a_hero_joins_first_and_then_goes_on_visiting` and `test_a_hero_whose_hall_cannot_be_reached_still_visits`: the hero now carries its coin reserve; the claims are unchanged, and the walled scene is xfailed on its own claim again.
- New: `test_a_hero_with_no_coin_takes_paid_work_first_and_joins_later`. It asserts a paid quest is held before the hero turns to the join and that it joins later, not that the quest is finished first.
- q911 (bb0aa2b33, every guild and quest scene file, no marker filter): 45 passed, 1 xfailed.

## Files Changed
Pursuit: `src/ai/goals/quest_scorer.py`, `live_record_route.py`, `src/quests/quest_value.py`, `src/economy/coin_want.py`, `src/core/strategic.py`, `src/engine/pipeline_phases/quests.py`, `src/town/quest_offer.py`, `guild.py`, `data/content/strategy/guild_settings.yaml`, tests and docs.

## Completion Summary
A body takes a quest by its worth, walks to it, is paid, and drops it after its expiry. Watch: quests current, completed and expired; wrong if holders walk while starving, one quest shows as two records, or nobody pursues.
Known gap: the acceptance rows on the three gate worlds (quests current and completed above 0, no rise in hunger rows) were not measured; a behaviour PR runs no full world (#1093 8024911069).
Known gap: no separate "3 path failures" or "target extinct" abandonment; the approved plan uses expiry and the existing rejection backoff.
