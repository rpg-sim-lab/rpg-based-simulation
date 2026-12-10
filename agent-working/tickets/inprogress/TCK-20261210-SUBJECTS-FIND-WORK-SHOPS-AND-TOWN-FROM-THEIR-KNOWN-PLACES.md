---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES
phase: inprogress
date: 2026-12-10
tags: []
---

# TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES

## Title
Subjects find work, shops and the town from their own known places, not the true map (M1 item 4, slice S2b)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice S2b of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. It follows S1 (#1081, the known-places writer) and S2a (#1087, food readers, merged as cbe8613c4). The epic's slice plan (2026-12-06, rpg-planner, under owner R3 #1045 7451903965) defines S2b as "money and town readers: arrival rechecks with the recheck window from data/, service at the door, town-centre gating. F1's allowlist shrinks per slice and reaches 0 at S2b's close. F2 = 0. The perf profile is taken against nearest_town_tile." Filed and dispatched to lane A (rpg-implementer) by rpg-planner on 2026-12-10, plan first.

## Scope
1. The money and town decision readers (hiring places, shops and sale buildings, town centre, and the SEEK_WORK target from the 11-19 fold-in in the epic) stop reading the true map and read the subject's known places through the cognition.py readers.
2. Arrival rechecks the place against the world, with the recheck window in data/. Service is decided at the door from the seen sign.
3. Town-centre gating: a body that knows no town place does not target state.town_center by fiat. plan.md proposes the rule; a behaviour choice goes to the owner first.
4. F1 (the static allowlist of decision-path true-map lookups, docs/plans/systemic_world/m1_kernel_spec_items_2_6.md, own-job counts) reaches 0. F2 = 0.
5. Perf: the replacement read's cost is profiled against nearest_town_tile's share (the epic's cost bar). Flag only; no optimisation work (owner 11-30).

## Out of Scope
- S3: VAGUE and APPROXIMATE leads, GuildAction.visit, and the starvation record's a column.
- The 25 `subject: Any` signatures in src/engine/known_places.py (listed in TCK-20261210-KNOWN-PLACE-READERS-TAKE-A-TYPED-SUBJECT-AND-STATE-THEIR-CONTRACT).

## Acceptance Criteria
- F1 = 0 and F2 = 0, by the static test and an executed own-job.
- EARN_THEN_BUY points at the nearest KNOWN hiring or shop place (by the sign, never the purse). SEEK_WORK no longer targets the true town_center: it is closed for good (owner Q1(a), #1045 7580116693; rpg-planner's design OK), and a body that knows no such place runs the outward SEARCH step with the typed purpose "earn". Tests for both.
- Arrival recheck and service at the door are tested, including a known place that has closed or changed since it was seen.
- Gate worlds: the proof-digest changes are named and explained before the S10, and any changed test expectation or pin is an owner ask.
- The hunger rows (owner 11-19) for food-touching changes, if a reader touches food.
- Bible 04 (knowledge management), the parity rows and the mechanisms.yaml known_places and town_services entries match.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (parent epic)
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a)
- TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES (S1)
- TCK-20261209-V3-SPLITS-A-KNOWN-WAY-NOT-TAKEN-FROM-A-WAY-THE-BODY-NEVER-LEARNED

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md
- docs/world_rules/knowledge-agency/knowledge-information.md (KNOW-05)
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES/

## Related Code Areas
- src/systems/strategic_systems/intelligence.py (nearest_town_tile, about :397 and :674), src/systems/strategic_systems/redirection.py:138, src/core/cognition.py (the readers), src/engine/known_places.py, the SEEK_WORK step in src/ai/goals/

## Assumptions / Open Questions
- Line numbers are from older mains; re-check them at plan time on origin/main 771d0c525.
- The town-centre fallback rule is an owner choice; plan.md lists the options.
- Runs need an S9 and the push an S10.

## Durable state, lifecycle and clocks
Reads the existing KnownPlace records. A new recheck-window setting goes in data/. No new durable field is expected; if plan.md finds one, it is an owner ask with its checkpoint row.

## Problem
Money and town decisions still read the true map, so a body finds work and shops it has never seen.

## Approach
Move those readers to the known-place readers, recheck on arrival, and decide the no-knowledge fallback under an owner ruling.

## Revert Path
Revert the slice PR; S1 and S2a stay.

## Implementation Notes
- 2026-12-10, S2b-i. Design (rpg-planner OK, owner Q1(a) and Q2 #1045 7580116693): the finders `known_work_place` and `known_sale_place` (src/engine/known_places.py) read the subject's known places by the sign (open, work_offered, serves SELL), not the purse, and skip a place that refused it within `place_recheck_ticks` (data/content/perception/perception_settings.yaml, 600, an unmeasured guess). The door's verdict (`arrival_refusals`, the building's true purse and the subject's goods read on arrival) sets or clears `KnownPlace.refused_tick`; a re-sight never forgets it. Removed: `nearest_work` (work_shift.py), `nearest_sale` (shop_sale.py).
- SEEK_WORK stays in the step list, permanently closed with `SEEK_WORK_CLOSED`; the kind and `SEEK_WORK_TARGET_ID` stay because live_record_route.py and tactical_objective.py read them. It is a candidate for the cognition dead-path verdict pass (a D-row), not removed here.
- SEARCH carries `purpose` ("food" or "earn"): a body that keeps coin searches for a building to hire or buy (its probe asks about buildings only); any other searches for the food of its diet. This moves S2a's night probe for coin-keeping bodies (they no longer need every searchable diet class perceived), to be named at the S10.
- F1: new static test with 176 allowlist keys (15 S2B_II sites removed by TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES). The scan, its classification and the five traced rows are in /mnt/data2/rpg-measure/known-places/s2b_f1_*.
- Test changes pending owner approval after the S9 sweep (as in S2a): SEEK_WORK tests (test_seek_work_step.py and others) from "targets the centre" to "closed with reason"; fixtures that need a known place; the two perception-settings fixtures got the required `place_recheck_ticks` key (no assert touched); the checkpoint pin set got `refused_tick` (owner Q2).

- 2026-12-10, decisions by rpg-planner under the new operating rules (owner #1045 7580614369: runs, pins and test expectations are the domain planner's, noted here): (1) the three test_search_step.py edits are approved as following owner Q1(a) (#1045 7580116693): the two look-near tests now assert SEEK_WORK is closed for good (reason SEEK_WORK_CLOSED, no target) and, after tier 0 is swept, that SEARCH moves on to a later tier; the threat-blocker test seeds the hall as a known place (the S2a device). Each carries a comment citing Q1(a). (2) The v1 tests kit (65effa1b) is rerun with no expected reds on head after those edits; the v2 kit with an expected-red list stays unused. (3) The measure kit v2 (7183a0c3, table f6b227a7) runs base then head, each on rpg-planner's HOST GO.
- Earlier on 12-10: the first tests-kit run stopped at its touched step on 11 reds: 8 were my defects (place_recheck_ticks written into a comment instead of the fixture dict; the checkpoint row read the known_places store directly), fixed in cddfbf22; 3 were the owner-Q1(a) expectations above.

- 2026-12-10, rpg-planner decisions after the first full run (v1 kit on 4b9e0870): (1) the sale step needs something to sell: `shop_sale_in_reach` returns None when the subject has nothing spare (the subject knows its own goods; only the shop's purse and stock are read at the door). (2) A hungry body's food search is never weaker because it also looks for work: the earn extras of the SEARCH probe count only for a body whose diet leaves nothing searchable. (3) The 5 broke-worker earn scenarios and the dead-body raider scene are seeded with the known buildings they were staged beside (the S2a device); no assert changes. (4) The V3 poverty test is not edited until traced. (5) The dirty-set test keeps its assert: if the targeted read confirms that the known-places writer stages an update in both runs, entity 1 is moved off the shop door. (6) The targeted read (forage, dirty set, V3 -vv, the six seeded, the hiring tests) runs before the v3 sweep in the same host slot; if the forage tests are still red the sweep waits.

- 2026-12-10, rpg-planner decisions after the forage trace (s2b_forage_trace_v1, base vs head): base gathers (carried 3 at t630); head diverges at t1: the worker's STARTING knowledge of the town's buildings was written at compile time, before the test's staging removed the inns and every paid shift, and it now acts on that stale record (earn step to building 20002, 49 tiles away). The fixture makes the worker's start knowledge agree with the staged world (records rebuilt from the staged buildings, removed ones dropped); no assert changes. The threat-at-a-hiring-inn test asserts the earn project to the inn and no project to the centre (SEEK_WORK is closed for good); the dirty-set test seeds the door's verdict (`refused_tick` 1) so the writer still has nothing to write. v3 is the check for all three.

- 2026-12-10, rpg-planner decisions after the v3 sweep (head 15e98ed9: integration, mechanic_scenarios, architecture, codebase-in-worktree green; the reds were tools-in-archive, 4 DuckDB memory, 2 extractor-characterization, and the rest of this family): (1) the earn, shop-arrival, starvation-threat, sell-step, seek-work-step, look-wait-bound and checkpoint-schema tests are changed as below, each keeping its intent and citing owner Q1(a) (#1045 7580116693); (2) SEEK_WORK is closed for good, so its tests assert the closed-for-good reason and move the other half of their claim to the SEARCH path (day scenes), the B2 arrival tests build the old seek-work project by hand to keep holding the arrival-end code (the kind and `SEEK_WORK_TARGET_ID` stay: a candidate for the cognition dead-path pass, with `search_cells.look_open_reason`, now read by no step); (3) the `nearest_work` test is rewritten onto the door's public predicates (`offers_work`, `shift_payable`, `serves`, `arrival_refusals`); (4) the tools tree is rerun IN THE WORKTREE (git and make there), the four DuckDB ids alone, and the extractor pair gets a first-diverging-event read on base and head before any re-record (a re-record is acceptable only if the first diverging event is a subject finding work through a known place, or a direct consequence).

- 2026-12-10, rpg-planner decisions after the 200-tick extractor reads (s2b_reads_v3 on 15d26970, s2b_reads_v5 on 176ff0c5; outputs in /mnt/data2/rpg-measure/known-places/s2b_reads_v3_out and s2b_reads_v5_out): the first 200-tick read found a churn defect of mine (a body standing at a refusing door had `refused_tick` rewritten to the current tick every tick, so the entity was dirtied every tick: 192 extra events for entities 15 and 43), invisible to every unit test; the fix keeps the first refusal tick inside `place_recheck_ticks`. After it base and head hold the SAME 39779 events in the same sets, deterministic over 200 ticks (head vs head again and vs PYTHONHASHSEED=12345: 0 differing calls); only the ORDER differs in 3 calls (96, 124, 187) of three configs, each the tick of one door-verdict write that dirties the entity once (the dirty-set iteration order of that tick). Entity 15 is held by combat (`combat_engage` against entity 45, same tile on base and head), not stuck at the door; after the refusal at 20003 its earn step targets another known workplace. By the rule (re-record only for events through the door or known places, or directly downstream) the 9 digests are re-recorded: only those in `kernel_runs.jsonl`, nothing else in either fixture (s2b_rerecord_v1 in a fresh archive; unit_corpus.jsonl 0 rows moved). Old and new digests are in the commit body.
- 2026-12-10: a pre-existing defect fixed in passing (rpg-planner): the SEARCH blocker counted a known workplace as "a way to earn blocked only by a present threat" without the can-finish-before-the-starvation-line test, so a wounded, broke, starving body with a known hall got no food step (base read the true map and had the same gap). `work_shift.shift_survivable` (the health half of `shift_takeable`) is now what the blocker reads. Limits line for Bible 04 on the SEARCH blocker to be written at the docs step.

- 2026-12-10, the S10 test sweep (rpg-planner accepted s2b_tests_v7, sha e1975480, on f00eb51e; output /mnt/data2/rpg-measure/known-places/s2b_tests_v7_out): pins 411 / 279 unchanged; import contracts 17 kept, 0 broken; code_health OK (3 new, 2 worse, report-only jscpd in files not touched); integration 1153 passed, mechanic_scenarios 240, architecture 273, tests/unit/tools in the worktree 1536, tests/codebase in the worktree 544, every unit subdirectory green except observability (2 failed = the allowed ids test_phase9_mining::test_query_service_executes_queries and ::test_pattern_mining_engine, red on base too in v5); tests/tools in the worktree 6887 passed, 2 failed: the REGISTRY no-drift test (fixed at close by make docs-registry) and tests/tools/test_generate_retro.py::test_load_runs_and_events_finds_real_data_from_a_foreign_cwd (an xdist worker crash under memory, passed alone: s2b_final_gate_v1). The allowed test_duckdb_anomaly_summary_query did not fail. The 2 mypy errors the sweep's gate found (known_places.py:621 and work_shift.py:131) were fixed in c7999091 and checked by the short kit s2b_final_gate_v1 (sha 15bcbace9142ef0a): mypy 0 new, contracts clean, 71 + 54 tests passed, generate_retro alone passed.

## Test Summary

## Files Changed

## Completion Summary
