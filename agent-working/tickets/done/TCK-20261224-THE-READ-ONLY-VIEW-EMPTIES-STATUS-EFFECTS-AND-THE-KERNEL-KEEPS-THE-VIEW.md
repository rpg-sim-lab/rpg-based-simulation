---
status: historical
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW

## Title
The read-only view empties a body's status effects, and the kernel keeps the view

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 3; src 0-50; layers 1

## Request Summary
Found while fixing the lost `territory_maturity` (TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY).

## Scope
- `EntityState.to_readonly()` (src/core/state.py) rebuilds the combat component with `status_effects=[]` when `wounds` or `scars` is still a list ("not carried, as before this rewrite").
- `AuthoritativeState.to_readonly()` writes the rebuilt bodies into its own `entities`, and the kernel calls it each tick before collection, so the effects are lost from the world, not only from a worker's view.
- Carry the effects (as a tuple), and remove the exclusion in tests/unit/core/test_rebuilt_components_keep_every_field.py.

## Out of Scope
The bounded `timeline` deque, which the same rebuild replaces with an empty one (an observability field, not an init field).

## Acceptance Criteria
1. A body with a status effect and list `wounds` keeps the effect through a kernel tick.
2. The guard test has no excluded field.

## Related Tickets
TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
src/core/state.py; src/engine/patches.py (StatusEffectPatch).

## Assumptions / Open Questions
- Trigger: a body that has status effects while its `wounds` or `scars` is a list, which is a freshly built body or one loaded with lists.
- Default world (inspected, not run): nothing under src/ creates a status-effect update today, so a default world cannot hit it. Whether a loaded checkpoint yields lists was not checked.

## Durable state, lifecycle and clocks
`CombatComponent.status_effects` is durable; no new state.

## Problem
A rebuild meant for reading drops durable state.

## Approach
Carry the field through the rebuild.

Covers: every component `EntityState.to_readonly()` rebuilds; the guard test fills each init field from the dataclass list and excludes none.

## Revert Path
Revert the PR.

## Implementation Notes
The rebuild now passes `status_effects` as a tuple. Nothing under `src/` creates a status effect today, so no default world changes and no state hash moves. A body that does hold one (from a test or a loaded state) now keeps it, and the readers that stop a frozen or stunned body apply to it.

## Test Summary
`tests/mechanic_scenarios/test_a_status_effect_survives_a_kernel_tick.py` (real kernel, default flags; two triggers, a list of wounds and a list of scars; control: both already tuples) fails on the old line and passes now. The guard test excludes no field. With `tests/unit/core` and `tests/architecture`: 959 passed. mypy and the health check pass.

## Files Changed
src/core/state.py; tests/unit/core/test_rebuilt_components_keep_every_field.py; tests/mechanic_scenarios/test_a_status_effect_survives_a_kernel_tick.py.

## Completion Summary
The read-only view keeps a body's status effects. Both acceptance criteria are met.
