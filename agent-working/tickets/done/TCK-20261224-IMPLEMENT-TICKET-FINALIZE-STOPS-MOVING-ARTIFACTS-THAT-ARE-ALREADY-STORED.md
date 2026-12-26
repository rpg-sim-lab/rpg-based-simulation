---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-IMPLEMENT-TICKET-FINALIZE-STOPS-MOVING-ARTIFACTS-THAT-ARE-ALREADY-STORED
phase: done
date: 2026-12-24
tags: [process-improvement, workflows]
---

# TCK-20261224-IMPLEMENT-TICKET-FINALIZE-STOPS-MOVING-ARTIFACTS-THAT-ARE-ALREADY-STORED

## Title
The implement-ticket workflow no longer orders a move of artifacts that are already stored

## Status
DONE

## Disposition
SUPERSEDED

## Disposition Rationale
It repairs the last step of the pipeline workflow, which TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS removes. Its two points are copied into that ticket, so they are not lost if the workflow stays. The merge was shown to the owner with the list.

The owner approved the close in the to-do review (#1093 8067514804, 2026-12-25):
```
- TCK-20261224-IMPLEMENT-TICKET-FINALIZE-STOPS-MOVING-ARTIFACTS-THAT-ARE-ALREADY-STORED: merge into TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS
```

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 1

## Request Summary
Found by agent-working-implementer-u24 while applying patch 1 (TCK-20261220-CLAUDE-MD-RETIRE-WORDING). The writers now put artifacts in `stored_artifacts/`, but two places in `.claude/workflows/implement-ticket.js` still assume the staging folder. They are more than a path change, so they were left out of the approved patch.

## Scope
1. Finalize step 5: move the staging folder only if it exists; otherwise report SKIPPED. Drop "mandatory". Step 7 keeps both checks.
2. `isRunBookkeeping`: also match the ticket's own `stored_artifacts/` folder, so the run's artifacts do not show in the `files_changed` advisory. Only that ticket's folder.
3. The Finalize line in `.claude/skills/implement-ticket/SKILL.md`, if it orders the move.

## Out of Scope
Removing the staging reader (old tickets still use it); any gate or blocking check.

## Acceptance Criteria
1. The Finalize prompt for a standard ticket with no staging folder asks for no move; with one, it still asks for it.
2. The advisory leaves out the ticket's own stored files and still lists another ticket's stored files (negative control).
3. The workflow tests that read this file pass.

## Related Tickets
TCK-20261220-CLAUDE-MD-RETIRE-WORDING, TCK-20261220-ARTIFACTS-ONE-LOCATION

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
.claude/workflows/implement-ticket.js, .claude/skills/implement-ticket/SKILL.md

## Assumptions / Open Questions
Low harm until done: step 5 has nothing to move and step 7 still checks the result; the advisory blocks nothing.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
After the writers switch, the workflow orders a move with no source and lists the run's own artifacts as unreported files.

## Approach
Make the move conditional and widen one path match.

## Revert Path
Revert the commit.

## Implementation Notes
Nothing was built (closed 2026-12-25).

## Test Summary
No tests: records and document wording only.

## Files Changed
This ticket, and TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS.

## Completion Summary
Closed without a build. It repairs the last step of the pipeline workflow, which TCK-20261116-SDLC-RETIRE-PIPELINE-WORKFLOWS removes.
