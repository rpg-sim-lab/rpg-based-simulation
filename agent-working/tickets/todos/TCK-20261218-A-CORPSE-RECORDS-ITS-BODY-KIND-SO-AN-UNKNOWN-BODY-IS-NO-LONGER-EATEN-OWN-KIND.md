---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND
phase: open
date: 2026-12-18
tags: []
---

# TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND

## Title
A corpse records its body kind, so a body whose dead record is gone is no longer eaten by its own kind

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P3

## Request Summary
Found in item 6 stage R2 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES, review finding 4): `tactical_rest.eat_at_corpse_in_place_update` eats a corpse whose dead entity record is gone (kind unknown), while `known_places._usable_carcass` refuses an unknown body. So a kind can eat its own once the dead record is gone. R2 keeps the split, pins it and records a limits line (divergence 2.277).

## Scope
A corpse records the body kind it came from (a durable record plus a checkpoint change); both sites then read it. Plan-stage architecture review first.

## Out of Scope
The eats_own_kind field itself (R2).

## Acceptance Criteria
No site eats an own-kind corpse whose dead record is gone; the pin on the current split is replaced.

## Related Tickets
TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES

## Related Docs
docs/guidelines/intentional_divergences.md 2.107, 2.277

## Related Stored Artifacts
None.

## Related Code Areas
src/engine/tactical_rest.py, src/engine/known_places.py, the corpse record in src/core/state.py

## Assumptions / Open Questions
Needs a durable record and a checkpoint change, so a plan-stage design review comes first.

## Durable state, lifecycle and clocks
A new corpse field; lifecycle follows the corpse. To be designed.

## Implementation Notes
None yet.

## Test Summary
None yet.

## Files Changed
None.

## Completion Summary
Open.
