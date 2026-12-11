---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-PILLAR-METADATA-COMES-FROM-A-DATA-TABLE
phase: done
date: 2026-12-11
tags: []
---

# TCK-20261211-SIMQ-PILLAR-METADATA-COMES-FROM-A-DATA-TABLE

## Title
SimQ pillar metadata and the scorer kind come from a data table; a pillar can be added without scorer code

## Status
DONE

## Tier
hotfix

## Type
refactor

## Priority
P1

## Request Summary
Child of TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (PR1b, #1100). Filed to close the PR's own scope as its own ticket (every PR closes a completed ticket); the parent stays open for step 2.

## Scope
`config/simulation_quality/pillars.yaml` (ten pillars: name, description, phase anchors, d01 tier, min_events, scorer kind); a generic `TableScorer`; `build_all_scorers` built from the table in main's order; strict validation; the stale `simq-dev` skill step and its content test.

## Out of Scope
Step 2 of the parent (categories, measured rates, cap, re-anchor); the SURVIVAL pillar (its own ticket).

## Acceptance Criteria
Grade-neutral (identity tests and kit v2 green); adding a pillar is a table entry, its rows and one enum line; a bad table or a missing file disables SimQ for the run, never the run.

## Related Tickets
- TCK-20261211-SIMQ-EVENT-WEIGHTS-ARE-ONE-DATA-ROW-PER-EVENT-WITH-CATEGORY-DEFAULTS (parent)
- TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (the first user of the table)

## Related Docs
- docs/simulation_quality/quality_scoring_contract.md section 7.1

## Related Stored Artifacts
- none (hotfix)

## Related Code Areas
- src/simulation_quality/pillars.py, weights.py, scorers/__init__.py, scorers/table.py, quality_report.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None: configuration read at weights load; no durable state.

## Problem
Adding a pillar needed new code in four places, and pillar metadata was a literal in code.

## Approach
Pillars are a data table read with the weights file; a table pillar is scored from its weight rows; `PillarId` stays a static enum that a test and the loader check against the table.

## Revert Path
Revert PR #1100; the old metadata literals are in git history.

## Implementation Notes
Fresh-eyes triage (rpg-planner, on 60aedfde), all fixed: scorer order restored to main's class-name order; no import-time load (a missing or broken pillars file disables SimQ for the run with the existing warning); strict typed entries; the pillar_table argument gets the same validation (300-table property test); TableScorer skips unread rows and refuses state rules or no rows; one load for metadata, min_events and scorers (PILLAR_METADATA removed, PILLAR_MIN_EVENTS stays the default floor). Pin ruling (rpg-planner, 12-10 rules): mechanism-registry scope_files 413 to 414 and unbound_files 276 to 277 for scorers/table.py (no SimQ entry in registries/mechanisms.yaml to bind it; candidates stay 67). The simq-dev skill step 2 and its mirror, and the content test, now name pillars.yaml (agent-working OK'd the edit).

## Test Summary
Kit v2 on cc706551: mypy 0 new; code-health OK; tests/simulation_quality 593 passed; other scoring-weights tests 198; architecture 273. test_simq_dev_skill_content.py 9 passed alone. CI on db0bf91d: 26 pass, 5 skipping.

## Files Changed
config/simulation_quality/pillars.yaml; src/simulation_quality/{pillars,weights,quality_report}.py, scorers/{__init__,table}.py; tests/simulation_quality/test_pillars_table.py; tests/unit/tools/test_mechanism_registry_completeness_check.py; .claude/skills/simq-dev/SKILL.md and .agents mirror; tests/tools/test_simq_dev_skill_content.py; docs/simulation_quality/quality_scoring_contract.md.

## Completion Summary
Lands with #1100.
