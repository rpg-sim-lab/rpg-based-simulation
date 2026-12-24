---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-A-REFUSED-CATALOG-LETS-THE-KERNEL-START-AND-FAIL-AT-ITS-FIRST-TICK
phase: open
date: 2026-12-24
tags: [content]
---

# TCK-20261224-A-REFUSED-CATALOG-LETS-THE-KERNEL-START-AND-FAIL-AT-ITS-FIRST-TICK

## Title
A refused catalog lets the kernel start and fail at its first tick

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 5; src <50; layers 2

## Request Summary
Found by the independent review of TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES. Not dispatched; two rulings asked.

1. Should a refused catalog stop the kernel when it is built, with the content file named? Today `Kernel.__init__` catches the error of the content warmup and logs "warmup() failed (non-fatal)". Then:
   - with no catalog installed before, the first tick raises `ContentHotPathViolation`, which names the warmup and not the file that is wrong;
   - with one installed before in the same process, the ticks go on with the old catalog, while the faction rules are already from the new one (the warmup installs them first) and the terrain costs are not touched.
2. Is there an upper bound for the guild utilities? `join_utility` 500 passes the schema and the check and would outscore hunger and danger; so does a pair below the floor a winning goal needs, which then never wins.

The engagement hold is affected too. Before TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES a catalog that its check refuses stayed installed, because it was installed before it was checked; since then it is not installed.

## Scope
The two rulings, then the code they ask for. The content validator may be the place for the bound and for an earlier report of the refusal.

## Out of Scope
The shipped values 26 and 25.

## Acceptance Criteria
- A refused catalog gives an error that names the content file, at the point the ruling chooses.
- No kernel ticks on faction rules of one catalog and behaviour values of another.
- The bound is ruled, and tested if there is one.
- tests/integration/content/test_kernel_with_a_refused_catalog.py says what the ruling says.

## Related Tickets
TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES

## Related Docs
docs/guidelines/intentional_divergences.md 2.287, docs/engine/kernel.md

## Related Stored Artifacts
None.

## Related Code Areas
src/engine/kernel.py, src/content/warmup.py, src/engine/behavior_consumers.py, src/content/guild_affinity.py, src/content/validator.py

## Assumptions / Open Questions
Whether any test or tool relies on a kernel that starts without its content.

## Durable state, lifecycle and clocks
None new.

## Problem
A content mistake shows up one step late, with a message about something else, or not at all.

## Approach
Rulings first. The present behaviour is pinned by the test file above.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
