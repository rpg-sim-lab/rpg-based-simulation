---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING
phase: open
date: 2026-12-23
tags: []
---

# TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING

## Title
A catalog that fails its load checks stops the kernel from starting, instead of being logged and used

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src 20-60; layers 2

## Request Summary
Found by the independent src review of the guild fix (branch rpg-ubuntu-guild-join-outweighs-visit at b26e82664), read and confirmed by rpg-planner-ubuntu on 2026-12-23. Not run.
- `Kernel.__init__` (src/engine/kernel.py, about :311-315) wraps `ContentWarmupService.warmup()` in `except Exception` and only logs "failed (non-fatal)".
- So the load-time checks in src/engine/behavior_consumers.py (the engagement hold; the guild pair after the guild fix) do not stop a kernel built from a ready state. The bad value fails later, inside a tick, or never when no body reads it.
- `warmup()` runs `configure_terrain_costs` last, so a refusal before it also skips the terrain costs.
- A record that fails its schema is dropped into `schema_errors` by the non-strict load; the checks then see no record and pass.
- After the guild fix (77ec4d010, read, not run) a refused catalog is no longer installed. So after a refusal the kernel goes on with any catalog installed earlier in the same process, while the faction semantics service already holds the refused one (warmup sets it first): two catalogs in one run, and only a log line says so. With none installed earlier, the first read loads the default catalog again, possibly inside a tick, where `load_all` is forbidden.

## Scope
1. A refused catalog stops `Kernel.__init__` with the original error, which names the file.
2. Decide which warmup failures are expected in tests (a fixture catalog, no content root) and handle those by name, not by a broad except.
3. A shipped settings family whose record was dropped by its schema is reported at warmup, naming the file and the field.
4. Warmup installs all consumers from one catalog or none of them, never a mix.
5. Correct the texts that claim a refusal "before the first tick" where they are still untrue.

## Out of Scope
- The settings values.
- The checks of the interruption settings names: TCK-20261214-A-BAD-INTERRUPTION-SETTINGS-NAME-FAILS-ON-THE-FIRST-SLEEPER-CHECK-NOT-AT-CATALOG-LOAD.

## Acceptance Criteria
- A kernel built with an equal guild join and visit pair raises at construction; the same for a too short engagement hold.
- A settings record with a field its schema rejects raises or is reported at construction, naming the file.
- After a refused warmup no consumer holds the refused catalog, the faction semantics service included.
- The shipped catalog builds a kernel as before; end-state hashes of the gate worlds are equal.
- The list of tests that relied on the swallowed error is in the PR body, each with how it was fixed.

## Related Tickets
- TCK-20261222-A-BODY-DRAWN-TO-A-GUILD-JOINS-IT-WHEN-THE-QUEST-VISIT-TIES (its load check is where this was seen)
- TCK-20261214-A-BAD-INTERRUPTION-SETTINGS-NAME-FAILS-ON-THE-FIRST-SLEEPER-CHECK-NOT-AT-CATALOG-LOAD (same aim, one file)
- TCK-20260614-CONTENT-HOTPATH-GUARD (the warmup call)

overlap scan: by file text only (todos and done for "warmup"), no duplicate; search_docs was not used because a measurement kit was running.

## Related Docs
- docs/content/pipeline_contract.md (Catalog Validation)
- docs/engine/kernel.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/kernel.py, src/content/warmup.py, src/engine/behavior_consumers.py, src/content/repository.py

## Assumptions / Open Questions
- How many tests build a kernel on a catalog that warmup cannot load is not measured. Count them first.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
Settings checks are written as "refused at load", but the kernel turns the refusal into a log line and runs on.

## Approach
Count the tests that hit the except today, narrow it to those named cases, then let the rest raise.

## Revert Path
Revert the one commit.

## Implementation Notes
2026-12-24, from the independent review of the guild join PR (run, not only read):
- Join and visit both 25, no catalog installed before: the kernel is built with the warning, and its first tick raises `ContentHotPathViolation`, which names the warmup and not the content file. With a good catalog installed before, ticks go on with the old one. Both are pinned in tests/integration/content/test_kernel_with_a_refused_catalog.py; this ticket changes that file.
- Before the guild join PR a catalog that the engagement hold check refuses stayed installed; since then it is not.
- RULING ASKED: is there an upper bound for the guild utilities? `join_utility` 500 passes the schema and the check and would outscore hunger and danger; so does a pair below the floor a winning goal needs, which then never wins. src/content/validator.py has no check of the pair.

## Test Summary

## Files Changed

## Completion Summary
