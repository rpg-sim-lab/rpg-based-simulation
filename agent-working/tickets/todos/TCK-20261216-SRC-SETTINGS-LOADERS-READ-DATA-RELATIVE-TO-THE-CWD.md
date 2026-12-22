---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261216-SRC-SETTINGS-LOADERS-READ-DATA-RELATIVE-TO-THE-CWD
phase: open
date: 2026-12-16
tags: []
---

# TCK-20261216-SRC-SETTINGS-LOADERS-READ-DATA-RELATIVE-TO-THE-CWD

## Title
src settings loaders read data/ relative to the current directory

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 12; src 1-50; layers 2

## Request Summary
Found by rpg-implementer-ubuntu during the PR #1141 fix round (2026-12-16). Run from any directory other than the repo root, `tests/integration/worldassembly/test_identity_defaults_unchanged_at_t0.py` still fails, now inside `src/content/perception_settings.py`, after the test anchored its own `data/worlds` path. The cause is that ten module constants in `src/` name a `data/...` path relative to the current directory.

## Scope
- Resolve these ten defaults against the repo root, the same way in all ten: `src/content/{perception,interruption,pursuit,activity,blocker,navigation_experience,progression,wayround}_settings.py`, `src/engine/engagement_hold.py:20`, `src/worldbuilding/repository.py:12` (`DEFAULT_WORLDS_ROOT`).
- An explicit path a caller passes keeps working unchanged.
- One test loads each settings file with the cwd set to `tmp_path`.

## Out of Scope
- The `config/` reads at `src/engine/kernel.py:248` and `src/simulation_quality/worker.py:67`, and the image contents question. Those belong to the 2026-10-08 handoff (`docs/plans/codebase_health/handoffs/handoff_to_rpg.md`, "the backend image may not find repo files").
- `Path(__file__)` reads of files outside `src/` and `data/`.

## Acceptance Criteria
- All ten settings defaults load with the cwd outside the repo.
- The t0 identity test passes from another cwd.
- Simulation hashes do not change, because only path resolution changes.

## Related Tickets
- TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION (where it was found; PR #1141)

## Related Docs
- docs/plans/codebase_health/handoffs/handoff_to_rpg.md (2026-10-08 relative-path update)

## Related Stored Artifacts
- none

## Related Code Areas
- src/content/*_settings.py, src/engine/engagement_hold.py, src/worldbuilding/repository.py

## Assumptions / Open Questions
- In the backend image `/app` is the working directory, and `data/` is copied there, so the image works today. The fix must keep that, and must not depend on `__file__` reaching outside the package in a way the image lacks.

## Durable state, lifecycle and clocks
None. These are read-only content loads.

## Problem
Settings defaults are cwd-relative strings, so a run or test started outside the repo root fails with FileNotFoundError.

## Approach
One shared repo-root resolver for `data/`, used by the ten defaults.

## Revert Path
Revert the commit. The defaults go back to cwd-relative strings.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
