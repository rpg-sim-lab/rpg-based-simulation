---
status: active
layer: mechanics
authority: P1
audience: agent
ticket_id: TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE
phase: open
date: 2026-12-22
tags: [documentation]
---

# TCK-20261222-DOCS-AND-PARITY-STILL-DESCRIBE-THE-RETIRED-HUMANOID-REPRODUCTION-PATH-AS-LIVE

## Title
Docs and parity entries still describe the retired humanoid reproduction path as live

## Status
OPEN

## Tier
standard

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
`src/world/reproduction_humanoid.py` (`HumanoidReproductionService`) was retired by TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND; `src/world/births.py` (`BirthService`) replaces it. Docs and parity entries still state it as live. Filed by rpg-planner-ubuntu's ruling during R3b, 2026-12-22.

## Scope
Restate each place against `src/world/births.py`, and check that every test cited by a touched parity entry exists.
- `docs/mechanics/05_world_evolution.md` lines 346, 536, 539, 542
- `docs/mechanics/04_strategic_cognition.md` line 1224
- `docs/parity_ledger/world_dynamics.yaml`: WORLD-122 `text` and `v2_evidence`, and the entry at line 2052
- `docs/parity_ledger/social_narrative.yaml` line 4075
- `docs/parity_ledger/strategic_cognition.yaml` lines 4272-4295, including a `test_path` into the deleted `test_reproduction_humanoid_cadence.py`
- `docs/parity_ledger/substrate.yaml` line 5283
- `docs/parity_ledger/world_dynamics.yaml`: WORLD-120, whose two cited nodes are in `tests/unit/world/test_natural_creature_reproduction.py`, deleted in #1019 (6331ff211); restate the row against `src/world/births.py`

Line numbers are as of the R3b branch on 2026-12-22.

## Out of Scope
Any change under `src/` or `tests/`. Archived docs. `registries/mechanisms.yaml`, which already records the replacement.

## Acceptance Criteria
- No current-behaviour statement in `docs/mechanics/` or `docs/parity_ledger/` names the retired module, service, cadence field or flag as live (history notes may name them as retired).
- Every `test_path` of a touched entry names a test that exists.

## Related Tickets
TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND; TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED

## Related Docs
`docs/mechanics/05_world_evolution.md`

## Related Stored Artifacts
None.

## Related Code Areas
`src/world/births.py`

## Assumptions / Open Questions
Where no births-system statement corresponds to a retired one, the text is marked retired rather than invented.

## Durable state, lifecycle and clocks
None: documentation only.

## Problem
The Bible and parity ledger describe a module, a 200-tick cadence and a feature flag that no longer exist.

## Approach
Rewrite each statement from the births code, then check the cited tests by name.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
