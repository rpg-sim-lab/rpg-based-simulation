---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-CODE-HEALTH-TOOL-PINS-FROM-DEPENDABOT-1201

## Title
Move the code-health tools mypy, ruff, ast-grep-cli and import-linter to the #1201 versions, with their baselines checked

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Dependabot #1201 bumps 15 packages. lead-planner split it on 2026-12-24: the Python code-health tools go into PR 1 of the code-health batch, and lead-planner handles the runtime packages. This ticket covers four of the pins: mypy 2.4.1 -> 2.5.0, ruff 0.17.6 -> 0.17.8, ast-grep-cli 0.51.3 -> 0.51.4 and import-linter 2.17 -> 2.18. pyrefly 1.5.3 belongs to TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP. prek stays 0.5.12 (TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6).

## Scope
1. pyproject.toml pins, and uv.lock changes limited to those packages and their hard requirements. lead-planner reviews both files.
2. ruff and ast-grep: run the per-function two-version diff (python_code_standard.md rule for tool bumps) on one SHA. Falls are left for the tighten (TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE, PR 2).
3. mypy over the tree, compared with codebase/baselines/mypy_baseline.txt; lint-imports clean.

## Out of Scope
- Raising any ceiling or baseline entry. A tool that raises a row is dropped from the PR and named in its body.
- Runtime packages, and prek.

## Acceptance Criteria
- No code-health row, mypy baseline entry or import contract gets worse at the new versions. Evidence (counts per tool, SHA, both versions) goes in this ticket.
- Any dropped pin is named, with its reason, in this ticket and in the PR body.

## Related Tickets
- TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP, TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS (same PR 1)
- TCK-20261121-TIGHTEN-COMPLEXIPY-CEILINGS-AFTER-THE-8-3-0-RESCORE (PR 2, measured at these versions)

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
None.

## Related Code Areas
- pyproject.toml, uv.lock
- codebase/baselines/code_health_exceptions.jsonl, codebase/baselines/mypy_baseline.txt

## Assumptions / Open Questions
- Heavy runs wait for lead-planner's word that the host is free.

## Durable state, lifecycle and clocks
No simulation state.

## Problem
N/A: a version move, not a defect.

## Approach
Pin the four tools, lock narrowly, and prove that no gate gets worse.

## Revert Path
Revert the PR. The previous pins come back with their unchanged baselines.

## Implementation Notes
- Pins: mypy 2.4.1 -> 2.5.0, ruff 0.17.6 -> 0.17.8, ast-grep-cli 0.51.3 -> 0.51.4, import-linter 2.17 -> 2.18 (and pyrefly 1.5.0 -> 1.5.3 under TCK-20261120-PYREFLY-BASELINE-DRIFT-AFTER-THE-1-4-1-BUMP). prek stays 0.5.12 (TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6).
- uv.lock: `uv lock --upgrade-package` for each package. It also moves 4 packages these versions strictly require (from PyPI metadata): mypy 2.5.0 needs mypy_extensions>=1.2.0, librt>=0.17.0 and ast-serialize>=0.13.1; import-linter 2.18 needs grimp>=3.21. No runtime package changed. Locked with uv 0.14.0 from a scratch venv: uv 0.11.2, which CI also uses, rewrites the lock from revision 5 to 3 and changes markers on unrelated packages. `uv lock --check` passes with 0.11.2 and with 0.14.0.
- Evidence, all on HEAD c0b212109 (src/ identical to origin/main 16a5ac86d). Old versions are from the shared .venv (read only); new versions are from a scratch venv. Each heavy run was capped at 3 GB after lead-planner's host-free GO (relayed by codebase-planner, 2026-12-24).

  | tool | old | new | result |
  |---|---|---|---|
  | ruff | 0.17.6: 2705 keys, sum 5874 | 0.17.8: 2705 keys, sum 5874 | per key: 0 rises, 0 falls, 0 appeared, 0 vanished |
  | ast-grep | 0.51.3: 104 keys, sum 135 | 0.51.4: 104 keys, sum 135 | per key: all 0 |
  | code-health check | OK, 0 blocking (2 new and 2 worse, jscpd report-only) | the same | complexipy 348 keys and line_count 251 keys identical |
  | mypy over src/ | 2.4.1: 1178 errors | 2.5.0: 1173 errors | 0 new and 5 gone; `mypy_baseline filter` exits 0 (an injected error makes it exit 1) |
  | lint-imports | 2.17: 17 kept, 0 broken | 2.18: 17 kept, 0 broken | 1166 files and 6977 dependencies; per-contract lines identical |

- No pin was dropped: no tool raised a row.
- **Dropped 2026-12-24:** the import-linter 2.18 key rename (`ignore_imports` -> `ignored_imports`, `unmatched_ignore_imports_alerting` -> `unmatched_ignored_imports_alerting`). 2.17 rejects the new keys, and behaviour kit static_stage.py:206 would read head as broken. Follow-up: TCK-20261224-IMPORT-LINTER-IGNORED-IMPORTS-KEY-RENAME. The work sits on the local branch codebase-importlinter-rename at 2b28c05b2. Until then, 2.18 prints a deprecation note for those two keys; it is only a warning.
- Open for lead-planner (merge timing, not this PR): after merge, uv.lock says mypy 2.5.0 while the shared .venv has 2.4.1, and the kits assert mypy against uv.lock (#1045 7555724547).
- Scratch space this session made, deleted after the final gates (codebase-planner's /data rule, 2026-12-24): /data/vboxuser/tmp/cbi-uv (scratch venvs: uv 0.14.0, the new tool versions, pyrefly 1.3.2), /data/vboxuser/tmp/cbi-pytest (pytest basetemps, mypy cache), /data/vboxuser/tmp/cbi-runs (scan, mypy, pyrefly and lint-imports outputs, and the git-archive tree; the counts are recorded above). No data/runs or reports/release_proof run was written.

## Test Summary
The full tests/codebase passed (673 passed) at c0b212109, with the new pins in pyproject.toml and uv.lock. The verification commands and counts are above.

## Files Changed
- pyproject.toml, uv.lock (commit c0b212109)

## Completion Summary
Four pins set and verified on one SHA. No code-health row, mypy baseline entry or import contract got worse, so nothing was dropped. The import-linter key rename was split out to its own follow-up ticket. Closed by hand (hand-orchestrated), in PR 1 of the code-health batch.
