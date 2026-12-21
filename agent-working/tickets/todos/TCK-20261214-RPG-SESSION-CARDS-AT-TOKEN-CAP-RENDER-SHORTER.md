---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261214-RPG-SESSION-CARDS-AT-TOKEN-CAP-RENDER-SHORTER
phase: open
date: 2026-12-14
tags: [process-improvement]
---

# TCK-20261214-RPG-SESSION-CARDS-AT-TOKEN-CAP-RENDER-SHORTER

## Title
The session-card render gets shorter, so the rpg cards have room under the 456-token cap for one more owned path

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 3; src 0; layers 0

## Request Summary
Finding by lead-planner-u24 (2026-12-14), low priority: after M1, unless it fits the route work. Filed by agent-working-planner-u24; not dispatched.

## Scope
Shorten the generated card text in tools/sessions (generate_agents.py and its templates), not the cap, so `tools/evaluate_simq.py` can go under rpg in registries/session_roles.yaml with all cards <= 456 tokens. Then add that manifest line, which the lead ruled belongs to RPG.

## Out of Scope
A cap raise (owner's call; nobody is asking, #1093 7673971988 kept 456). Changing what a card says beyond wording.

## Acceptance Criteria
1. With the evaluate_simq.py line in the manifest, every generated card is <= 456 tokens and the session-card tests pass (14 went red at 457-462, /mnt/data2/rpg-measure/min-events/tests-1214-181556/main.out).
2. No rule, route or owner is lost from any card (a before/after diff of the rendered text, read by the planner).
3. .claude/agents/session-*.md regenerated.

## Related Tickets
TCK-20261021-ROLE-CARD-FOLDS-SCATTERED-OWNED-FILES-TO-A-COUNT (folding owns into counts), TCK-20261213-SEAT-CARDS-RESET-OVER-250K-AND-HEAVY-READS-TO-SUBAGENTS (#1119, set the 456 cap). overlap scan: none duplicate.

## Related Docs
docs/guidelines/session_roles/

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/generate_agents.py, registries/session_roles.yaml, tests/tools/ session-card tests, .claude/agents/session-*.md

## Assumptions / Open Questions
Which wording to cut is the implementer's proposal, reviewed by the planner (and the designer for function text).

## Durable state, lifecycle and clocks
None.

## Problem
The six rpg cards sit at the cap. One more owned path pushes them to 457-462 and 14 tests go red, so lane A dropped the line from its min_events PR.

## Approach
Find repeated or long phrases in the shared render (function and domain lines, the Needs-the-user line, path counts) and shorten them across all cards. Measure tokens with the existing test helper before and after.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
