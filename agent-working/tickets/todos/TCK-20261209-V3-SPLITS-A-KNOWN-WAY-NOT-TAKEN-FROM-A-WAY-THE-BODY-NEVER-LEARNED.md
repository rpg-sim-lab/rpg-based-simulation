---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261209-V3-SPLITS-A-KNOWN-WAY-NOT-TAKEN-FROM-A-WAY-THE-BODY-NEVER-LEARNED
phase: open
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-V3-SPLITS-A-KNOWN-WAY-NOT-TAKEN-FROM-A-WAY-THE-BODY-NEVER-LEARNED

## Title
Gate check V3 (starvation beside an open way) splits a known way not taken, an unknown way within perception, and an unknown way beyond perception

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P3

## Request Summary
Found by the S2a final sweep. The two V3 integration tests in test_gate_validity_checks_fire_through_the_real_kernel.py record 0 violations on head 0a411e039 (lane A, s2a_owner_test_items_v2.md block C, sha 3ae27702).

V3 judges ways on the TRUE map (starvation_record._judged_ways → ways_in_reach). Since S2a, bodies act only on places they KNOW. Ruled by rpg-designer on 2026-12-09: V3's meaning has to change, as its own ticket, not a fixture dodge. Its three classes:
- a KNOWN open way not taken: a decision defect (hard);
- an UNKNOWN way within the body's perception reach (the gate would perceive it): a learning defect (hard);
- an unknown way beyond perception: honest, an info count only.
Until this lands, seeding the inn as known is the right fixture for the two tests, but only after a run shows why they read 0 with the inn 1 tile away (S2a owner bundle).

Filed by rpg-planner on 2026-12-09.

## Scope
1. The starvation record and V3 classify each way in reach into the three classes, using the body's known places and the perception gate (no new sense rule).
2. The gate reads: the hard fail stays for classes 1 and 2; class 3 is an info row.
3. Tests: a real-kernel positive for each class, built through the kernel (the 2026-10-19 rule: a green that cannot go red is not evidence).
4. Gate docs, Bible 04 limits, the parity ledger and the rpg_gate known list, in the same change.

## Out of Scope
- S2a's fixture asks for the two existing tests.

## Acceptance Criteria
- Each class has a real-kernel positive that goes red when it should.
- Gate-world V3 counts are reported per class on the 3 gate worlds against the S2a landing head.
- Gate threshold or known-list changes are owner asks.

## Related Tickets
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a)
- TCK-20261019-GATE-VALIDITY-CHECKS-FIRE-THROUGH-THE-REAL-KERNEL-AND-V3-SEES-EVERY-STARVATION-DEATH
- TCK-20261009-A-STARVATION-DEATH-RECORDS-THE-WAYS-IN-REACH-AND-THE-WAYS-TRIED-M0-GATE-H6

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- /mnt/data2/rpg-measure/known-places/s2a_owner_test_items_v2.md (block C)

## Related Code Areas
- starvation_record (_judged_ways), ways.py (ways_in_reach), the gate validity checks, src/engine/known_places.py, src/world/perception/gate.py

## Assumptions / Open Questions
- Module paths are named from lane A's read; re-check them at plan time.
- Runs need an S9 and pushes an S10.

## Durable state, lifecycle and clocks
The starvation record gains a typed class per way; named in plan.md.

## Problem
V3 calls any way on the true map an untried way, while bodies can only use ways they know.

## Approach
Classify each way as known, perceivable-unknown or beyond, with real-kernel positives.

## Revert Path
Revert the commit.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P3.** Splits a gate report row; no body changes, and a gate change is an owner ask. Keep in mind: The split "known but not taken / never learned" helps the 89-bodies trace.

## Test Summary

## Files Changed

## Completion Summary
