---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-THE-FINISHED-CODE-IS-CHECKED-AGAINST-ITS-APPROVED-DESIGN
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-THE-FINISHED-CODE-IS-CHECKED-AGAINST-ITS-APPROVED-DESIGN

## Title
When a plan needed the design review, the finished code is checked against the approved design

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
files 4; src 0; layers 1

## Request Summary
Owner decision #1093 8112658791, 2026-12-27, asked by lead-planner-u24.

## Scope
The rule in the delivery guide, the reviewer's short mode for the second run, one line in the monitoring README, one test.

## Out of Scope
A blocking check; tickets whose plan did not need the first review; the rule review.

## Acceptance Criteria
1. The guide says when the second run is due, what it asks and where its result goes.
2. The reviewer card has a mode for it that reads the diff.
3. A closer that names Architecture-Verify gets it recorded as run, by the reviewer, and no skipped row (test).

## Related Tickets
None.

## Related Docs
docs/guides/delivery_process.md ("Design-fit review"), docs/agent-monitoring/README.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
.claude/agents/architecture-reviewer.md

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Tickets closed by hand record Architecture-Verify as `skipped` (`docs/agent-monitoring/README.md:352`), for example #1448: nobody checks the finished code against its approved design as a step of its own.

## Approach
Reuse the reviewer and the recorder. The reviewer's design-fit mode reads no source and its Architecture-Verify mode judges only what a script flagged, so a short third mode reads the diff.

## Revert Path
Revert the commit.

## Implementation Notes
Written by the planner by hand. The recorder already lets a narrated event win; the test pins this for the case with the reviewer as agent.

## Test Summary
Light script, the tools and static test files that name the reviewer, the recorder, the guides or the worker tools: 1,490 passed (all tickets of this PR together). Code health check OK. The new reviewer mode has not been run on a real ticket yet.

## Files Changed
- `.claude/agents/architecture-reviewer.md`
- `docs/guides/delivery_process.md`, `docs/agent-monitoring/README.md`
- `tests/tools/test_closure_recorder_folded_phases.py`

## Completion Summary
A planner checks finished code against its approved design once, and the close shows it.
