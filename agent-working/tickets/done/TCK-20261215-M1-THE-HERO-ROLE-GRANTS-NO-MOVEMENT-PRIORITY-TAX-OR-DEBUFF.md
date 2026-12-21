---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF
phase: done
date: 2026-12-15
tags: []
---

# TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF

## Title
R3a, the HERO privilege removals: the HERO role grants no movement priority, tax or conquered debuff, so the four HERO-legacy occupations are safe destinations

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 8; src 1-150; layers 2

## Request Summary
Stage R3a of item 6 stage R3 (child of TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES). Split out by rpg-planner (u24), ruling A of #634 7739331577, so that item 8 stage 8c (TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP) has a named stage to wait for (#634 7738824590). Ubuntu builds it. Drafted by rpg-planner-ubuntu on 2026-12-15; rpg-planner (u24) reviews it with the item 8 plan. No owner ask: R3 point 2 is accepted kernel spec (`docs/plans/systemic_world/m1_kernel_spec_items_2_6.md`, R3 point 2 bullets 1 and 3).

## Scope
1. **Movement priority (category 1, removed).** `LegalityServiceV2.get_entity_priority` (`src/engine/legality.py:519-520`) and `OccupancySnapshot.from_state` (`src/engine/occupancy_snapshot.py:32-35`) stop adding HERO 100 and MONSTER 50. Removed per owner Q9(a), #715 6937049127: at equal priority a blocked body never pushes the occupant aside (it sidesteps, waits or reroutes), and only a body under 30% hp displaces a healthier one (owner, #1093 7891135926, which replaces the tie-break part of Q9(a), #715 6937049127). The read site is `src/engine/movement.py:330`. The low-hp term (`hp_ratio < 0.3`, +100) is not a name branch and stays (drafter's reading; see Open Questions).
2. **Hero-only tax and conquered debuff (category 1, removed).** `RegionalSovereigntyService.process_taxation` (`src/world/regional_sovereignty.py:48`) and `apply_sovereignty_debuffs` (`:82`). Shown run-neutral with evidence: no caller in `src/` (record the grep and its output in the investigation), not asserted. Delete the dead int-keyed treasury key spelling `faction_{owner_faction_id}_gold` (`:72`) with it. The MONSTER_HORDE branch at `:88` is R2's; if the whole service goes, say so in R2's ticket.
3. **The four HERO-legacy occupations.** `data/content/social/roles.yaml` declares `legacy_engine_role: "HERO"` for hero (`:9`), mage (`:126`), hunter (`:180`) and shaman (`:189`). After points 1 and 2, holding any of them grants no privilege. A test per occupation shows it (same movement priority as a non-HERO body at equal hp; no tax or debuff path).
4. **STRAT-243 cite fix** (`docs/parity_ledger/strategic_cognition.yaml:3050`). Its `text` still names the deleted `AdventureDecisionPhase.apply()`, and its `test_path` does not test adventure eligibility. Rewrite the text to the current gates (its own `v2_evidence` addendum names them) and point `test_path` at a test that does.
5. Bible, parity ledger and `tests/architecture/name_switch_allowlist.yaml` rows for these sites updated in the same change (allowlist edits via testing-planner, which owns `tests/architecture/**`).

## Out of Scope
- Everything else in R3 (it stays in the parent): adventure routing and capability matching, level-up gains, calamity on a hero death, routine boosts, birth combat lean, `_PERSON_ROLES`, stronghold aura, perception `kind` reads, reporting labels, `EntityRole`'s end state, the camp tether.
- `role_set` writing and `EntityRole.HERO` deletion (item 8 stage 8e and R3).
- Any combat, held-pursuit or scheduler wake code beyond the two priority sites.

## Acceptance Criteria
- No decision path adds priority for EntityRole HERO or MONSTER; two bodies at equal hp have equal priority, so neither displaces the other; only a body under 30% hp displaces a healthier one (#1093 7891135926).
- `process_taxation`, `apply_sovereignty_debuffs` and the `faction_<id>_gold` key are gone, with no-caller evidence recorded.
- A body of each of hero, mage, hunter and shaman gets no privilege from its occupation (tests).
- STRAT-243's text and test_path match the code.
- The SimQ moves this causes are re-pinned in this ticket's own PR and attributed to it (rule a, #634 7739331577).
- Probe allowlist rows for these sites are removed (ratchet down).

## Related Tickets
- Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- Waits on it: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (stage 8c; 8a offers no HERO-legacy destination until this lands, ruling D)
- Merge gate: TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS
- TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY (method)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (R3 point 2)
- docs/plans/systemic_world/m1_kernel_spec_item_8.md (inventory table rows for legality/occupancy and regional_sovereignty)
- docs/mechanics/regional_sovereignty.md; docs/world/regional_sovereignty_runtime_contract.md
- docs/parity_ledger/strategic_cognition.yaml (STRAT-243)

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/investigation.md (Q1, R3, R4: the no-caller finding and the four occupations)

## Related Code Areas
src/engine/legality.py, src/engine/occupancy_snapshot.py, src/world/regional_sovereignty.py, data/content/social/roles.yaml, tests/integration/world/test_regional_sovereignty.py

## Assumptions / Open Questions
- Order (ruling A): the merge gate TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS is in `done/`.
- The low-hp +100 term stays: resolved by the owner's rule that only a body under 30% hp displaces a healthier one (#1093 7891135926).
- The id tie-break in Q9(a) was never in the code (`_yield_update` needs strictly higher priority). The owner chose to keep that (#1093 7891135926).

## Durable state, lifecycle and clocks
No new durable state. Removes one dead write to a `faction_<id>_gold` key that nothing reads.

## Problem
A body whose role is HERO moves ahead of others and is the only one taxed or debuffed by region owner, with no in-world reason (ID-02: the word names no power). Item 8 lets people take up the four HERO-legacy occupations by choice, which would hand them these privileges.

## Approach
Delete the two role terms from both priority sites, delete the dead sovereignty service paths with evidence, add one test per HERO-legacy occupation, fix STRAT-243, re-pin the SimQ moves in the same PR.

## Revert Path
Revert the PR: the priority terms and the dead service come back unchanged; the re-pins revert with it.

## Implementation Notes
- The whole service is gone, not only the two methods: `RegionalSovereigntyService` held only `process_taxation` and `apply_sovereignty_debuffs`, so `src/world/regional_sovereignty.py` is deleted. R2's MONSTER_HORDE branch (`apply_sovereignty_debuffs`, former `:88`) went with it.
- No-caller evidence, run after the deletion: `grep -rnE "RegionalSovereigntyService|process_taxation|apply_sovereignty_debuffs" src tools` prints nothing. Before it, the only hits outside the file were three `name_switch_allowlist.yaml` rows, one `tests/unit/engine` place-lookup row, a `test_legacy_enum_usage_boundaries.py` path string, docs, `registries/mechanisms.yaml` and the audit snapshots.
- Allowlist edits, approved by testing-planner (relayed by rpg-planner-ubuntu): (1) the 7 rows of `tests/architecture/name_switch_allowlist.yaml` for the two priority sites and the sovereignty service are dropped; (2) the `world/regional_sovereignty.py` string is dropped from `tests/architecture/test_legacy_enum_usage_boundaries.py`. Before push: both architecture tests must be green (run after the re-anchor seal).
- Dated audit snapshots `docs/audits/unreachable_code_inventory.{json,csv,md}` still list the two methods; left as snapshots (planner ruling).
- Mechanism entry (u24 ruling A, #634 7764013311; wording verbatim, also for the PR body): Removed mechanism `regional_levy_and_conquest_debuffs` (state orphan since 2026-10-26, TCK-20260917-REGIONAL-SOVEREIGNTY-SERVICE-ORPHAN-TAXATION-DEBUFFS): R3a (TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF) deletes src/world/regional_sovereignty.py. It never ran and no longer exists.
- Also changed for that removal (rpg-planner approves the test pins): `regional_sovereignty` entry prose in the past tense; `tests/unit/tools/test_mechanism_atlas_regenerate.py` no-card list (43 -> 42); `tests/unit/tools/test_mechanism_registry_completeness_check.py` scope_files 423 -> 422 (candidates 67, wired 19, unbound 280 unchanged, from the check's own output); the runtime contract paragraphs; registry views regenerated by their tools.
- `faction_<id>_gold` (former `:72`) deleted with the file; the other `faction_*_gold` keys in `src/perf` are separate, live content.

## Test Summary
- Red because of R3a and changed: `test_swaps_and_yields_pay_step_time.py` (`_yield_state` mover), `test_perc02a_senses_signals_night.py` (walker hp), `test_movement_spatial_regression.py::test_yielding_recovery` (mover hp), and two lifecycle extractor characterization tests (`kernel_runs.jsonl` re-recorded, 40 of 400 rows, all `lifecycle_full_coverage_world`). The first three moved the displacing body below 30% hp with assertions unchanged. CI then found a fourth of the same kind, `tests/unit/core/test_migration_proof.py::test_movement_yielding_parity` (same fix; `tests/unit/core` was not in the local runs); after it, core, movement, kernel, tactical, optimization, world, pipeline and the two engine yield files: 1883 passed.
- New: `test_at_equal_hp_no_body_displaces_another` (three role pairs); one test per HERO-legacy occupation.
- Last focused run (movement, engine, occupancy snapshot, perc02a, pipeline, static, architecture, parity ledger tools): 3249 passed, 1 failed, 3 skipped. The failure, `test_kernel_run_output_stays_out_of_data_runs`, comes from a parallel worker's run folder and passes alone (4 passed).
- Earlier full pre-push set on 4af181300 (observability, SimQ, tools, area, slow sets, code-health, typecheck, lint-imports, docs-registry): green apart from the reds above. Two monitoring ratchet tests raise MemoryError under a 3G cap and pass at 6G. Two `test_phase9_mining` tests hit DuckDB out of memory at 3G and pass alone.
- SimQ two-arm run, 137 cells per arm: CONTROL on base c06874b56, R3A on 75ec9efbd. Three rows re-pinned: swamp_border_world seed42 200t ECONOMY 0.2094 to 0.1466, unit_selfmodel_pilot seed123 200t NARRATIVE 0.3608 to 0.2083, unit_selfmodel_pilot seed456 200t AGENCY 0.1506 to 0.42. All stay grade B.

## Files Changed
`src/engine/legality.py`, `src/engine/occupancy_snapshot.py`, `src/engine/movement.py` (comment only), `src/world/regional_sovereignty.py` (deleted), `registries/mechanisms.yaml` and its generated views, `tests/architecture/` (allowlist and one test), the tests named above, `tests/simulation_quality/fixtures/grade_anchors.json`, `docs/parity_ledger/` (STRAT-243, COMB-374), `docs/plans/systemic_world/m1_kernel_spec_items_2_6.md`, `docs/combat/combat_movement_overhaul_spec.md`, `docs/world/regional_sovereignty_runtime_contract.md`.

## Completion Summary
The HERO and MONSTER movement priority terms and the uncalled sovereignty service are removed, and the four HERO-legacy occupations carry no privilege. At equal priority a blocked body displaces nobody (#1093 7891135926). No Mechanics Bible line stated the removed priority. The SimQ moves held without a re-pin are listed in the stored investigation.
