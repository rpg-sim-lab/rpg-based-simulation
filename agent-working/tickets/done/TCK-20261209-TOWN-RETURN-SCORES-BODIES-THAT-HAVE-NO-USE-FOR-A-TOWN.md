---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN
phase: done
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN

## Title
TOWN_RETURN scores every body, so a wild grazer walks to a town it cannot use

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
Found by S2a trace v9 (#1045 7539757811; lane A executed it on m1-known-places-carcass-usability 0a85e48a1, and rpg-planner read the outputs). In the graze_far scene a small_plant_eater, held by TOO_DARK at night, took a hunger-escalated town_return project and walked 55 tiles to the town centre. At dawn it searched from the town, 68 tiles from its food.

Cause (inspected): TownScorer (src/ai/goals/scorers.py:176-195) scores (sleep_debt + hunger)/2 + inventory fullness + low hp for ANY body, with no property gate and no reach limit, and targets state.town_center. This leak predates S2a.

Designer rule (rpg-designer, `.claude/handover/drafts/rpg-designer-s2a-look-near-first-ruling-v2.md`, sha256 7ed44ebcecb7c078833716b8d7e0ae4155da84ba2f14eab4886066f9ef622f76, §2): TOWN_RETURN applies only to a body that has a use for town services, by property: it keeps coin, or its home lies in a settlement region. No kind list and no person class (owner 11-22).

Filed by rpg-planner on 2026-12-09.

## Scope
Widened 2026-12-25 (rpg-designer's ruling, dispatched by rpg-planner): the guild visit is gated too, and TOWN_RETURN also needs a town that is not held against the body. Lands before #1352. Per #1093 8024911069 the per-day hunger rows and paired run below are replaced by CI, one real-kernel scenario and one review.

1. A property gate in TownScorer: utility is 0 (or the scorer abstains) unless the body keeps coin (the existing coin-keeping trait or property) or its home position lies in a settlement region (is_settlement). The exact predicates are read from the code at plan time and named in plan.md.
2. Tests:
   - a wild plant-eater (no coin, no settlement home) at hunger 90 gets no TOWN_RETURN;
   - a coin keeper gets it as today;
   - a body homed in a settlement but keeping no coin gets it;
   - one test per property, with no kind name in any of them.
3. Bible 04 (goal hierarchy), the parity ledger, intentional_divergences and mechanisms.yaml (if TOWN_RETURN has an entry) in the same change.
4. After it lands, S2a's graze_far dawn-resume kernel assertion is switched back on (it is recorded as a known red that cites this ticket).

## Out of Scope
- The outbid threshold (TCK-20261020-TOWN-RETURN-OUTBIDS-AN-ESCALATED-NEED-UNTIL-ABOUT-95).
- Project completion on arrival (TCK-20261120-A-TOWN-RETURN-PROJECT-NEVER-COMPLETES-WHEN-ITS-TARGET-IS-REACHED).
- The town_center sentinel (TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT).
- Any reach limit on TownScorer.

## Acceptance Criteria
- A body with no coin and no settlement home never takes TOWN_RETURN (unit tests plus one kernel scene).
- Coin keepers and settlement-homed bodies behave as before (the existing TownScorer tests pass unchanged, or each change is an owner ask).
- The gate-world hunger and starvation rows (the 11-19 per-day rule) show no rise. Goal-share movement is reported against the A2 baseline.
- Test-expectation and pin changes are listed and approved by the owner before they land.

## Related Tickets
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a, branch m1-known-places-carcass-usability; its graze_far dawn-resume check waits on this)
- TCK-20261020-TOWN-RETURN-OUTBIDS-AN-ESCALATED-NEED-UNTIL-ABOUT-95
- TCK-20261120-A-TOWN-RETURN-PROJECT-NEVER-COMPLETES-WHEN-ITS-TARGET-IS-REACHED
- TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md

## Related Stored Artifacts
- Trace v9 outputs: /mnt/data2/rpg-measure/known-places/s2a_diag_v9/ (graze_far)

## Related Code Areas
- src/ai/goals/scorers.py (TownScorer), src/engine/search_cells.py (is_settlement), the coin-keeping trait reader

## Assumptions / Open Questions
- Which coin property is canonical (trait keeps_coin_and_trades vs inventory gold): read at plan time.
- Line numbers are from 0a85e48a1; re-check them at plan time.
- Runs need an S9 and pushes an S10.

## Durable state, lifecycle and clocks
No new durable state. An existing town_return project on a body that loses its use for town follows the current project lifecycle.

## Problem
Wild kinds walk to towns they cannot use whenever they are hungry or tired, which pulls them away from their food.

## Approach
A property gate in TownScorer, by the designer's rule, with tests per property.

## Revert Path
Revert the single scorer commit.

## Implementation Notes
`held_against` (src/engine/serves.py) is the one holder test, read by `serves` and by the town return. The guild visit uses `nearest_building(.., accept=)` with the rule `functional and serves`, not `nearest_serving`: same pick as `nearest_serving` for one serving hall, the same distance and tie order as before, and no second true-map read site. The one change in pick: a non-functional hall was visited before and is not now.
Limits:
- A body with no coin whose home lies in a settlement (a wild body placed inside a town region keeps that tile as home) is still scored for the town return. The guild visit is not offered to it.
- A retreat and the blocker fallback still name the town centre for every kind (TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT).

Left for the milestone (#1093 8024911069): the intentional_divergences entry and the parity ledger row.
Worlds whose hall or town region has no holder: none. All 25 worlds read from their resolved data: every town region and every town hall's region is held by TOWN_COUNCIL; five worlds have no town hall.

## Test Summary
Not run locally (no host job); CI is the verdict. New scenario `test_only_a_body_a_town_serves_walks_there_for_the_guild.py` and unit file `test_a_town_return_needs_a_town_that_serves_the_body.py`. Two existing tests give their hand-built body a kind that keeps coin (`test_guild_need_scorer.py`, `test_town_scorer_bridge`). The graze-night row's old cause is gone; it stays a strict expected failure for a second cause, TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST (probe q579). Local: mypy, import contracts, code health and the lookup allowlist scan are clean.

## Files Changed
src/engine/serves.py, src/engine/spatial_query.py, src/ai/goals/scorers.py, docs/mechanics/04_strategic_cognition.md, tests (two new, three changed)

## Completion Summary
A body that keeps no coin and has no home in a settlement is not drawn to a town; a body the holder is hostile to is not drawn to its town or hall; townspeople still visit.
