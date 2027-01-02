---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-SKILL-PROFILES-NOBODY-READS-GO
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-THE-SKILL-PROFILES-NOBODY-READS-GO

## Title
The skill profiles that nobody reads are removed

## Status
OPEN

## Tier
hotfix

## Type
refactor

## Priority
P3

## Request Summary
Every archetype names a skill profile, and a data file lists skills for each profile. No creature gets a skill from them: a body's first skills come from its kind and its archetype's starting skills. The content table says so itself: the compile context carries only the profile's id. The rows look like game rules and mislead whoever reads the data.

## Scope
1. The data family of skill profiles, the field that names one in an archetype, and the code that loads, resolves and hands on the id are removed.
2. Stored compile contexts that still hold the id load as before; the worlds are regenerated.
3. The content table and the documents that name the family follow.

## Out of Scope
Which skills a kind or an archetype begins with.

## Acceptance Criteria
- No row, field or code names a skill profile; a stored context with the old id still loads.
- The state hash of a daily world is the same before and after.

## Related Tickets
- TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK (may ride with it)

## Related Docs
- docs/mechanics/content_usage_matrix.md

## Related Stored Artifacts
None.

## Related Code Areas
The content repository, resolver, schema and profile lookups; the archetype rows.

## Assumptions / Open Questions
- Read in the code on the strike branch; nothing was run.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
