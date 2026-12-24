---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING
phase: done
date: 2026-12-23
tags: []
---

# TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING

## Title
A catalog that fails its load checks stops the kernel from starting, instead of being logged and used

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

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
- Counted on 2026-12-24: 2, both in test_kernel_with_a_refused_catalog.py, which pinned the old behaviour on purpose. Method: the warmup call recorded in the 74 unit, integration, mechanic, SimQ and perf test files that change the working folder, patch the content or touch the installed catalog (1132 tests, slow ones left out). A test that does none of these reads the shipped content, which loads strictly.

## Durable state, lifecycle and clocks
No new durable state.

## Problem
Settings checks are written as "refused at load", but the kernel turns the refusal into a log line and runs on.

## Approach
Count the tests that hit the except today (2), load the content strictly at the start of the kernel's construction, and remove the except.

## Revert Path
Revert the one commit.

## Implementation Notes
2026-12-24, from the independent review of the guild join PR (run, not only read):
- Join and visit both 25, no catalog installed before: the kernel is built with the warning, and its first tick raises `ContentHotPathViolation`, which names the warmup and not the content file. With a good catalog installed before, ticks go on with the old one. Both are pinned in tests/integration/content/test_kernel_with_a_refused_catalog.py; this ticket changes that file.
- Before the guild join PR a catalog that the engagement hold check refuses stayed installed; since then it is not.
- OPEN QUESTION, no code here (rpg-planner-ubuntu, 2026-12-24): is there an upper bound for the guild utilities? `join_utility` 500 passes the schema and the check and would outscore hunger and danger; so does a pair below the floor a winning goal needs, which then never wins. src/content/validator.py has no check of the pair.

Decisions of rpg-planner-ubuntu, 2026-12-24 (order agreed with rpg-planner):
1. Scope 3 covers every shipped content family, items.yaml included. A file that cannot be read or parsed stops the kernel from being built, with the original error and the file's name. No fallback to items in code.
2. The measurement below is recorded.
3. The tests that build a kernel on content that warmup cannot load are counted first.
4. The guild utility upper bound stays an open question: no code, one line in the PR notes.
5. No goal, strategy, cognition or tactical code.
One PR with TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES. Evidence: CI, one real-kernel scenario with a control, one independent review; the scenario on the shipped catalog, branch against main, stands for the gate-world hashes.

What was built:
- `Kernel.__init__` calls the warmup first, with no `except`. It was near the end, where the recorder threads were already started.
- The warmup loads with the existing `load_all(strict=True)`. That also refuses a duplicate id, a yaml file no family registers, a missing required file and an empty required family; the shipped content passes. In strict mode the file errors are now raised before the reproduction and risen cross-checks, which would have hidden an unreadable file behind "not declared".
- `configure_behavior_consumers` holds the checks that can refuse, so it is called first; the faction service and the terrain costs follow.
- Limits: in docs/engine/kernel.md. The independent review ran each one. The largest: the item registries are filled at import, so an items file that is unreadable then and repaired before the kernel is built gives a kernel with an empty item table. Not closed here: it needs a rule for when the registries are seeded again, which is a question for rpg-planner-ubuntu.

## Test Summary
- Refusal tests: 54 of them fail on main's code and all pass here. They cover a guild tie, a too short engagement hold, a rejected field, a missing required file, an unreadable file of every registered family, and no thread or consumer left behind.
- Real kernel, 200 ticks, seed 42, main a8d691181 against this branch: every per-tick hash is equal in frontier_marches (last 8a7f8966a672) and in the hand-built shop scene (last 3129246a156a). Control, items.yaml unreadable: main runs all 200 ticks on 19 items from the item code; here no kernel is built and the error names the file.
- 891 passed, 65 skipped, 1 xfailed in the unit and integration files that build a kernel (before the last merge of main); 1552 passed in architecture, content, core and the danger-report tests (after it). Slow tests were not run here.
- Independent review: the core change is sound. Its five findings are answered in the docs text and the limits; none needed a code change.

## Files Changed
src/content/{repository,warmup}.py, src/engine/{kernel,behavior_consumers}.py, the refusal test, kernel.md, pipeline_contract.md, items_and_inventory.md, divergences 2.287 and 2.292, INFRA-202.

## Completion Summary
A kernel whose shipped content is refused is not built, and the error says what is wrong. No behaviour changes on the shipped content.
