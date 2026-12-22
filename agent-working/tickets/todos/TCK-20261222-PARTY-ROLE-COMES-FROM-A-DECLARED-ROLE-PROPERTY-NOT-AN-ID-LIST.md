---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST
phase: open
date: 2026-12-22
tags: []
---

# TCK-20261222-PARTY-ROLE-COMES-FROM-A-DECLARED-ROLE-PROPERTY-NOT-AN-ID-LIST

## Title
A body's party role comes from a property its role declares, not from a list of ids in code

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R2

## Estimate
files 6; src 1-150; layers 2

## Request Summary
`PartyCompositionScorer.infer_party_role` (`src/systems/social_systems/party_composition.py`) maps the occupation label to TANK, HEALER, DPS or SUPPORT through id lists in code. An id missing from the lists falls to the personality fallback: `shopkeeper` is missing, so a citizen that becomes a shopkeeper stops counting as SUPPORT now that a job change writes the label (TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION, divergence 2.281). rpg-planner ruled on 2026-12-22 not to add the name there, and to file this ticket (item 6 family).

## Scope
- An optional party-role property on `RoleDefinition`, declared in `data/content/social/roles.yaml`.
- `infer_party_role` reads it through the warmed catalog; the personality fallback stays for a body whose role declares none.
- The id lists are removed.

## Out of Scope
The scoring weights and the fallback thresholds. The occupation writer (stage 8a).

## Acceptance Criteria
- [ ] No occupation id is matched in `party_composition.py`.
- [ ] Every id in today's lists that exists in the catalog keeps its party role, or its change is listed and ruled on.
- [ ] `shopkeeper` has a declared party role.

## Related Tickets
- TCK-20261222-M1-ITEM-8-STAGE-8A-A-JOB-CHANGE-WRITES-THE-OCCUPATION
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (item 6)

## Related Docs
- docs/guidelines/intentional_divergences.md 2.281
- docs/mechanics/01_entity_anatomy.md (Identity Fields)

## Related Stored Artifacts
None.

## Related Code Areas
src/systems/social_systems/party_composition.py, src/content/schema.py, data/content/social/roles.yaml

## Assumptions / Open Questions
Which party role `shopkeeper` declares is rpg-planner's call. HERO-type ids pick TANK or DPS by bravery today, so the property needs a way to say that.

## Durable state, lifecycle and clocks
None: a catalog property read when a party is scored.

## Problem
A role id list in code decides what a body is good for in a party, so a new or renamed role is silently misread.

## Approach
Declare the property on the role and read it, as `guild_affinity` and `open_job` are read.

## Revert Path
Revert the PR; no saved state changes.

## Implementation Notes
None yet.

## Test Summary
None yet.

## Files Changed
None.

## Completion Summary
Open.
