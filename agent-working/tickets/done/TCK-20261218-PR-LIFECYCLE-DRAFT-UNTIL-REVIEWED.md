---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED
phase: done
date: 2026-12-18
tags: [ai, governance, delivery]
---

# TCK-20261218-PR-LIFECYCLE-DRAFT-UNTIL-REVIEWED

## Title
PR Lifecycle: draft until reviewed, one full run at ready, at most one standalone no-code PR per track per day

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R0

## Estimate
files 1; src 0; layers 1

## Request Summary
Lead finding of 12-18, which the owner OK'd as a speed-up under #1093 7836193209 (items 2 and 3 of the lead's CI list). Write the rules into delivery_process.md "PR Lifecycle".

## Scope
- `docs/guides/delivery_process.md`, after the Ride-along paragraph: two paragraphs. One is the per-day cap with its `Standalone:` escape; the other is the draft-until-reviewed rule, which names the two tickets that make CI follow it.

## Out of Scope
The CI change (TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS, testing) and the check (TCK-20261218-PR-BATCHING-REPORT-CHECK).

## Acceptance Criteria
1. Both rules are stated as the lead gave them, and each names the ticket that enforces or supports it.
2. The text says what holds until the CI ticket lands.
3. The lead has reviewed the text before close.

## Related Tickets
TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS, TCK-20261218-PR-BATCHING-REPORT-CHECK, TCK-20261218-DELIVERY-PROCESS-EVIDENCE-TIERS.

## Related Docs
docs/guides/delivery_process.md ("PR Lifecycle")

## Related Stored Artifacts
None.

## Related Code Areas
None.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None. This is doc text only.

## Problem
There are about 2.9 Tests runs per PR, and standalone no-code PRs still go out alone.

## Approach
Two paragraphs next to the Ride-along rule.

## Revert Path
Revert the commit.

## Implementation Notes
The lead reviewed it on 12-18: APPROVED_WITH_ONE_CHANGE. Paragraph (b) now says only the heavy simulation lanes skip drafts, and that the Tools, static, type and code-health lanes still run (owner #1093 7678196033). TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS was aligned to the same ruling.

## Test Summary
Doc text only. No test pins these paragraphs; the doc tests run on the PR's CI. Search index refresh deferred to the next host gap.

## Files Changed
- docs/guides/delivery_process.md

## Completion Summary
PR Lifecycle now states the per-track daily cap on standalone no-code PRs, with its `Standalone:` escape, and the draft-until-reviewed / one-full-run rule. The lead reviewed it.
