---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES
phase: done
date: 2026-12-17
tags: [testing]
---

# TCK-20261217-THE-NAME-SWITCH-PROBE-SEES-ENUM-ALIASES-INT-ROLE-COMPARES-AND-NAME-KEYED-TABLES

## Title
The name-switch probe sees enum aliases, int role compares and name-keyed tables

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
rpg-planner finding 12-17 from lane B's M1 item 6 inventory (commit 6a8df6a39 on rpg-m1-item6-name-branch-inventory, agent-working/staging_artifacts/TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES/investigation.md, "Surprises"). The name-switch probe (tools/test_architecture/name_switch_scan.py, held by tests/architecture/test_no_name_switches_in_decision_paths.py and name_switch_allowlist.yaml) misses three shapes, so an empty allowlist would not prove item 6's acceptance ("no decision branches on a role, kind or faction name"). M1 work: not held.

## Scope
Widen the scan for three shapes, each with a positive and a negative unit case (scan_source on a snippet):
1. Enum aliases: `import ... EntityRole as _ER`, `from ... import Faction as F`, and a module-level `_ER = EntityRole`. `_ER.HERO` counts as `EntityRole.HERO` in all four switch kinds (compare, match, lookup, table). Real miss: src/domains/adventure/scoring.py:194, :199, :206.
2. Int literals: a subject that says role, kind or faction (the existing `_subject_word` test) compared to an int constant, or to a tuple, set or list of ints (`role != 1`, `role in (1, 2)`). Name the row by the int (`EntityRole=1`, or the member name if the int maps to one EntityRole or Faction value read from its source with ast, not by import). Real miss: src/domains/cooperation/providers.py:118.
3. Name-keyed tables with no role or kind word in the bound name: a dict written in code whose string keys are all known role, faction, species or occupation ids. Read the id sets from the content data files (stdlib plus PyYAML, no src import). Real misses: src/world/occupation_config.py:7-11 and src/world/creature_territory.py:23-26.
4. Run the widened scan on main. Add every newly found gating row to name_switch_allowlist.yaml, with its reason, and the stage and ticket from lane B's inventory table where it names one. A row the inventory does not name gets rpg-planner's stage before it is committed. Do not drop or lower any existing row.
5. The module docstring's limits list is updated for the three shapes that are now covered. Shapes still not covered (run-time f-strings, values copied across functions, spawn-path leashes keyed by code path) stay listed.

## Out of Scope
Removing any switch (item 6's stages, rpg). Changing the package lists (SCAN, REPORT_ONLY, EXCLUDE) or the rulings (PROMOTED_GATING, REASONED_EXCLUSIONS): those are rpg-planner's rulings. Catching ids compared through several functions.

## Acceptance Criteria
- AC1: the scan reports scoring.py:194, :199 and :206 (alias), providers.py:118 (int) and occupation_config.py, creature_territory.py (tables) on main.
- AC2: each of the three shapes has a positive and a negative unit case. Negative cases: an int compare on a non-role subject, a dict keyed on non-role strings, and an alias of a non-legacy enum.
- AC3: test_no_name_switches_in_decision_paths.py passes with the new allowlist rows. Each new row carries a reason and a ticket. The count of new rows per shape is in the PR body.
- AC4: the scanner still imports nothing from src (an existing or new test pins that).
- AC5: tests/architecture and tests/unit/tools tests for the scanner pass. mypy on name_switch_scan.py is clean.

## Related Tickets
TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (rpg, item 6, the user of this list); TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE (built the probe).

## Related Docs
docs/plans/test_architecture/reference/ (architecture suite); the item 6 investigation above.

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/name_switch_scan.py; tests/architecture/name_switch_allowlist.yaml; tests/architecture/test_no_name_switches_in_decision_paths.py; tests/architecture/test_name_switch_scan_sees_occupation.py.

## Assumptions / Open Questions
- Order: this lands before item 6 R1 merges, if it can. If R1 lands first, R1's removed rows simply never appear, and this ticket merges main and rescans.
- Host: the scanner imports no src. The pytest conftest may, so running local pytest needs rpg-planner's HOST GO. Otherwise use GitHub CI on the feature branch, with static checks (ruff, mypy on the module) run locally. The implementer chooses, and states which in the PR.
- False positives from the table rule (a dict of content ids that is not a decision) get an allowlist reason or a REASONED_EXCLUSIONS proposal to rpg-planner. They are never silently skipped.

## Durable state, lifecycle and clocks
None: a static scan.

## Problem
The probe sees only string literals and the two enums by their own names (misses at src/domains/adventure/scoring.py:194 and src/domains/cooperation/providers.py:118). Aliased enums, int role values and tables keyed by content names pass unseen, so "allowlist empty" can be true while name branches remain.

## Approach
Add the three shapes to the AST visitor, read content id sets from data files, and allowlist the newly found rows with their item 6 stage.

## Revert Path
Revert the PR; the scan and allowlist go back to the narrower shapes.

## Implementation Notes
- Alias: the AST is rewritten first, so `_ER.HERO` and `E.EntityRole.HERO` are `EntityRole.HERO` to every shape.
- Int: named by the legacy member (read from `src/core/enums.py` as text) when the subject says role or faction, else `int=N`.
- Table: a dict literal whose keys are all role, faction or species ids or a species `camp_spawn_kind`; a missing or empty source raises.
- `occupation_config.py` was not a miss: its `EntityRole` keys were already reported and allowlisted, so AC1 holds there with no new row.
- Allowlist: six new rows and one existing row raised from 2 to 3 (`scoring.py` HERO). Stages are rpg-designer's ruling, accepted by rpg-planner 2026-12-17 (item 6 ticket, 46210696f).
- New switches: 8 (alias 3, int 3, table 2), checked against main at 3699fa408; no false positive among them.
- One existing negative test case (`role == 3`) is now a positive one: this ticket reverses that rule.
- Two mypy errors already on main in the scanner are fixed (AC5).

## Test Summary
GitHub CI on PR #1156 at eb83e8268: every test lane passed, including Architecture / docs / static (the scanner tests), except `Tools · f–z`, whose one failure was the registry drift this close regenerates. Locally: mypy on the scanner is clean; no pytest was run (no host slot).

## Files Changed
- `tools/test_architecture/name_switch_scan.py`
- `tests/architecture/test_no_name_switches_in_decision_paths.py`
- `tests/architecture/name_switch_allowlist.yaml`

## Completion Summary
The name-switch scan now sees enum aliases, int role compares and dicts keyed on content ids. The 8 switches it newly finds are allowlisted with a stage, so item 6's empty-allowlist acceptance covers them.
