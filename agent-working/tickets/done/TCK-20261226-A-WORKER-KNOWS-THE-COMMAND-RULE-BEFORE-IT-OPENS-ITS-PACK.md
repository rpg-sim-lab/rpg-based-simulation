---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WORKER-KNOWS-THE-COMMAND-RULE-BEFORE-IT-OPENS-ITS-PACK
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-A-WORKER-KNOWS-THE-COMMAND-RULE-BEFORE-IT-OPENS-ITS-PACK

## Title
A worker knows the command rule before it opens its pack

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
Reported by rpg-planner on 2026-12-26 from worker run r20261226155121-8b9c23.

## Scope
The start prompt of a worker, and the command test that checks it.

## Out of Scope
The rules in the pack; permission changes.

## Acceptance Criteria
1. The start prompt tells the worker to open the pack with the Read tool and to give one plain command per shell call (test).

## Related Tickets
TCK-20261226-A-WORKER-CHANGES-FILES-ONLY-WITH-EDIT-AND-WRITE

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/headless_worker.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Run r20261226155121-8b9c23 opened its pack with `cat ...; ls -R ...`. The compound command was refused and the run ended blocked (0.15 USD) before it tried its step. The rule against compound commands is in the pack, so the worker could not know it yet (tools/sessions/headless_worker.py:140).

## Approach
Say the rule in the start prompt as well.

## Revert Path
Revert the commit.

## Implementation Notes
Edited by the planner by hand. The rule now stands in two places on purpose: the prompt for the first call, the pack for the rest.

## Test Summary
Light script, `test_session_headless_worker.py` and `test_session_headless_runs.py`: 95 passed. A live worker start with the new prompt: not run.

## Files Changed
- `tools/sessions/headless_worker.py`
- `tests/tools/test_session_headless_worker.py`

## Completion Summary
Every start prompt names the Read tool and the command rule.
