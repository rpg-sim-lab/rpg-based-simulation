---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
phase: inprogress
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES

## Title
Retire behaviour that branches on role, kind or faction names, in stages, measured each time, including the camp tether (decision 57)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "Retire behaviour that branches on role, kind or faction names, in stages, measured each time. This includes the fixed camp tether, replaced by a home range (decision 57)."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Inventory every name branch in decision paths (the probe ticket gives the list).
2. Retire them in stages, and measure each stage as its own step.
3. Replace the fixed camp tether with a home range.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.
- Carried from the closed de-hero epic (owner #715 6875278006). Step 1's inventory also covers every place `EntityRole.HERO` or the word "hero" grants or implies behaviour. Each row gets a code citation, a one-line reason and exactly one category:
  1. a privilege to remove (no in-world basis);
  2. a capability to re-ground on real state (skills, equipment, reputation, standing), naming that state and the rule that requires it (CAUSE-04, ID-02);
  3. harmless naming, recorded and left alone.
- Open question carried, not pre-answered: is `HERO_KILL` (`src/engine/combat_rewards.py:14`, `:43`; xp 20 / gold 50 against MONSTER's 10 / 5, Bible 02 reward table) a privilege (category 1) or a difficulty signal keyed on role (category 2)?
- A row that is a rule violation rather than a preference goes to rpg-designer for a rule-level ruling. The inventory also answers whether `EntityRole.HERO` can go, or must stay as pure classification.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- The no-name-check probe finds no name switch left in a decision path.
- The camp tether is gone and the home range is declared.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY (adopt its HERO inventory; don't duplicate it)
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
src/strategy/, src/systems/, decision code

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
- 2026-11-17 (M1 step 4, rpg-designer 3045e98a and the Q2 ruling): (1) **stronghold**: no entity writer has existed since D71. The step-3 reader (`src/world/environment.py:86`, now on `occupation`) and the `tests/unit/world/test_aura.py` fixture stay as a dead branch in the kind=species item; remove them in one of these stages. (2) **A species-valued label on a camp spawn**: a wolf, spider, troll or slime camp spawn writes `occupation` = the species string (what `CampService.spawn_kind` returns where the species declares no `camp_spawn_kind`), so the label equals the species. Clean that label up in these stages (goblin_warrior and orc_warrior come from the species' own `camp_spawn_kind`).

- 2026-12-15 (rpg-planner ruling A, #634 7739331577): **R3a split out** as TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF (ubuntu builds it): the movement priority (`legality.py`, `occupancy_snapshot.py`), the dead hero-only tax and conquered debuff (`regional_sovereignty.py:48, :82`), the four HERO-legacy occupations (hero, mage, hunter, shaman) and STRAT-243's cite fix. Everything else in point 2 and points 1, 3 and 4 stays in R3, as does the camp tether.

- 2026-12-17, R1 = option C (owner #1093 7799757328, relayed by rpg-planner): delete the three spawn-path leash literals, keep `species.home_range` in data, move drift-back (R1b, R1c, `RETURN_TO_RANGE`, home at the camp) to after M1 with a disclosure line (divergence 2.276). Approved test expectation change (rpg-planner, under 7799757328): `test_spawned_entity_validity.py` `leash_radius > 0` becomes `== 0`. The dormant leash code stays.

## Test Summary

R1, job q87 (kit `leash-r1/r1_kit_v1.sh` sha256 82bc665ec53e1500738f0b8c92ea1461fb548b3fd94af8f8507311cac18d36de, head c30251ecb, base 3699fa408), rc 0, no failed step, accepted by rpg-planner 2026-12-17.
- Positive control (certification goblin path): leash 10.0 to 0.0, state hash differs. Literal scan: head 0, base 3.
- Per-tick state hashes, 3 gate worlds x seeds 42/123/456 x 1000 ticks: all 9 equal.
- Reds by id, none from this change: `test_gate_validity_checks_fire_through_the_real_kernel.py::test_v5_fires_for_an_alive_entity_that_acts_outside_the_world_extent` and `test_kernel_run_output_stays_out_of_data_runs.py::test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs` pass alone on head and base; `test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry` fails on both arms in the scratch tree, and `generate_registry.py --check` is in sync in the worktree.
- 66 @slow tests, all with a result. Import contracts 17 kept, mypy 0 new, code health identical to base.
- After q87: ed904ca4d adds annotations and a docstring to the two spawn tests (accepted without a rerun); ruff against main shows no new row.
- Plan-stage design review not triggered: R1 deletes per-spawn tether numbers; no new durable record, field or shared mechanism (rpg-planner 2026-12-17).

## Files Changed

## Completion Summary
