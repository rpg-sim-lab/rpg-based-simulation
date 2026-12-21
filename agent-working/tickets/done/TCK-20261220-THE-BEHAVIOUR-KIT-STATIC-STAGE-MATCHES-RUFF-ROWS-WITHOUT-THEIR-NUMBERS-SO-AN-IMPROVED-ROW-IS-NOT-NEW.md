---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-MATCHES-RUFF-ROWS-WITHOUT-THEIR-NUMBERS-SO-AN-IMPROVED-ROW-IS-NOT-NEW
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-MATCHES-RUFF-ROWS-WITHOUT-THEIR-NUMBERS-SO-AN-IMPROVED-ROW-IS-NOT-NEW

## Title
The behaviour kit static stage matches ruff rows without their numbers, so an improved row is not new

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Filed by testing-planner from rpg-planner's finding of 12-20 (lane B kit q147); dispatched to testing-implementer after #1180. In q147 (/mnt/data2/rpg-measure/midrun-senses/out_verify2/static/report.md lines 34-35), the kit reported two ruff FINDINGS that were pre-existing rows which had improved. At base, `src/worldbuilding/compiler.py` `compile` had "too complex (46 > 10)" and "Too many branches (46 > 12)"; at head both read 45. rpg-planner had to accept the run by hand.

## Scope
1. `tools/test_architecture/behaviour_kit/static_stage.py` `parse_ruff`: key each row on path + rule code/name + the message with its numbers replaced (for example `(# > #)`), and keep the row's first number as its value.
2. `_compare` for ruff: a row is a FINDING when its key's count rises on head, or when the same key's values get worse (sorted head values compared pairwise with sorted base values; any head value above its base partner is worse, reported as "grew a -> b"). An improved or unchanged value is not a finding; it may be a note.
3. mypy rows: check whether mypy messages carry counts the same way. If none do, leave the mypy comparison as is and say so in the ticket.
4. Tests in tests/tools: an improved count gives no finding, a worse count gives one "grew" finding, a new row gives a finding, and the q147 two-row fixture (taken from the real q147 static .out files, not hand-written) gives no finding.

## Out of Scope
The code-health comparison, which already keys without numbers (static_stage.py:87). Other stages.

## Acceptance Criteria
- AC1: the q147 base/head ruff outputs, used as fixtures, produce no ruff finding.
- AC2: a value that rises on the same key produces exactly one finding naming both values.
- AC3: a new row and a higher row count are still findings.
- AC4: CI green on the branch (tooling that imports no src: CI instead of a host slot).

## Related Tickets
TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (#1166, static stage); TCK-20261218-THE-BEHAVIOUR-KIT-TESTS-STAGE-RUNS-TOUCHED-DOMAINS-WITH-SLOW-TESTS-AND-COMPARES-REDS-WITH-BASE (#1180).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/test_architecture/behaviour_kit/static_stage.py; tests/tools/

## Assumptions / Open Questions
Ruff's complexity rows name the function only in some messages (C901 does, PLR0912 does not), so two functions in one file with the same rule share a key. Pairwise sorted values handle that without a symbol.

## Durable state, lifecycle and clocks
None.

## Problem
tools/test_architecture/behaviour_kit/static_stage.py:51 `parse_ruff` keys a row on its whole message, numbers included, so "(46 > 10)" at base and "(45 > 10)" at head are different rows and the improved one reads as new.

## Approach
Key on the message without its numbers; compare the numbers as values.

## Revert Path
Revert the PR; ruff rows match on their full text again.

## Implementation Notes
- `parse_ruff_values` keys a row on path + message with numbers replaced by `#` (`\b\d+\b`, so a name like `x2` stays whole) and keeps each row's first number and full text, largest first. `_compare_ruff` replaces the ruff half of `_compare`: a key with more rows on head is a finding (the head row beyond the base count, xN when several); head values above their sorted base partners are one "grew a -> b" finding each; a lower value is a note ("ruff (improved)"). `parse_ruff` (full text) stays for its existing tests.
- Scope item 3, mypy: mypy rows (`path:line: error: message  [code]`) carry no counts of the ruff `(N > M)` kind, so the mypy comparison is unchanged (kept as full-row multiset).
- Fixture: real q147 ruff_base.out and ruff_head.out, copied unchanged into tests/tools/fixtures/behaviour_kit/q147_static/.
- Carried by dispatch (testing-planner, 2026-12-20): docs/plans/test_architecture/standard_behaviour_kit.md, copied unchanged from testing-planner-parking (e4208c4d3); it never landed.

## Test Summary
CI only (no src import). New tests in tests/tools/test_behaviour_kit_parts.py: the real q147 pair gives no finding (and the improved note); a rising value on one key is one finding naming both values; a new row and a higher row count are findings; two rows on one key pair largest with largest. Run: see the PR's CI.

## Files Changed
tools/test_architecture/behaviour_kit/static_stage.py; tests/tools/test_behaviour_kit_parts.py; tests/tools/fixtures/behaviour_kit/q147_static/{ruff_base.out,ruff_head.out,README.md}; docs/plans/test_architecture/standard_behaviour_kit.md (carried, unchanged); the ticket.

## Completion Summary
The static stage no longer reports an improved ruff row as new: ruff rows match without their numbers and are compared by value.
