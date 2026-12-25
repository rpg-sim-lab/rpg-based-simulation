---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-IMPORTLINTER-COMMENT-NAMES-THE-RENAMED-OFF-MODE-TEST
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-IMPORTLINTER-COMMENT-NAMES-THE-RENAMED-OFF-MODE-TEST

## Title
The import-linter comment names the renamed off-mode test

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
Testing's #1292 renamed the off-mode import test to tests/architecture/test_off_mode_imports_no_heavy_observability.py. The comment above the kernel ignores in the import-linter config still names the old file, so a reader following it finds nothing.

## Scope
1. Replace the old test path in that comment with the new one. Nothing else.

## Out of Scope
- Any contract, ignore or generator change.

## Acceptance Criteria
- The old file name no longer appears under codebase/; the new path does.
- lint-imports: 17 kept, as before.

## Related Tickets
- TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE (rides in the same PR)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/structure/importlinter.toml

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
codebase/structure/importlinter.toml:321 cites tests/architecture/test_phase19_off_mode_imports_none_of_the_four.py, which #1292 renamed.

## Approach
Edit the comment line in place.

## Revert Path
Revert the commit.

## Implementation Notes
- Done by codebase-planner by hand with the tighten (PR 2); test paths rechecked on main 20ab251a5+ after #1302: no other stale test path under codebase/.

## Test Summary
- `import_contracts ci` (import-linter 2.18): 17 kept, 0 broken.

## Files Changed
- codebase/structure/importlinter.toml (one comment line)

## Completion Summary
The comment names tests/architecture/test_off_mode_imports_no_heavy_observability.py; the old name no longer appears under codebase/.
