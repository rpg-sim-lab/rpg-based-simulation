---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261207-CORPUS-DIVERSITY-DOCSTRINGS-STILL-DESCRIBE-EVIDENCE-DERIVED-FLOORS-THE-CODE-NO-LONGER-USES
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-CORPUS-DIVERSITY-DOCSTRINGS-STILL-DESCRIBE-EVIDENCE-DERIVED-FLOORS-THE-CODE-NO-LONGER-USES

## Title
The corpus-diversity test docstrings still describe evidence-derived floors and same-seed spreads that the code no longer uses

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
tests/unit/worldassembly/test_corpus_diversity.py takes every floor from `_anchor` (:121-133): grade_anchors.json, abs_floor 0.05, the shared 20% tolerance and a ±1 band, under audit_mode. Several docstrings still describe the older rules. Found by testing-planner and testing-implementer during the single-trial work (TCK-20261206-SINGLE-TRIAL-200T-…, AC1 and the AC2 kit ef5c0ad5d). rpg-planner checked the lines at origin/main 40f51a393 (inspected). Filed by rpg-planner.
- **FLW s42 same-seed spread** (:1624-1664): [16.98, 21.31, 17.56] and [24.985, 20.515, 32.53]. Those were measured on the throttled kernel without audit_mode. Under audit_mode, two reps of frontier_living_world_seed42_200t are identical (overall S 12.0167; AC1, #1045 S9 7468972101). The text reads as a determinism leak that does not exist.
- **"Evidence-derived" floors:** the 1.3x deviation rule and the values 2.5387 and 6.8016, at :640, :812-813, :881, :904-905, :930, :992 and :1040. The code uses `_anchor`'s abs_floor 0.05. In tests/simulation_quality/test_grade_regression.py, SCORE_TOLERANCE_OVERRIDES (:77) is empty and `_within_score_tolerance` (:223) applies the shared rule.
- **The COGNITION band text near :660,** which sets band_tolerance 1. The older widening wording around it is stale.

## Scope
1. Rewrite the stale docstrings and assertion messages to state the rule the code applies: `_anchor`, audit_mode, the shared tolerance and the ±1 band. Cite the AC1 determinism result where the old spread was used as a reason.
2. Text only. No assertion, floor, band or anchor value changes.

## Out of Scope
- Any tolerance or anchor change. If AC2 of the single-trial ticket ends in a tolerance change, this wording rides in that change instead, and this ticket closes into it.

## Acceptance Criteria
- No docstring or message in the file describes a floor or spread the code does not apply.
- `git diff` shows only docstrings, comments and f-string message text.
- The file's tests pass unchanged (`pytest tests/unit/worldassembly/test_corpus_diversity.py -m "not slow"`, with a host slot from rpg-planner).

## Related Tickets
- TCK-20261206-SINGLE-TRIAL-200T-… (testing-planner; AC1 and AC2)

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
- none

## Related Code Areas
- tests/unit/worldassembly/test_corpus_diversity.py, tests/simulation_quality/test_grade_regression.py

## Assumptions / Open Questions
- Line numbers are from origin/main 40f51a393. Re-check them before editing.

## Durable state, lifecycle and clocks
None. This is test text only.

## Problem
Stale docstrings describe a non-deterministic same-seed spread and evidence-derived floors. Readers take them as live rules.

## Approach
Edit the text to match `_anchor` and the shared tolerance. Change no values.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
STALE-PREMISE

## Disposition Rationale
#1344 (commit 0fc9a4713) deleted the grade-stability tests in tests/unit/worldassembly/test_corpus_diversity.py; a search of the remaining file finds none of the outdated wording the ticket lists.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-CORPUS-DIVERSITY-DOCSTRINGS-STILL-DESCRIBE-EVIDENCE-DERIVED-FLOORS-THE-CODE-NO-LONGER-USES: close, retired
```
