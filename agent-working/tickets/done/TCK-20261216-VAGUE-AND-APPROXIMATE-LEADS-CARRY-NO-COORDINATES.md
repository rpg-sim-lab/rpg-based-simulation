---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES

## Title
A vague or approximate lead carries no coordinates; a guild visit names only its region (M1 item 4, slice S3)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice S3 of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. Dispatched by rpg-planner on 2026-12-16; owner go relayed by the lead. It merges only after the one SimQ re-anchor lands.

## Problem
A vague lead held the true coordinate of its target, so a subject told only a rumour walked straight to the tile. A guild visit wrote such leads for every iron vein in the world.

## Approach
Vague and approximate leads hold a region id and no coordinate, at every writer and demotion. A subject blocked on a material walks to the told region, searches for a bounded time and marks it searched. Age no longer ends a lead about a fixed place.

## Revert Path
Revert the squash commit. New typed fields (`LeadState.area_region_id`, `SpatialMemory.area_searches`) leave with it; a checkpoint written with them would not match the older schema.

## Scope
1. F3 = 0: one rule at every writer and every demotion of a lead.
2. GuildAction.visit gives a VAGUE region lead for every vein in the world, naming the vein's region and never its tile (owner #1093 7791882043, 2026-12-17; replaces "the guild's own region"). Follow-up: TCK-20261217-GUILD-VEIN-RECORDS-FROM-MEMBER-REPORTS.
3. A region lead: walk to the region's centre, look for a bounded time, mark searched, take up again after a recheck window (rpg-designer Q2 = A).
4. The starvation record's true column is the true set again (column a already reads known places and perception since S2a).
5. APPROXIMATE carries a region id only, band deferred (rpg-designer Q1 = A); follow-up TCK-20261216-AN-APPROXIMATE-LEAD-NAMES-AN-AREA-BAND-NARROWER-THAN-ITS-REGION filed here.

## Out of Scope
Movement, held-pursuit and combat files; grade_anchors.json; the area band; guild records.

## Acceptance Criteria
- No VAGUE or APPROXIMATE lead holds an exact coordinate (unit and static tests; F3 = 0 in the run).
- A guild-visit lead holds no exact true-map coordinate.
- A vein is a destination only once the subject knows it; a fruitless look is bounded and marked in typed memory.
- Building the starvation record's true column changes no state and draws no RNG.
- F8 hard liveness = 0; the 11-19 hunger rows and starvation per world (base vs fix, deaths split known/perceived/unknown) at the top of the S10.
- S9 reports veins per guild region, and region searches started, found, timed out and re-taken per world.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY
- TCK-20261216-AN-APPROXIMATE-LEAD-NAMES-AN-AREA-BAND-NARROWER-THAN-ITS-REGION
- TCK-20261216-TWO-XFAIL-TESTS-PASS-AND-THEIR-XFAIL-REASONS-ARE-STALE (filing only, rides this PR)

## Related Docs
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md; docs/mechanics/04_strategic_cognition.md (Leads); docs/guidelines/intentional_divergences.md 2.275; docs/parity_ledger/strategic_cognition.yaml STRAT-374.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES/

## Related Code Areas
src/domains/information, src/engine/lead_search.py, src/town/guild.py, src/observability/starvation_record.py

## Assumptions / Open Questions
- Answered: the owner chose A on the a == b pin (#1093 7763943155). Replaced in tests/unit/observability/test_starvation_death_record.py by "judged within true while memory is current" plus the unknown-food and stale-node rows. Column (b) is the true set, observer only; the verdict and H6 judge (a).
- lead_search_ticks 200 and lead_search_recheck_ticks 600 are unmeasured guesses.

## Durable state, lifecycle and clocks
- LeadState.area_region_id: set by the writer or demotion that drops a coordinate; lives with the lead.
- SpatialMemory.area_searches (AreaSearch: intent_kind, subject, region_id, taken_tick, started_tick, expires_tick, counted_ticks, sought_tick, gave_up_tick; keyed intent kind, subject, region; fixed things only): written only by the known-places phase. Starts when the subject is inside a told region it is blocked for; removed when a node is known or the blocker goes; becomes the searched mark after lead_search_ticks; removed at expires_tick. Visible in the canonical dict and the entity detail view. Checkpoint fill rows added.

## Implementation Notes
- 2026-12-16: rpg-planner approved (planner decides pins and fixtures, #1045 7580614369) adding `lead_search_ticks=200, lead_search_recheck_ticks=600` to the hand-built settings in `test_content_hotpath_guard.py` and `test_perception_calibration.py`. No assert changed.
- `certification/scenarios.py` INTEG_RESOURCE_LOOP: the scenario states "Entity moves to (1,0), harvests, and returns" on a held iron_ore lead. The lead was default-VAGUE with an exact coordinate; it is now PRECISE (accepted by rpg-planner; re-check in the fresh-eyes pass).
- rpg-designer (relayed by rpg-planner): Qa = A, general rule at the one writer: age never ends a lead about a fixed place. Checked: no producer names a moving target with `kind="location"` (creatures are `PERSON`; the query kinds in data are material sources, recipes and region danger), so the rule keys on the kind. rpg-planner approved moving `test_stale_vague_decays_to_exhausted` to a non-location lead and adding the location case (#1045 7580614369).
- Qb: outside walks to the in-region tile nearest the centre, clock on arrival or after `lead_search_ticks`; inside looks from where it stands; the look stays on the region's cells.
- The look shares `swept_cells` with the food search. A mark is written only on a tick the body's place perception ran, and that perception covers every place class, not only veins, so the food search may rightly skip such a cell. At night the gate limits what is perceived: the mark follows the same probe as the food search.
- rpg-planner approved (planner pins, #1045 7580614369): `area_region_id` and `area_searches` added to the pinned FIELD_RULES set, and `LeadState` registered in `_record_classes`. Checkpoint round trip: `test_a_region_lead_and_its_search_record_survive_a_checkpoint`.
- Allowlist: `S3_LEADS` reclassified (`TELLER_REGION` plus four observer / known-node rows), accepted for now; the fresh-eyes pass checks each row.

2026-12-16, after S9 run q66 (head f0a9157cb), rpg-planner rulings: the twin difference (no out-of-region guild lead) is intended, plan item 2; kit B owes veins-in-guild-region vs veins-in-world and whether out-of-region veins are learned later. Test expectation changes approved: guild pipeline (region + area, empty detail), guild rumor (no coordinate), allowlist row renamed to `_region_vein_leads` (own region only). Not yet ruled: the detour lifecycle test (a coordinate-free rumor lead yields an unreachable detour), the lifecycle pinned-fixture repin (needs the per-event-type trace), the mechanism completeness pin (`told_area.py`, `lead_search.py`). The three certification long-run tests fail on main too (600s budget), accepted.

2026-12-16, rpg-planner: the detour test follows a PRECISE lead; `suggest_detours` skips a VAGUE or APPROXIMATE location lead with neither detail nor region. `BeliefCycleSystem.process_rumor` has no caller in `src/` (grep), so no production path feeds that case today. `lead_search.py` and `told_area.py` are bound under `known_places`.

Limits (rpg-planner, 2026-12-16): a region-only lead feeds the material route (`told_area.material_destination` -> `region_walk_target`); an access or danger blocker gets no detour from a region-only lead (S3). Before S3 that detour came from the leaked coordinate, so this is the intended loss of the leak.
- q67 rulings (rpg-planner, 12-16 16:40Z): `test_strategic_lead_suppression` lead gets a place name (same shape as the three detour tests; it still checks suppression); `mechanism_verification_view.md` regenerated with the `mechanisms.yaml` edit; the `lifecycle_full_coverage_world` re-pin stays held until the per-type trace has run. Main fdc2e0de3 (#1146, #1148) merged.

2026-12-17, lifecycle re-pin (rpg-planner ruling, #1045 7580614369): `lifecycle_full_coverage_world` rows of `kernel_runs.jsonl` regenerated on head b9cc4c0a1 (run q83). Per-mode diff against main 16ec20007: only `lead_certainty_updated`, `lead_certainty_changed`, `belief_stale`, `biological_state_changed` and `progression_plateau_detected` moved (`as_built` and `default_flags` move none). Cause: a VAGUE lead about a fixed place no longer ages to EXHAUSTED, so those lines go, and on the two ticks where that write was a body's only change the extractor no longer visits it (inferred from `event_extractor.py` and the trace). 82 pinned rows changed, none added or removed; `unit_corpus.jsonl` unchanged.

2026-12-17, owner decision, behaviour-neutral: the search lifecycle does not know why the body searches. `SearchIntentKind` (`material` only), `AreaSearch.intent_kind`/`subject` (replaces `material`), and `SEARCH_POLICIES` in `src/engine/lead_search.py` (wanted, found, selected). Record order is unchanged (one common key prefix). The canonical dict of a body with records changes shape; a body with none is unchanged.

Divergence section: S3 is 2.275 after merging main (#1151 took 2.272 and 2.273, #1153 took 2.274).

Region search clock (rpg-planner fresh-eyes findings 1 and 2): only ticks inside the region with the navigation target at the search destination count (`lead_search_ticks` 200 marks it searched); a region sought for `lead_search_give_up_ticks` 800 without them is given up (typed `gave_up_tick`), not searched; the selected region keeps the selection until one of those; recheck 600. 800/200/600 are unmeasured. A coordinate lead earlier in order still preempts a held region and may never end (limits line in 2.275; TCK-20261217-REGION-SEARCH-RECHECK-AND-LOOK-END-GAPS).

2026-12-17, design review of 7f6680fb8..f30cabcb6 (owner rule #1093 7799831239). Verdict line: "Verdict: CONCERNS. Nothing blocks the merge." Record: main checkout `.claude/handover/drafts/rpg-planner-s3-neutral-areasearch-design-review.md`. rpg-planner rulings: fixed now, `SearchPolicy.wanted` takes state first like `found` and `selected`; `ActionIntent.intent_kind` rename skipped. Recorded limits:
- The "looked at" check is material-only (`known_places.py`: CLASS_NODE / `_vein_perceived`). A second kind must get its sight check from its policy.
- Which search wins across intent kinds is enum order, a placeholder. Before a second `SearchIntentKind` lands, the choice must come from the brain (the goal or blocker that wants each search), and the selection must stay held across kinds.
- Searches are for fixed things only; stated in docs, not enforced in code.

Owner confirmation of the design with a tripwire (#1093 7800077363): `test_a_second_search_intent_kind_waits_for_its_own_sight_check_and_the_brains_choice` fails on a second `SearchIntentKind`. What must land first is in TCK-20261217-AREA-SEARCH-SECOND-KIND-NEEDS-POLICY-SIGHT-AND-BRAIN-CHOICE.

2026-12-17, disk: under S13 (#1045 7577378784) my verified archive copies `s10_v7/{tree,tree_main}` and `repin_v2/{tree,tree_main}` under `/mnt/data2/rpg-measure/places-s3/` were deleted (each logged in its run dir's `delete_log.txt`; `.out` files kept).

q89 (head ccde9395f): the state-digest ratchet could not perturb `AreaSearch.intent_kind` (single-member enum). One row added to the `unexercised` list of `tests/architecture/state_digest_allowlist.yaml`, a one-time exception to its only-shrinks rule (testing-planner ruling 2026-12-17).
Lead ruling (relayed by rpg-planner, 2026-12-17): the pin is not gate loosening, on condition it rests on an executed check, `test_the_area_search_dict_carries_its_intent_kind`.

## Test Summary
- World measurement, q74 (head 89897acdb, base fdc2e0de3): region walks 0, looks 0 in every cell of both arms; SimQ: no pillar inside its anchor on main and out on head; spy neutral 6/6; hunger rows equal per species in crowded_frontier, frontier_living_world and urban_political (s42, 5000t), 0 starvation deaths in both arms, so the known/perceived/unknown split is 0/0/0; hunger verdicts PASS (P0 gate skipped per rpg-planner). INFORMATION score head >= main in all 6 cells; its event count fell 223 to 180 (the removed decay penalty).
- q77 (cab39c9ca): tools, unit, architecture, region scenario 2/2, touched slow tests.
- q81 (b9cc4c0a1): unit domain dirs, mechanic_scenarios with @slow, integration, certification, refactor, integrity, architecture, region scenario 2/2; mypy gate rc 0 (the gate prints nothing when no error is new).
- q83 (b9cc4c0a1 + re-pinned fixture): tests/unit/observability 1395 passed, 2 failed (phase9_mining, pass alone on head and main).
- Pre-existing reds: registry drift (q77); phase9_mining x2 and perf memory x2 (pass alone). `test_monitoring_anomaly_validator` real corpus: one MemoryError in q77 only, passes alone on both trees.
- @slow run: `test_defeat_deaths_are_recorded_in_unscripted_corpus_play` and the two region scenario tests.
- Not shown: no gate world exercises the region walk or search; the scenario with an injected blocker is the only thing that does. F8 hard liveness is undefined for this slice.

## Files Changed
Source: `src/domains/information/`, `src/engine/{lead_search,known_places,checkpoint_fields,legality,search_cells}.py`, `src/town/guild.py`, `src/core/{cognition,state,strategic}.py`, `src/ai/goals/`, `src/strategy/leads.py`, `src/systems/strategic_systems/`, `src/observability/starvation_record.py`, `src/content/`, `src/api/presenters/state_presenter.py`, `src/certification/scenarios.py`, `data/content/perception/perception_settings.yaml`. Tests: unit, one mechanic scenario, the lifecycle pin fixture. Docs: ch04, KNOW-05, divergence 2.275, STRAT-374, kernel spec items 2-6, mechanisms registry and view.

## Completion Summary
Vague and approximate leads carry a region and no coordinate. A guild visit tells of every vein by region only (owner #1093 7791882043, a stopgap until member-report records). A subject blocked on a material walks to the told region, looks for a bounded time and marks it searched. In the measured worlds nothing opens a material need that reaches this path; it starts when plan templates do (cognition milestone). APPROXIMATE carries the same information as VAGUE until the area band lands.
