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
A corpse records its body kind and faction, so an unknown body is no longer eaten by its own kind and a refused same-faction corpse is not scavenged

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P3

## Request Summary
Found in item 6 stage R2 (TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES, review finding 4): `tactical_rest.eat_at_corpse_in_place_update` eats a corpse whose dead entity record is gone (kind unknown), while `known_places._usable_carcass` refuses an unknown body. So a kind can eat its own once the dead record is gone. Also (R2 fresh-eyes review C1): the `own_faction` corpse taboo is enforced only when eating in place (tactical_rest.py:138); the scavenge path does not check it (`known_places._usable_carcass` checks the key only; `core_actions.corpse_meal` checks diet only), so a bandit_company person who refuses a same-faction goblin corpse in place will scavenge it. Not a regression (own_species holds at selection and in place; only own_faction is missing on the scavenge path, and `eat_at_hunger_corpse` routes to `corpse_meal`, which checks diet only, as at base). This also feeds the designer's post-M1 owner question: can a people-kind ever see a people body as food. R2 keeps the split, pins it and records a limits line (divergence 2.277).

## Scope
A corpse records the body kind and the faction it came from (a durable record plus a checkpoint change); `corpse_meal` and `_usable_carcass` (and the in-place site) then apply `refuses` to it. Plan-stage architecture review first.

## Out of Scope
The eats_own_kind field itself (R2).

## Acceptance Criteria
No site eats an own-kind corpse whose dead record is gone, and no site scavenges a corpse its food taboos (including own_faction) refuse; the pin on the current split is replaced.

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
The #1176 eat-point guard mirrors selection (kind taboos); widen both together when faction is visible at selection.

## Test Summary
None yet.

## Files Changed
None.

## Completion Summary
Open.

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Narrower: the own kind is refused while the dead body's record exists. Left: once that record is gone (`apply_plan.py`, `core_actions.py:134-136`, `tactical_rest.py:162-164`, `carcass.py:59-61`) its own kind can eat it.
