---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261207-KNOWN-PLACES-IS-IMPORTED-LAZILY-BY-BIRTHS-AND-THE-COMPILER-THROUGH-AN-ENGINE-CYCLE
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-KNOWN-PLACES-IS-IMPORTED-LAZILY-BY-BIRTHS-AND-THE-COMPILER-THROUGH-AN-ENGINE-CYCLE

## Title
births.py and the world compiler import src.engine.known_places lazily, because a module-level import would close an engine import cycle

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner as the retiring ticket for the code-health ceiling raises taken in M1 item 4 S1 (TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES; lane A's chain on e80a08881, executed). Under the ceiling-raise rule, each raise names a ticket that brings the value back under, and this is that ticket.

The cycles, as lane A traced them by a static import read:
- **births:** known_places → core.updates → engine.intent.action_intent → engine.domain.action_router → engine.work_shift → engine.work_wake → engine.perceived_neighbours → engine.cognition → engine.world_dynamics → world.births → known_places.
- **compiler:** the same chain from engine.world_dynamics → domains.world_emergence → … → quest_grammar → worldbuilding → worldbuilding.compiler → known_places.

## Scope
- Break the cycle at its weakest edge. Candidates:
  - the starting-knowledge function (starting_places) moves to a module that does not import core.updates;
  - or engine.world_dynamics stops importing world.births at module level, through the engine step registry in TCK-20261119-AN-ENGINE-STEP-REGISTRY-RETIRES-THE-PIPELINE-IMPORT-OF-THE-RISEN-SYSTEM.
- Then births.py and compiler.py import it at the top.

Rows this ticket retires (as measured in S1):
- src/world/births.py PLC0415 (new row, value 1);
- src/worldbuilding/compiler.py PLC0415 (3 > 2).
- Second raise for the same import (PR #1081 CI, owner #1045 7477259547): the `Registry layer order` import contract in codebase/structure/importlinter.toml gains the ignore_imports line `src.worldbuilding.compiler -> src.engine.known_places`. This ticket retires both: the PLC0415 ceilings and this contract exception.

## Out of Scope
- Any behaviour change.

## Acceptance Criteria
- No lazy import of src.engine.known_places remains.
- The two ceiling rows go back to their pre-S1 values (births none; compiler 2).
- tests/architecture and the unit tests of births and the compiler pass.

## Related Tickets
- TCK-20261206-SUBJECTS-REMEMBER-THE-PLACES-THEY-PERCEIVE-AS-TYPED-KNOWN-PLACES
- TCK-20261119-AN-ENGINE-STEP-REGISTRY-RETIRES-THE-PIPELINE-IMPORT-OF-THE-RISEN-SYSTEM
- TCK-20261203-PATCHES-PY-IS-TOO-LONG-FOR-A-NEW-PATCH-CLASS-AND-THE-FIGHT-PATCH-IMPORT-IS-A-CYCLE (same shape)

## Related Docs
- docs/engine/kernel.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/known_places.py, src/world/births.py, src/worldbuilding/compiler.py, src/engine/world_dynamics.py

## Assumptions / Open Questions
- The cycle paths are lane A's static read on e80a08881. Re-trace before acting.

## Durable state, lifecycle and clocks
None. This is an import-structure change only.

## Problem
Two lazy imports of known_places exist only to dodge an engine import cycle.

## Approach
Cut the cycle at one edge, then import at the top.

## Revert Path
Revert the commit; the lazy imports come back.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
