---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
phase: inprogress
date: 2027-01-01
tags: []
---

# TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR

## Title
A body mends its worn gear, and mending takes time

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Taken out of TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME. Gear wears out in play, and nothing makes a body mend it: no goal asks for a repair. The price is wrong too: a broken rusted sword costs more to mend than a new one. Lengths are values (#1093 8171370268), a deal is settled at its end (8173992764). Design: rpg-designer, 2027-01-01, first values.

## Scope
1. Repair is a row of the action record: 40 ticks, no attribute, no stamina price, stopped by a hard hit, nothing kept. The customer stands at the smith for it; with a kit it is done anywhere no enemy in reach acts, for one kit.
2. One repair mends all worn pieces as far as the coin goes: the weapon first, then the most worn; a piece may be mended in part. Nothing payable: refused, with the reason "no coin". What is worn at the end is mended and charged.
3. A full mend costs half of the piece's base value, a part its share, at least 1 coin in all. Both numbers are content. An intended divergence.
4. Mending is a second way of the gear goal (`mend`), not a new goal: offered when a worn piece is at durability 50 or less and the body can pay to above 50 or carries a kit. Bids as for buying; the gain is the piece's worth times its missing share.

## Out of Scope
Crafting; a smith's practice; leaving a thing at the smith; what a body strikes with while its weapon is broken.

## Acceptance Criteria
- Real kernel, default flags, a guard and an adventurer with an iron sword at 30: each walks to the smith, stands for 40 ticks, the sword is at 100, and its purse has exactly 28 coins less and the smith's 28 more.
- Controls: a sword at 60 stays; no coin, it stays; a hard hit at tick 20 leaves sword and purses unchanged; a rusted sword at 0 costs 5.
- Every length, price and limit is a value; a wrong one stops the load and names the row.
- Watch: mended pieces a day, pieces at 0 in use. Wrong if: a body goes to the smith twice within a day for the same piece without having fought.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE (first: same files)
- TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME/ (steps 1 and 3 of that plan; this ticket gets its own plan before it starts)

## Related Code Areas
the action record; repair; the gear goal

## Assumptions / Open Questions
None for the owner.

## Implementation Notes
Steps 1 and 2 of the plan are built; nothing changes in play.
- Step 1: `ActionRequest` (sort, target, `what`) in `body_actions.py` replaces `requested_target` and `_sort_at`; `find`, `refuse` and `plan` get the whole request. `TargetSort.SELF` added. The action record already saved `what`, so no saved field is new.
- Step 2: sort `mend` and row `repair`, the row value `not_begun`, the one-record family `mend_settings`, the item field `used_by_action` (`use_kind` says a kind of use, not an action row), the worn-piece list and the sum (`engine/mending.py`).
- `engine/mending.py` is bound to no mechanism: none holds `engine/repair.py`. The pinned count of unbound files goes from 303 to 304.
- `CatalogRepository` was at the code health class-length limit; the fingerprint is now a module-level function, same hash.

## Files Changed
- `src/core/action_record.py`, `src/core/equipment.py`
- `src/engine/pipeline_phases/body_actions.py`, `src/engine/mending.py`
- `src/content/action_schema.py`, `action_checks.py`, `actions.py`, `repository.py`, `schema.py`, `matrix_settings.py`
- `data/content/actions/action_rows.yaml`, `mend_settings.yaml`, `data/content/world/items.yaml`
- `docs/mechanics/content_usage_matrix.md`
- `tests/unit/engine/test_body_actions.py`, `test_mending.py`, `test_true_map_place_lookups_have_an_allowlist.py`, `tests/unit/content/test_mend_settings.py`, `tests/unit/tools/test_mechanism_registry_completeness_check.py`
