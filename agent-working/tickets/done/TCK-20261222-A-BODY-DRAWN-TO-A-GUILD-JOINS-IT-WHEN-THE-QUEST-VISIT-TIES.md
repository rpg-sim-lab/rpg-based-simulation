---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES
phase: done
date: 2026-12-22
tags: [cognition, social]
---

# TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES

## Title
A body drawn to a guild joins it when the quest visit ties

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
files 6; src 1-50; layers 1

## Request Summary
Fix the defect found by TCK-20261222-NO-BODY-JOINS-A-GUILD-IN-ANY-MEASURED-SIMQ-RUN-FIND-THE-CAUSE. Child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. The design is ruled (rpg-designer, C, 2026-12-22). The code is built on a local branch (rpg-planner-ubuntu, 2026-12-22: the landing window governs offering it for merge, not building it).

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
- TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT (lands first)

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
- This is a behaviour PR; it waits for a landing window before it is offered for merge.

## Durable state, lifecycle and clocks
No record is added; two utility values live in content.

## Problem
With `ENABLE_GUILD_QUEST_GENERATION` ON (the kernel's default) the quest visit and the join both score 25.0 (src/ai/goals/guild_join_scorer.py:32), and name order decides: `guild` sorts before `guild_join`. The visit won an exact tie with the join 35 times in crowded_frontier (bodies 31, 32) and 23 times in unit_selfmodel_pilot (bodies 15, 14).

## Approach
The join scores 26 and the visit 25, both in `guild_settings.yaml`. A catalog whose join is not above its visit is refused when it is installed. There is no general tie rule. Text and docs that said otherwise are corrected.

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

### Built 2026-12-22 (code only; nothing run yet)
- Both values are in guild_settings.yaml (join 26, visit 25). `GuildNeedScorer` reads `guild_settings().visit_utility`: the same warmed-catalog lookup the join scorer uses, no file read at tick time, and no import cycle (import contracts 17 kept, 0 broken).
- The load check is in the `guild_settings` accessor and runs when a catalog is installed (`configure_behavior_consumers`, called by the kernel's content warmup), like the engagement hold. It is not in the schema: a kernel loads its catalog without strict mode, which drops a refused record and keeps only the reason in the load report, so the run would fail later with a message that does not say why. `CatalogRepository.load_all(strict=True)` alone does not run this check.
- The unreachable-hall scene blocks the eight tiles around the hall. A setup failure there raises `SetupError`, which the strict xfail does not accept, so the xfail cannot pass on a broken scene.
- The mid-visit scene removes the guild until a visit is under way, then puts it back.
- Tuning-literal scan: no row added or removed against d811055f6. The old 25.0 was a call argument, which the scan does not see by design.
- Also updated on rpg-planner-ubuntu's word (2026-12-22): the guild_settings row of src/content/matrix.py and docs/mechanics/content_usage_matrix.md, the guild-visit section of docs/simulation/quest_contract.md, and a dated line in D-10 of docs/plans/deferred_tuning_decisions_register.md. `test_the_shipped_values_equal_the_constants_they_replaced` is now `test_the_shipped_values`.
- The load check in the accessor, not the schema, is confirmed by rpg-planner-ubuntu.
- 2.NN is a placeholder in the divergence entry, 2.280, ch07 section 7, SOC-282 and STRAT-248: replace all five at merge.

### Review notes (independent src review of b26e82664, triaged by rpg-planner-ubuntu, 2026-12-23)
The core change is sound: 26 over 25 settles the tie.
1. Fixed: a refused catalog stayed installed, because `configure_behavior_consumers` and `_auto_init` set `_catalog` before the checks. Both now check first, then set the three globals; `_auto_init` loads the default catalog and calls `configure_behavior_consumers`. Three tests in tests/unit/content/test_guild_settings.py. The texts now say what is true: the refusal comes when a catalog is installed, and a kernel logs it and does not stop.
2. Fixed: the `GuildNeedScorer` docstring says a running visit is finished first, and a pending committed GUILD intention also goes first.
3. Fixed: guild_settings.yaml says a mild need under 26 waits. No value changed.
4. Follow-up: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING (filed by the planner). Consequence of 1 until then, by reading: after a refusal at warmup the kernel goes on with the catalog installed before it in the same process, while the faction semantics service already holds the refused one; with none installed, the first read tries to load the default catalog again.
5. Follow-up: TCK-20261223-A-BODY-WITH-NO-ROOM-FOR-A-PROJECT-DOES-NOT-CHOOSE-THE-GUILD-JOIN (filed by the planner; older than this fix). The kit reports how often guild_join wins and the capacity gate returns nothing, if that costs no extra run.
6. Known, for the PR body in plain words: before this fix a hero whose hall cannot be reached still visited; now it does not (TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE).
7. For the PR body: goals between 25 and 26 now lose to the join. Measured in lifecycle_full_coverage_world (seed 42, 200 ticks): body 24, a hero, at tick 17 takes the join over a route to form a party (25.16), and body 23, a hero, at tick 18 over a harvesting route (25.31). They join at ticks 66 and 47 and go back to routes; neither had a visit in the 200 ticks. More events change after that (combat_initiated 4 to 0, one goblin alive instead of dead): one seed and 200 ticks, no balance claim. In general an adventure route with raw 0.600 to 0.624 is in the band. By arithmetic from the code, not measured: a party member whose trust in the leader is under about 0.067, who now goes to join instead of following.

### SimQ cells that moved: traces, 2026-12-24 (rpg-implementer-ubuntu, on rpg-planner-ubuntu's rulings)
SimQ head run 51371949153 against base run 51375724299 (282d72a37): 891 cells, 182 rows differ, 61 fail the pillar compare, all in worlds with a guild hall. No key moved in a world without one. Not every cell is explained yet; see Open below.
Traced pairs: base 282d72a37 against head a8961edb6, per tick, read only. Every 200 and 500 tick arm equals the GitHub rows on all 11 pillars; the 1,000-tick pair has no GitHub row, and its first 200 ticks equal the 200-tick arms. Readers and tables: branch evidence/guild-join-c-trace-kit.

**Missed goal turns are a defect of main, not of this change.** With 10 places in the goal queue and the urgent tiers full, the background sweep serves one body (TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT).

| World, seed, ticks | Due turns cut by the queue, base / head | Other cause |
|---|---|---|
| lifecycle_full_coverage_world, 42, 200 | 138 / 157 | none |
| urban_political, 123, 500 | 85 / 73 | none |
| lifecycle_full_coverage_world, 42, 200, with the queue fix (c25326c88) on both arms | 37 / 39 | none |

Normal early returns of the goal pass and dead bodies are not counted as cut. With the fix no body is cut more than N - 1 turns in a row (N = living bodies with the same due tick; only N = 2 and 3 occur in that world).

**lifecycle_full_coverage_world, 42.** Heroes 24 and 23 join at tick 17 and 18 in a quiet hour (hp 100, hunger 0.9). The fight missing on head at 200 ticks (worker 7 against goblin 15) is delayed, not lost: 15 misses its goal turn at tick 126 on head; at 1,000 ticks it dies on both arms (tick 176 / 348). Combat kills at 1,000 ticks 6 / 5, deaths 7 / 6. With the queue fix on both arms the COMBAT gap falls from 7 / 0 events to 7 / 5.

**urban_political, 123, 500 ticks.** Heroes 24 and 23 choose the join at tick 57 and 138 (hp 100, hunger 2.8 and 6.9), are members by 64 and 155, and are alive at the end. They go on choosing the visit goal: 40 and 100 ticks on it over the run (103 and 120 on base). Visits completed at the building were not recorded in this trace.
- The missing COGNITION event is `decision_divergence_detected`: body 13 writes it at tick 208 on base and is dead since 194 on head.
- Deaths rise from 4 to 8, all in combat. Head loses two workers, the blacksmith and two merchants; base loses none of them. Scout 17, a bandit, dies at 199 on base, ringed by town bodies. On head it lives and makes four of those five kills. That the join is why 17 turned another way at tick 106 is not shown. Bandits kill workers and merchants on main too (run 51291042786), so the pair is not new.
- At the five deaths nobody held a join goal. A member held a visit goal at two of them, 9 or more tiles away.

**unit_selfmodel_pilot, 42, 200 ticks, head only (limit).** The three heroes score the join 25 times and never choose it. It scores 5.2; an adventure route wins the quiet turns with 8.2 to 12.1, and later resolve_blocker, recover or harvesting wins. One profile, one seed, 200 ticks. It fits the hall worlds that did not move, which are the ones with ENABLE_SELF_MODEL_COGNITION on.

**Early long run, 2026-12-24: deaths are not clearly up.** Run 51402597749 (this change plus the queue fix, b1750f2ce) against 51399336349 (the queue fix alone, c25326c88): 3 worlds, seeds 42-49, 7,200 ticks. The rules and the reader were fixed before either was opened. Combat deaths (cause COMBAT or DEFEAT) of bodies by their role at the start; a later change of occupation is not seen.

| World and count | Difference per seed, 42 to 49 | Total | Mean, sd | Smallest mean rise the test could catch |
|---|---|---|---|---|
| urban_political, workers, blacksmith, merchants | -5, 0, -13, +12, +11, +1, 0, +2 | 56 to 64 (+14%) | +1.00, 8.07 | 6.85 |
| urban_political, the same without merchants | -3, 0, -5, +6, +6, +1, 0, +2 | 22 to 29 (+32%) | +0.88, 3.87 | 3.28 |
| crowded_frontier, workers, blacksmith, merchants | -6, +5, 0, +2, -5, +1, -4, 0 | 74 to 67 (-9%) | -0.88, 3.80 | 3.22 |
| crowded_frontier, the same without merchants | -6, +5, 0, +2, -5, +1, -4, 0 | 57 to 50 (-12%) | -0.88, 3.80 | 3.22 |

The last column is 2.4 x sd / sqrt 8; with 7 of 8 seeds up, a total rise of 25% would have been enough. So a rise of a few deaths per seed in urban_political is not shown and cannot be excluded. All deaths: urban_political 118 and 118, crowded_frontier 266 and 249. frontier_living_world has no hall town: records equal 8 of 8. No new people-on-people killing pair, nobody ate a person, no hard-law break. This run counts as the final long run only if src, data and config of the final head equal b1750f2ce; otherwise one new run, same reader and rules.

Open:
- Two stop rules that those records cannot answer, left to the final kit cells: a body that keeps choosing a join and never arrives; visits falling to zero in a world that had them.
- FACTION in simq_routing_test 456, 500 ticks (3 to 1 events): not explained.
- The queue fix lands first. Then main is merged here, and SimQ base and head, the long run, the kit cells and the slow tests are taken again. The PR accounts for every cell still moved.

## Test Summary
Result: final head d8eb2f1bc, no red outside the known list in units, architecture, slow scenarios, corpus diversity and behavioral_5k; mypy gate, code health and import contracts exit 0.
Known gap: a small cost of joining is not excluded. behavioral_5k (seed 42) loses 28 bodies against 10; 8 other seeds show no general rise.
The 8 seeds (43 to 50, 1500 ticks, rule fixed before the runs): deaths outside bandit_company 114 on base, 97 on head, mean -2.1 per seed, 4 of 8 up; +16 in seed 42 lies outside all eight. In seed 42 hero 24 joins, waits at the guild hall on the bandit scouts' way, walks out to fight three of them and dies at tick 206; the scouts live on. No broken rule seen, but joining starts it. Tables: evidence/behavioral_5k_deaths.txt and behavioral_5k_seeds_43_to_50.txt.

Final head d8eb2f1bc, 2026-12-24, this host, synced .venv.
- src differs from the measured head b1750f2ce in docstrings only (tree proof), and a 200-tick run of crowded_frontier 42 gives equal hashes on every tick.
- Slow mechanic scenarios: 9 passed, 1 xfailed. Corpus diversity: 7 passed, 4 failed, all on the known-red list. mypy gate, code health and import contracts (17 kept): exit 0.
- behavioral_5k, a known red on both arms: average alive 21.32 on base, 7.38 on head (urban_political 42, 5000 ticks). The same average over the 8 long-run seeds does not fall: 17.24 -> 17.07 (4 down, 3 up, 1 equal).

- behavioral_5k traced once per arm, criteria fixed by rpg-planner-ubuntu before the runs: none holds. Deaths 10 on base, 28 on head, all in combat; bandit_company scouts kill 6 and 26. On base the town kills all four scouts by tick 421; on head three live on. The three guild members die fighting scouts (ticks 206, 372, 468); on base those heroes live. The 8 further seeds show no general rise (see Known gap). The full table is in the PR body.

GitHub, b26e82664, test.yml run 51241976223: every job green except two tests of tests/unit/observability/test_event_extractor_characterization.py [lifecycle_full_coverage_world], which compare with the recorded event rows that PR #1240 removes. No fixture was regenerated.

This host, 77ec4d010, 2026-12-23, on rpg-planner-ubuntu's go:
- tests/unit/content/test_guild_settings.py: 13 passed.
- tests/mechanic_scenarios/test_guild_join_through_kernel.py: 6 passed, 1 xfailed (the unreachable hall, strict).
- Event diff of the failing world (seed 42, 200 ticks), base d4b3f3b4c against 77ec4d010, by a throwaway script that is not in the repo. The base equals the recorded rows. The first change is body 24, a hero, at tick 17: it takes guild_join where it took an adventure route to form a party (raw 0.6038). Body 23 follows at tick 18: guild_join where it took a harvesting route (raw 0.6074). Both join (ticks 47 and 66); the base has no join. Neither replaced a quest visit: these are routes in the band between 25 and 26 (Review notes, item 7). The head gives the same rows at two hash seeds.

Ruling, rpg-planner-ubuntu, 2026-12-23: the two reds are class (a), the disclosed effect of 26, not a visit tie; the PR says so. No fixture is regenerated: #1240 removes it.

The remaining slow tests of planned steps 1 and 4 (same src, data and tests as 77ec4d010, 2026-12-23): 8 passed, 0 failed, in 5 files: test_scenario_checkpointer.py 3, test_restored_body_senses.py 1, test_entity_death_authority_boundary.py 1, test_region_lead_is_walked_and_searched_through_kernel.py 2, test_health_never_exceeds_max_hp.py 1. An early signal: the head after the merge of main gets its own run.

Not run at that time: the grade regression, the behaviour kit, and a full crowded_frontier run (for the first see the 2026-12-24 traces).

Run data: 2805 run_* folders of this seat's own sessions (2026-11-19 to 2026-12-23) removed from this worktree's data/runs by id under S12 (#1045 7412804725), 1321 MB. Id list: /data/vboxuser/rpg-ubuntu-2-run-cleanup-20261223/run_ids.txt, sha256 4e71c42d9b4412206bb446fa4fa5e8fd8ea740385d831ff5c22f71ace81f6488.

After the merge of main 282d72a37 (8d), rpg-implementer-ubuntu, 2026-12-23, this host:
- The entry is divergence 2.287. #1240's removal of kernel_runs.jsonl is on main; test_event_extractor_characterization.py: 13 passed, no row regenerated.
- test_guild_settings.py, test_guild_join_through_kernel.py, test_guild_need_scorer.py and the snapshot freshness test: 75 passed, 1 xfailed (the unreachable hall).
- Import contracts 17 kept, 0 broken; code-health exit 0.
- 8d (heroes are town_council): no difference found by reading. The join scorer, join phase, affinity, guild state and its apply read no faction.
- No src, data or config line was edited by hand in the merge.

Kit smoke, 2026-12-24, this host: crowded_frontier 42, 200 ticks, spied and plain twin equal on base and head, 0 spy errors.
Correction, same day: that smoke did not show that the join spy works. Its per-body rows were empty on both arms (the probe calls `on_end` for reader spies only, and this spy is a patch spy). The spy is repaired for the final cells, also records how long each join goal is held, and its smoke must show body rows. No result was taken from the empty rows.

Repaired kit (`guild-join-c-final`), smoke PASSED 2026-12-24 on this host, base 16a5ac86d, head f2ae46a89, 200 ticks: crowded_frontier 42 and urban_political 123, twins equal on both arms, 0 spy errors, 3 body rows per cell. On urban_political all 200 state hashes equal the trace above on both arms, and the joins, goal ticks and hall distances of heroes 23 and 24 agree with it. The spy and the readers are frozen from here; sha256:

| File | sha256 |
|---|---|
| guild_join_counts.py | fb55a2c2a76936455ce23541d3ced5f27455fe51d87a2716d10572f1f9b4f355 |
| stop_rules.py | 872262f57d178bfc18a8d643aec1de43cf9e78f3dd351853721223770ecd8805 |
| smoke_read.py | 828281c1c61b583d702a1ac87de35c61f172b30a66b4791e252876e981eec90e |
| run.sh | 9756586a23e097acec02ae66c6affaa4f90cd477ece0ac91cc9886d693824bf1 |
| check_long.sh | 1d7b7067d7244c6911f3397b34056a9865031e5328172e166833d47500a8c6f3 |
| tools/rpg_measure/behaviour_probes/cell_probe.py | 46bef5aae3d038d2cb35d42f64737b1c399b0f3b71232e8b04703911ef658ad4 |

Rule 2 (visits at zero) counts visits completed at the building. It stops only at 0 visits in 1,000 or more living ticks of the members where the rate of the base arm gives 3 or more; the pooled test over the hall cells is binding.

Final evidence, 2026-12-24. Base c25326c88 (main with the due-goal-pass fix), head b1750f2ce (the same plus this change); equal in src, data and config to main 44fa51f77 and guild head d1fe76f82.
- Kit cells, crowded_frontier and frontier_marches seed 42, 7200 ticks: no stop. All 5 join goals completed after 18 or 19 ticks, no give-up. Visits (binding, pooled): 50.75 expected, 63 seen. All bodies: 76 -> 104 and 62 -> 91 visits.
- SimQ nightly 51496350185 against 51399343220: 37 of 891 cells leave the tolerance, all in worlds with a guild hall. Confirm runs 51499387606, 51499391975, 51499397124 (9 keys, 8 seeds each): two moves stay, SOCIAL hero_guild_routing 42 1000t (15.41 -> 19.26) and NARRATIVE urban_political 123 1000t (0.911 -> 1.121).
- Traces (seen in these seeds, not the cause of the medians). SOCIAL, seeds 43 and 42: cooperation decisions written every tick by members and non-members alike (TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK); repeat contracts are only part (the fixed pair test was not met: distinct pairs +130% and +92%). NARRATIVE, seed 126: 1.20 of the 1.31 move is the score's divisor; the summed deltas rise 11%.
- Body 31 completes no visit as a member (340 and 140 visit-goal ticks; base 7 and 4 visits). The town hall's 4 tiles are taken, or the free one is round the corner. Non-members, and bodies on base, are stopped the same way. Not shown: why it got a tile on base and not on head, and the last 20 of the 340 ticks, which come after the 600 traced.
- Deaths of the members in frontier_marches on head: 31 at 698 and 32 at 801 by bandit 17, 33 at 1007 by orc 43 (base 734, 5076, 1592; killers not recorded). One seed, no finding.
- Early long run 51402597749 against 51399336349, 8 seeds: town deaths not clearly up (urban_political 56 -> 64, crowded_frontier 74 -> 67); a rise of a few deaths per seed is not excluded.
- Filed: TCK-20261224-A-PILLARS-SCORE-HANGS-ON-THE-TICK-OF-ITS-LAST-EVENT-AND-SOLO-IS-LABELLED-COOPERATION. Notes added to TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE and TCK-20261117-A-BLOCKED-WALKER-HAS-NO-MEMORY-OF-ITS-DETOUR-HEADING.

Independent review (#1093 7607385666), 2026-12-24: no fault found in the shipped pair in ordinary play; 6 findings, ruled by rpg-planner-ubuntu.
| # | Finding | Disposition |
|---|---|---|
| 1 | A refused catalog does not leave the kernel running: with none installed before, the first tick raises; with one installed, the old one is used. Three texts said otherwise | texts corrected, both cases pinned in tests/integration/content/test_kernel_with_a_refused_catalog.py; TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING |
| 2 | A suspended join is resumed over a locked visit without the switch check (not seen in play) | docstring; TCK-20261224-A-SUSPENDED-JOIN-IS-RESUMED-OVER-A-RUNNING-VISIT-WITHOUT-THE-SWITCH-CHECK |
| 3 | The load check compares the values before the score modifiers | docstring |
| 4 | The strict xfail could hide a broken setup | an assertion before the claim now raises SetupError |
| 5 | The xfail's reason was too strong | reworded |
| 6 | No upper bound on the utilities | the ticket of finding 1 |

Changed by this ticket beyond the guild pair: a catalog that the engagement hold check refuses is no longer installed; before, it stayed installed.

## Files Changed
data/content/strategy/guild_settings.yaml; src/ai/goals/scorers.py; src/content/guild_affinity.py; src/content/schema.py; src/engine/behavior_consumers.py; src/domains/optimization/feature_flags.py (comment); tests/mechanic_scenarios/test_guild_join_through_kernel.py; tests/unit/content/test_guild_settings.py; tests/integration/content/test_kernel_with_a_refused_catalog.py (new); tests/unit/ai/test_guild_need_scorer.py; tests/unit/worldassembly/test_corpus_diversity.py (comments); src/content/matrix.py; docs: content_usage_matrix, quest_contract, deferred_tuning_decisions_register, ch07, intentional_divergences, social_narrative.yaml, strategic_cognition.yaml.

## Completion Summary
A body drawn to a guild joins it before its first quest visit: the join scores 26, the visit 25, both in content, checked when a catalog is installed. All 5 join goals of the measured runs completed. A hero whose hall cannot be reached no longer visits (strict xfail, TCK-20261222-A-GOAL-AIMED-AT-A-PLACE-WEIGHS-THE-BODYS-OWN-GIVE-UPS-THERE). Open and disclosed: more people die in behavioral_5k (seed 42); 8 other seeds of that setup show no general rise, and a small cost of joining is not excluded.
