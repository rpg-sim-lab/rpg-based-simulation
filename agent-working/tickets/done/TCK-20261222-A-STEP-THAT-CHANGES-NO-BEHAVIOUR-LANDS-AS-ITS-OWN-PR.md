---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-A-STEP-THAT-CHANGES-NO-BEHAVIOUR-LANDS-AS-ITS-OWN-PR
phase: done
date: 2026-12-22
tags: [process-improvement, delivery]
---

# TCK-20261222-A-STEP-THAT-CHANGES-NO-BEHAVIOUR-LANDS-AS-ITS-OWN-PR

## Title
A planned step that changes no behaviour lands as its own PR before the behaviour change

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 2; src 0; layers 0

## Request Summary
Owner decision #1093 7946991212, item D: a speed-up for the process-optimization epic, scoping only. Owner decision #1093 7951759750 (2026-12-22): the DEFAULT, with a written reason in the PR body when a plan does not split. Rejected: always required; no rule. Scoped 2026-12-22 by agent-working-planner-u24.

## Scope
One rule in delivery_process.md, "PR Lifecycle", next to the ride-along rule: when a plan has a step that changes no simulation behaviour (a move, a rename, a new seam with the old result), that step has its own ticket and its own PR, merged before the step that changes behaviour. Its evidence is equal state hashes, not a behaviour kit. The planner names the split at plan review. The step needs no landing window (item B).

## Out of Scope
The landing window itself (item B, the leads). Tool enforcement. Splitting PRs that are already open.

## Acceptance Criteria
1. The rule is the default, and says where the reason for not splitting is written. It says when to split, what evidence the no-behaviour PR needs and who decides.
2. It states how it fits "every PR closes a ticket" and the ride-along rule, with no contradiction.
3. The evidence-tier table is consistent with it.

## Related Tickets
TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/guides/delivery_process.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261222-A-STEP-THAT-CHANGES-NO-BEHAVIOUR-LANDS-AS-ITS-OWN-PR/

## Related Code Areas
docs/guides/delivery_process.md

## Assumptions / Open Questions
Decided (#1093 7951759750): the default. The wording rides in the next agent-working PR.
Proposed paragraph, placed after "At most one standalone no-code PR per track per day":
**A step that changes no behaviour is its own PR** (owner, #1093 7951759750). When a plan has a step that leaves the simulation's results unchanged (a move, a rename, a new seam that gives the old answers), that step gets its own ticket and its own PR, merged before the step that changes behaviour. Its proof is equal state hashes at base and head, not a behaviour kit. This is the default: the planner names the split at plan review, and a PR that keeps both steps together gives the reason in its Review notes. Such a PR changes `src/`, so the ride-along rule does not apply to it.

## Durable state, lifecycle and clocks
None.

## Problem
#1203 carried the seam and the behaviour change together; the owner's decision records about 19 h of code and about 24 h more of landing.

## Approach
One paragraph; no tool.

## Revert Path
Remove the paragraph.

## Implementation Notes
The proposed paragraph went in as written, plus one clause: a new seam or shared mechanism still gets the design-fit review. The DESIGN row of the evidence-tier table now says equal state hashes replace the kit for such a step.

## Test Summary
Result: docs only; no test run. Read against the evidence-tier table (criterion 3).

## Files Changed
- `docs/guides/delivery_process.md`

## Completion Summary
The split-step rule is in "PR Lifecycle" as the default, and the DESIGN evidence row agrees with it.
