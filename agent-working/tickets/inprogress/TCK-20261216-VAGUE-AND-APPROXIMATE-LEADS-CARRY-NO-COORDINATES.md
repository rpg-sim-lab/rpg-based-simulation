---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES

## Title
A vague or approximate lead carries no coordinates; a guild visit names only its region (M1 item 4, slice S3)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice S3 of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY. Dispatched by rpg-planner on 2026-12-16; owner go relayed by the lead. It merges only after the one SimQ re-anchor lands.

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
docs/plans/systemic_world/m1_kernel_spec_items_2_6.md; docs/mechanics/04_strategic_cognition.md (Leads); docs/guidelines/intentional_divergences.md 2.274; docs/parity_ledger/strategic_cognition.yaml STRAT-374.

## Related Stored Artifacts
agent-working/staging_artifacts/TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES/

## Related Code Areas
src/domains/information, src/engine/lead_search.py, src/town/guild.py, src/observability/starvation_record.py

## Assumptions / Open Questions
- Answered: the owner chose A on the a == b pin (#1093 7763943155). Replaced in tests/unit/observability/test_starvation_death_record.py by "judged within true while memory is current" plus the unknown-food and stale-node rows. Column (b) is the true set, observer only; the verdict and H6 judge (a).
- lead_search_ticks 200 and lead_search_recheck_ticks 600 are unmeasured guesses.

## Durable state, lifecycle and clocks
- LeadState.area_region_id: set by the writer or demotion that drops a coordinate; lives with the lead.
- SpatialMemory.area_searches (AreaSearch: material, region_id, started_tick, expires_tick): written only by the known-places phase. Starts when the subject is inside a told region it is blocked for; removed when a node is known or the blocker goes; becomes the searched mark after lead_search_ticks; removed at expires_tick. Visible in the canonical dict and the entity detail view. Checkpoint fill rows added.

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

## Test Summary

## Files Changed

## Completion Summary
