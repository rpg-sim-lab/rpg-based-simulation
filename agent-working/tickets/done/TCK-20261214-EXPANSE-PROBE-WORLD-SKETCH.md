---
status: historical
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261214-EXPANSE-PROBE-WORLD-SKETCH
phase: done
date: 2026-12-14
tags: []
---

# TCK-20261214-EXPANSE-PROBE-WORLD-SKETCH

## Title
Paper sketch of the large "expanse" probe world for after milestone 1

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Owner direction #1093 7685569519: bigger worlds come after M1, starting with one large expanse probe world. lead-planner-u24 asked
rpg-designer for a paper sketch (no runs, no host time, no src or data change), committed on a fresh branch with its own ticket,
riding the next rpg-track PR as a doc-only change.

## Scope
- New design doc docs/plans/systemic_world/expanse_probe_world_sketch.md: size and population against frontier_living_world,
  layout, raids as journeys, reasons for ambition, four measurements, build stages, risks, three owner questions.

## Out of Scope
- Any world data, module, src or test change; any run. Building the world is a later ticket after M1.
- The three owner questions (full vs half size, before or after B1, camps and per-town prices): asked via the lead when the probe is
  scheduled.

## Acceptance Criteria
- The doc exists with valid frontmatter and cites the owner direction.
- No file outside the doc (and ticket bookkeeping) changes.

## Related Tickets
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT (raid distance question)

## Related Docs
- docs/plans/systemic_world/roadmap.md
- docs/plans/systemic_world/cognition_milestone_design.md (B1 ambition model)

## Related Stored Artifacts
None.

## Related Code Areas
None (doc only).

## Assumptions / Open Questions
- Facts about today's worlds were read at origin/main f18814fbc (INSPECTED, not executed).
- Measurement 1 keeps the known-vs-pursued split (lead, 2026-12-14).

## Durable state, lifecycle and clocks
N/A: a design sketch doc only; no code or state changes.

## Problem
The expanse probe world planned after M1 had no written sketch to scope it from.

## Approach
One plan doc, docs/plans/systemic_world/expanse_probe_world_sketch.md, by rpg-designer; its open owner questions go to the lead when the probe is scheduled.

## Revert Path
Revert the doc commit.

## Implementation Notes
Branch expanse-probe-world-sketch at 84d4139ba (parent 5f3a0d0f1), doc sha256 1cb4f0fc77f7f96c. Committed by rpg-designer without a
checkout (the designer worktree holds untracked monitoring shards), so the commit carries no monitoring shard.

## Test Summary
Doc only: tools/validate_frontmatter.py passes on the doc.

## Files Changed
- docs/plans/systemic_world/expanse_probe_world_sketch.md (new)

## Completion Summary
Doc-only sketch landed on rpg-planner-tickets-13 (rides the rpg-planner tickets PR). No src, data or test change; frontmatter valid. The three owner questions stay open until the probe is scheduled after M1.
