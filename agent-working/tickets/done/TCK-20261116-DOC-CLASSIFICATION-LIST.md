---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261116-DOC-CLASSIFICATION-LIST
phase: done
date: 2026-11-16
tags: [ai, governance]
---

# TCK-20261116-DOC-CLASSIFICATION-LIST

## Title
A read-only script lists every non-archive document with its status, last change, dead-path count and any document that restates it.

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Docs-truth track of the SDLC plan (`docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md`, "Docs-truth track" under Phase 4). Filed by agent-working-planner on 2026-11-16 from agent-working-designer's hand-off. The owner's decisions are on #715: 6911224913 (Q3: all four checks start report-only, none blocking) and 6911534263. The measurements and reasoning are in `agent-working/stored_artifacts/sdlc-decisions/docs_truth_plan.md`. Filing only: dispatch needs a separate owner go. P3, behind RPG work (#715 6911759453). It supplies the list for TCK-20261116-BRAINSTORM-DOCUMENTS-WITHOUT-A-STATUS-GET-ONE (rpg-planner-ubuntu's lane), because `docs/brainstorm/**` routes to rpg.

## Scope
1. A script that lists each document under `docs/` (not `docs/archive/`), with:
   - its status;
   - its last-touched commit date;
   - its dead-path count (the designer's path measure, `docs_truth_plan.md` section 6);
   - whether another document restates its subject.

   The output is a list for the owner, never a change.
2. The list names the 14 `docs/brainstorm` documents with no status, for rpg-planner's status edit.

## Out of Scope
- Changing any document's status or location.

## Acceptance Criteria
1. The script runs read-only and its output is committed as a stored artifact at a named commit.
2. The 14 status-less brainstorm documents are listed, and the list is sent to rpg-planner-ubuntu.
3. The "restates its subject" column states its method and its limits.

## Related Tickets
- TCK-20261031-EPIC-AI-FIRST-SDLC-EVOLUTION
- TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY (search ranking needs the statuses)

## Related Docs
- docs/plans/agent_infrastructure/AI_FIRST_SDLC_ARCHITECTURE_EVOLUTION_PLAN.md (Docs-truth track)
- agent-working/stored_artifacts/sdlc-decisions/docs_truth_plan.md

## Related Stored Artifacts
- agent-working/stored_artifacts/sdlc-decisions/docs_truth_plan.md

## Related Code Areas
- tools/ (new script)

## Assumptions / Open Questions
- The restatement column is a heuristic. Say so in the output.

## Problem
Nothing listed which documents have no status, point at dead paths or restate each other.

## Approach
A read-only script writes that list; its output is stored at a pinned commit.

## Revert Path
Revert the script, its test and the stored list.

## Implementation Notes
- Rides the TCK-20261031-SDLC-CONTEXT-AND-SESSION-RELIABILITY PR (ride-along (a)). The tool lives in `tools/search/` (planner ruling R4).
- The stored list is pinned at origin/main f5eabfcb30547d3de152ecff10f3178b05c5873b, so the commit survives the squash merge: 777 documents, 17 with no status (14 of them under docs/brainstorm/), 244 with at least one dead path, 40 restated.
- Dead-path measure: docs_truth_plan.md section 6, plus one stated choice: command arguments, `::test` and `:<line>` are cut off before the check, so a backticked command line is not counted as a dead path.

## Test Summary
tests/tools/test_doc_classification_list.py passed on u24desktop on 2026-12-18 (part of 179 passed, 1 skipped over 7 files).

## Files Changed
- tools/search/doc_classification_list.py (new)
- tests/tools/test_doc_classification_list.py (new)
- agent-working/stored_artifacts/TCK-20261116-DOC-CLASSIFICATION-LIST/classification_list.md (new)

## Completion Summary
List stored at f5eabfcb3: 777 documents, 17 with no status (14 under docs/brainstorm/), 244 with a dead path, 40 restated. The 14 were sent to rpg-planner-ubuntu on 2026-12-18 (delivery not confirmed by the route).
