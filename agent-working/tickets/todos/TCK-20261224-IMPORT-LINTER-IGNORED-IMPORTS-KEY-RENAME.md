---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-IMPORT-LINTER-IGNORED-IMPORTS-KEY-RENAME
phase: open
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-IMPORT-LINTER-IGNORED-IMPORTS-KEY-RENAME

## Title
Rename the deprecated import-linter keys once every kit environment runs import-linter 2.18

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
import-linter 2.18 (pinned by TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201) deprecates `ignore_imports` in favour of `ignored_imports`, and `unmatched_ignore_imports_alerting` in favour of `unmatched_ignored_imports_alerting`. At 2.18 this is a warning only. import-linter 2.17 rejects the new names ("ignored_imports: Unrecognized option", exit 1). The behaviour kit (tools/test_architecture/behaviour_kit/static_stage.py:206, testing-planner's) runs `import_contracts ci` with the kit's python. Renaming before every kit venv has 2.18 would report false broken contracts on head. codebase-implementer did the rename and tested it at 2.18 (17 kept, identical per-contract lines, 130/4/7 ignored counts). codebase-planner dropped it from PR 1 on 2026-12-24.

## Scope
1. Rename both keys in codebase/structure/importlinter.toml and in the generator in codebase/structure/import_contracts.py, and update tests/codebase/test_import_contracts.py.
2. The comment in test.yml that names the old key, with a notice to testing-planner (decision 8.11).

## Out of Scope
- Any contract change.

## Acceptance Criteria
- lint-imports at 2.18: 17 kept, per-contract lines identical to before, no deprecation notes.
- Start only once lead-planner confirms the shared and kit venvs run import-linter >= 2.18.

## Related Tickets
- TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- codebase/structure/importlinter.toml, codebase/structure/import_contracts.py, tests/codebase/test_import_contracts.py

## Assumptions / Open Questions
- codebase-implementer's rename commit from PR 1's branch can be reused.

## Durable state, lifecycle and clocks
No simulation state.

## Problem
N/A: a deprecation rename, held until every environment can read the new keys.

## Approach
Rename the keys once the venvs run 2.18.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
