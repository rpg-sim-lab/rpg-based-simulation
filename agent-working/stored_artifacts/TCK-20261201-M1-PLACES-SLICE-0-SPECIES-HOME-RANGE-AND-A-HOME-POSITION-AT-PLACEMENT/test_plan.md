---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT
artifact_type: test_plan
tags: []
---

# Test plan

Written by rpg-implementer, 2026-12-01; NOTHING RUN. New: tests/unit/content/test_species_home_range.py. Also to run after the build: tests/unit/content (kind properties, catalog fingerprint users), tests/unit/entities/test_newborn_build.py, tests/unit/core/test_rpg_depth.py, tests/unit/ai/test_way_in_range.py, tests/architecture, tests/mechanic_scenarios, then the targeted state-hash comparison (compile each gate world on main and on the branch; the canonical dict differs only in navigation.home_position of the homed bodies; report which pins contain a homed body).

## Proof Plan
- level: unit, plus a compile-level check of the three gate worlds.
- proof kind: regression and silent-ness (decision readers return the same with leash 0), red first on a scratch copy of main for the new file.
- oracle source: Item 6 stage R1 text, owner #715 7280814649, designer b5594205.
- expected effect: homed bodies carry home_position = placement tile; no decision moves.
- selected commands: pytest on the files above (marker filter: not slow and not extra_slow); mypy, make code-health, make import-contracts.

## Written at close
Written at close, 2026-12-02: the plan above was written 2026-12-01 with nothing run. What was run, and what was not (G1 to G3, the final unit_tools and drift run), is in the ticket's Test Summary and Completion Summary.
