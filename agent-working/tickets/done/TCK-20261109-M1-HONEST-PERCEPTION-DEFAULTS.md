---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS

## Title
Each kind perceives by its own senses, and signals follow the body

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1: "Honest perception defaults (each kind's own senses; signals follow the body)."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Each kind's senses are declared in content.
2. Perception reads those declarations, and what a body gives off follows the body.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- Perception has no kind-name or role branch. MET for the live gate (test_perception_modules_read_no_kind); one branch remains in the parked chain, src/domains/perception/filter.py:84 (signal.kind == HERO/MONSTER), no src caller outside its package: v1 disclosure D11, an item 6 R3 row (item 8 lists it).
- A content-declared sense change alters what is perceived, shown by a test. MET by the children: same signal and distance, the kinds differ by their declared profiles (human without night_vision against goblin and troll; scent, vibration and magic rows in tests/unit/world/test_sense_perception_gate.py). They compare kinds by profile, not one body before and after.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change. MET at this close: STRAT-353 and STRAT-360 read `missing` although both children were done; flipped to verified with their evidence (201 tests green together, planner_close/strat353_360.junit.xml 215030b4; rpg-designer 42ba67f0, fc0a6105, 52d4175e).

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
src/strategy/ and perception code, content schemas

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Durable state, lifecycle and clocks
- None; children only.

## Problem
Milestone 1 item 3 was split into two children (02a, 02b); both landed and this parent was left open.

## Approach
Check the three criteria against the children (rpg-designer, 2026-12-01), correct the two ledger rows, close.

## Revert Path
Revert the closing commit.

## Implementation Notes
Split by the designer (2026-11-17) into two children: TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY (02a: senses, signals, night, gate error) and TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (02b: perceived_neighbours migration, observable intent). This parent closes with 02b's PR.

## Test Summary
201 tests of the children and the two ledger rows green together on main 86cf91782 plus this branch (no code changed here).

## Files Changed
docs/parity_ledger/strategic_cognition.yaml (STRAT-353, STRAT-360), the 02b ticket text, this ticket.

## Completion Summary
Closed as done by its children: TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY (02a) and TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (02b). Known limits stated in the criteria above.
