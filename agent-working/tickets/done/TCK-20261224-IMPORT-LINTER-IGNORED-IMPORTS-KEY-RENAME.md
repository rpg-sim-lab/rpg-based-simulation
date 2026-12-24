---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-IMPORT-LINTER-IGNORED-IMPORTS-KEY-RENAME
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-IMPORT-LINTER-IGNORED-IMPORTS-KEY-RENAME

## Title
Rename the deprecated import-linter keys once every kit environment runs import-linter 2.18

## Status
DONE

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
- Released by codebase-planner on 2026-12-24: lead-planner checked that the shared .venv already holds import-linter 2.18. The parked rename (2b28c05b2) was cherry-picked onto origin/main with no conflict: `ignore_imports` -> `ignored_imports` and `unmatched_ignore_imports_alerting` -> `unmatched_ignored_imports_alerting` in codebase/structure/importlinter.toml, in the layers-block generator in codebase/structure/import_contracts.py, and in tests/codebase/test_import_contracts.py.
- Scope 2: the `Import contracts` comment in .github/workflows/test.yml now names `ignored_imports` (comment only; decision 8.11 notice sent to testing-planner).
- Left as they are: historical plan and handoff docs under docs/plans/codebase_health/ that quote the old key as it was then, a docs_search test fixture, and the docstring of tests/architecture/test_phase19_off_mode_imports_none_of_the_four.py (testing's file; named in the notice).

## Test Summary
- Import contracts, shared .venv import-linter 2.18: `python -m codebase.structure.import_contracts ci --lint-imports .venv/bin/lint-imports` -> 17 kept, 0 broken, no deprecation note (rc 0).
- Per-contract comparison, lint-imports 2.18 on origin/main's config vs this branch: the same 17 contracts KEPT with the same ignored-import counts. Main also prints 8 `ignore_imports` and 17 `unmatched_ignore_imports_alerting` deprecation notes and "N warnings" per contract; the branch prints none.
- tests/codebase/test_import_contracts.py: 34 passed. tests/architecture/test_phase19_off_mode_imports_none_of_the_four.py: 7 passed. One file at a time, each under MemoryMax=3G.

## Files Changed
- codebase/structure/importlinter.toml
- codebase/structure/import_contracts.py
- tests/codebase/test_import_contracts.py
- .github/workflows/test.yml (one comment line)

## Completion Summary
Both deprecated keys are renamed, so import-linter 2.18 reads the contracts without deprecation notes and with identical results. import-linter 2.17 rejects the new keys: every environment that runs the contracts must be on 2.18 (the shared .venv is; u24's kit venvs were to be synced after #1260, per lead-planner). Closed by hand (hand-orchestrated).
