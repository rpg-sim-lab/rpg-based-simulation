---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-RENOWN-FROM-DEEDS-HAS-NO-READER-AT-DEATH
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-RENOWN-FROM-DEEDS-HAS-NO-READER-AT-DEATH

## Title
Renown from deeds has no reader at death: a death earns no posthumous fame, and a death is weighed by no deed record (ID-02)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R3

## Estimate
files 6; src 1-150; layers 2

## Request Summary
Filed by item 8 stage 8c (TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL). The four death readers that weighed a death by `payload["entity_role"] == "HERO"` were removed because nothing ever wrote that label (ID-02: what a hero is comes from the work done, not a label). That leaves no reader that makes a death count more because of what the dead did.

## Scope
Decide and build how a death is weighed by the deeds on record (for example the dead subject's `quest_completed` entries in the ledger), so that fame, chronicle significance, culture and belief origin can read it. Decide first whether it is wanted at all; the core focus is the fantasy-RPG loop (leveling, progression, strategy, combat), not narrative derivers.

## Out of Scope
Re-adding any role-label reader. Item 8 stages other than 8c.

## Acceptance Criteria
- A decision (build or decline) recorded by rpg-planner.
- If built: a typed deed record is the source, never a payload label; tests show a death with deeds weighs more than one without, and a label alone adds nothing.

## Related Tickets
- TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Related Docs
- docs/mechanics/05_world_evolution.md (the Known gap line in the fame source-events section)

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ (plan.md section 8c)

## Related Code Areas
src/domains/{chronicle,culture,fame,belief_institution}/

## Assumptions / Open Questions
Whether posthumous renown is wanted before the RPG-core layers.

## Durable state, lifecycle and clocks
None yet; a built version would read the ledger's existing typed entries.

## Problem
A death earns no fame and weighs no more for what the dead did.

## Approach
Decide first; if built, read deed entries from the ledger.

## Revert Path
Not applicable (a filed gap).

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
