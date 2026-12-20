---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-READS-COMPLEXIPY-ROWS-AND-STOPS-WHEN-HEALTH-FAILS-WITH-NO-PARSED-ROW
phase: done
date: 2026-12-20
tags: [testing]
---

# TCK-20261220-THE-BEHAVIOUR-KIT-STATIC-STAGE-READS-COMPLEXIPY-ROWS-AND-STOPS-WHEN-HEALTH-FAILS-WITH-NO-PARSED-ROW

## Title
The behaviour kit's static stage reads complexipy rows and stops when health fails with no parsed row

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
Found by rpg-implementer-2 and confirmed by rpg-planner on q129/q134: `static_stage.parse_health` drops every complexipy row, so a code-health regression shows the static verdict as PASS. rpg-planner's approval relied on that PASS.

## Scope
1. `tools/test_architecture/behaviour_kit/static_stage.py`: `_HEALTH_ENTRY` accepts the row with no line number, `  <path> <Symbol> [<tag>] <value> > ceiling <n>`, as well as `<path>:<line> ...`. The key is path + symbol + tag, with no line or value, so a moved line does not make a new finding.
2. Cross-check: if the health summary line says FAIL with N new/worse blocking rows, but parse_health found fewer blocking rows than N, the stage is a STOP ("health parser fell short: summary says N, parsed M"). It is never PASS. Any future row shape the regex does not know then fails loudly.
3. Tests (tests/tools): a fixture cut from q134's real `health_head.out` (path-only complexipy row under WORSE, path:line jscpd rows under NEW report-only) gives one blocking WORSE finding for `InteractionPhase.route_interaction_intent`. The mutant: a function pushed over its complexipy ceiling in a fixture shows as a finding. Then the shortfall STOP. Existing path:line cases stay green.

## Out of Scope
Kit #2/#3 stages; codebase.health itself; lane B's workaround file (rpg drops it after this merges).

## Acceptance Criteria
- AC1: q134's `health_head.out` fixture gives a FINDING for route_interaction_intent (32 > 28), and q134's base fixture gives its own rows; the verdict compares base and head as before.
- AC2: a FAIL summary with fewer parsed blocking rows is a STOP, with its own test.
- AC3: CI green (tests/tools, mypy, code health). No host run needed: parser-only, fixtures from real outputs.

## Related Tickets
TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (merged #1166, introduced the parser).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md

## Related Stored Artifacts
Evidence (measurement disk): people-taboo/out_verify1/static/health_head.out, q129/q134 (rpg lane B).

## Related Code Areas
tools/test_architecture/behaviour_kit/static_stage.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
`_HEALTH_ENTRY` (tools/test_architecture/behaviour_kit/static_stage.py:62) requires `path:<line>`; complexipy rows carry no line, so they are dropped and a WORSE cognitive-complexity row reads as PASS.

## Approach
Accept both row shapes; key without line and value; STOP when the summary's blocking count exceeds the parsed count.

## Revert Path
Revert the PR; the kit goes back to dropping complexipy rows. Lane B keeps its separate health file meanwhile.

## Implementation Notes
`_HEALTH_ENTRY` takes the line number as optional. `Health` gains `expected_blocking` (the summary's new + worse - report-only) and `parsed_blocking`; `_compare` appends a STOP per side when parsed < expected, and the stage status is STOP when any stop exists. Fixtures: q134's real head and base health outputs (byte copies).
## Test Summary
tests/tools/test_behaviour_kit_parts.py: lineless complexipy row is a blocking entry keyed by path, symbol and tag; both row shapes; the stage reports the finding; a shortfall is a STOP. CI by dispatch on the branch (run 50604494981): all jobs green; no local pytest, no host run.
## Files Changed
tools/test_architecture/behaviour_kit/static_stage.py; tests/tools/test_behaviour_kit_parts.py; tests/tools/fixtures/behaviour_kit/q134_health/; fixtures README; this ticket.
## Completion Summary
AC1-AC3 met. Known limit: the shortfall check counts rows against the summary of each side, so a summary line without counts skips the check (the summary regex is required to pass the step anyway).
