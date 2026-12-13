---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261207-THREE-VIEW-REVIEW-LABELS-MOVEMENT-PURPOSE-AS-GOALS
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-THREE-VIEW-REVIEW-LABELS-MOVEMENT-PURPOSE-AS-GOALS

## Title
The three-view review labels movement purpose as goals

## Status
OPEN

## Tier
hotfix

## Type
repair

## Priority
P2

## Request Summary
The three-view review tool (A1, TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY, PR #1080) reads REFINED `target_purpose_set.project_kind` and calls it the body's "goal" in its survey and ledger. Code read by rpg-implementer-2 and confirmed by rpg-planner (inspected, origin/main): `target_purpose_set` is the purpose written with a new MOVEMENT target (src/core/updates.py:102, src/core/navigation_purpose.py). The goal a body holds is `strategic.current_project_id` (patches.py:606: None = unchanged, "" = no project). A2 probe 3 (/mnt/data2/rpg-measure/three-view-kit/a2_nogoal3/probe3.out) shows the two differ: for example combat_engage is 11.0% of held-project time but 1.7% of movement purpose.

## Scope
- Relabel A1's "goal" outputs that come from target_purpose_set as "movement purpose".
- Where a goal view is wanted, add the held project, using the same reader rules as A2's cognition_metrics (None = unchanged, "" = no project, kind from projects_add_or_update).
- Update tools/rpg_measure/README.md and the tests that name the label.

## Out of Scope
- Any src change.
- Fixing the project kind strings that sit outside the ProjectKind enum (a separate finding, reported in A2).

## Acceptance Criteria
- No A1 output calls movement purpose a goal.
- Its tests cover the label and, if added, the held-project view on the A1 fixture.
- Byte-stable output, as in A1.

## Related Tickets
TCK-20261207-A-STANDING-THREE-VIEW-REVIEW-OF-ANY-SAVED-REPLAY; TCK-20261207-GOAL-VARIETY-AND-COGNITION-METRICS-PER-RUN-WITH-A-GATE-WORLD-BASELINE

## Related Docs
tools/rpg_measure/README.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
tools/rpg_measure/three_view_review.py, three_view_render.py, run_survey.py, replay_reader.py

## Assumptions / Open Questions
Taken by lane B (rpg-implementer-2) after A2 merges, and after #1080 merges.

## Durable state, lifecycle and clocks
None: a read-only tool over saved replays.

## Problem
A1 shows movement purpose under the word "goal", which misleads a three-view review of entity lives.

## Approach
Rename the label. Optionally add the held-project view by reusing A2's reader rules.

## Revert Path
Revert the commit; the tool goes back to its earlier labels.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
