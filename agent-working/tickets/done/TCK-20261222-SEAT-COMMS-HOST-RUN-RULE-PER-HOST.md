---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-SEAT-COMMS-HOST-RUN-RULE-PER-HOST
phase: done
date: 2026-12-22
tags: [ai, governance, delivery]
---

# TCK-20261222-SEAT-COMMS-HOST-RUN-RULE-PER-HOST

## Title
Make the implementer card's test-run line host-neutral and state the per-host run rule in delivery_process.md "Short path"

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P1

## Route
R2

## Estimate
files 4; src 0; layers 1

## Request Summary
The C3 go-live (TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE, #1202) put "Run tests only via `host_ask.sh`." on every implementer card. The ubuntu lead (12-22, relayed by lead-planner-u24) says this is wrong for ubuntu seats. The queue is a local TSV ledger with a runner on u24, and ubuntu has no install, no runner and no approver, so an ubuntu seat cannot file into it.

Ubuntu's rule, until the owner decides otherwise:
- Scoped pytest runs directly.
- Any measurement, long or behaviour kit first needs a host-slot grant from the ubuntu lead.
- It then runs detached (systemd-run scope, taskset, MemoryMax), one at a time, with a /data floor and cleanup by run id.

Lead-planner-u24 asked for the fix to ride the next agent-working PR. The 456-token card budget is binding: rpg-implementer-ubuntu is at 452.

## Scope
1. **Implementer function card** (`docs/guidelines/session_roles/functions/implementer.md`, `## Card`): replace "Run tests only via `host_ask.sh`." with a host-neutral pointer of the same or fewer tokens: "Test runs: `delivery_process.md`, Short path." Update the Reference line that names the pointer.
2. **`docs/guides/delivery_process.md`, "Short path (R0, R1)":** state the host-queue sentence as the u24 rule ("On u24: ..."). Add the ubuntu rule above as a second sentence ("On ubuntu: ..."). Keep the rest of the sentence unchanged.
3. Regenerate the cards with `tools/sessions/generate_agents.py`. Measure the largest card per function with card.py's `estimate_tokens`; all must be at or under 456 and no larger than before this change.
4. The planner pointer ("Host jobs: `delivery_process.md`, Short path.") is already host-neutral. Leave it unchanged.
- Rule A (owner #1093 7933612626, via the lead): a card line and a `delivery_process.md` paragraph after Short path say that a refused or owner-only action goes at once to the planner and host lead (action, refusal, the owner's sentence), then the seat stops. Implementer card carries the line itself; the planner card carries the pointer "Refused or owner-only action: Short path.". Text moved off the cards goes word for word into the function files' Reference.

## Out of Scope
- Any change to the host queue code (C3b, TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT).
- A queue install on ubuntu. That would be an owner call.
- `agent-working/lead/rules_in_force.md` (lead's).

## Acceptance Criteria
- [x] AC1: No implementer card names `host_ask.sh`. Every implementer card points to "Short path".
- [x] AC2: "Short path" carries an "On u24" rule and an "On ubuntu" rule, the ubuntu rule as stated in Request Summary.
- [x] AC3: Card sizes are measured and listed in the ticket: none over 456, none larger than at 446bb6757.
- [x] AC4: The card tests pass through the host queue (`tests/tools/test_session_*.py`, `tests/tools/test_host_queue_*.py`).
- [x] AC5 (#1093 7933612626): the Short path paragraph "Refused or owner-only actions" exists; the implementer card carries "Refused/owner-only action: message planner + host lead (action, refusal, owner's sentence); never bypass."; the planner card carries the pointer; the moved phrases are in the Reference sections of implementer.md and planner.md; largest implementer card 453, largest planner card 454, none over 456 (ubuntu lead OK via agent-working-planner-u24).

## Related Tickets
- TCK-20261222-SEAT-COMMS-HOST-QUEUE-C3-GO-LIVE (#1202), which added the line.
- TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT (C3b).
- TCK-20261219-SEAT-COMMUNICATION-EPIC.

## Related Docs
- `docs/guides/delivery_process.md` ("Short path (R0, R1)").
- `docs/guidelines/session_roles/functions/implementer.md`.
- `docs/guidelines/session_roles/host_suffixed_twins.md`.

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261219-SEAT-COMMS-HOST-QUEUE-PORT/rule_text_draft.md`.

## Related Code Areas
- `tools/sessions/generate_agents.py`, `tools/sessions/card.py`, `tools/sessions/cards/**` (generated), `.claude/agents/**` (generated).

## Assumptions / Open Questions
- Do this only after #1202 merges, on a branch off the merged main.
- The ubuntu rule is the ubuntu lead's statement. Its wording in "Short path" goes to lead-planner-u24 before merge.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
docs/guidelines/session_roles/functions/implementer.md:14: Every implementer card tells ubuntu seats to file runs with `host_ask.sh`, but ubuntu has no queue, so the rule cannot be followed there.

## Approach
Make the card line a host-neutral pointer, and state one run rule per host in "Short path".

## Revert Path
Revert the commit; the cards regenerate from the reverted sources.

## Implementation Notes
The ubuntu lead's OK of the "On ubuntu" wording came via lead-planner-u24 on 2026-12-22, with two additions: `--basetemp` on /data, and the #715 7189519258 S11 / #1045 7412804725 S12 citations.
Card line is "Test runs: Short path." (the longer form with `delivery_process.md` made cards 3-4 tokens larger than at 446bb6757; planner OK'd the short form). The Reference line names delivery_process.md. Short path edited in delivery_process.md with On u24 / On ubuntu rules.


## Test Summary
AC3 measured card tokens (compose_card, at 446bb6757 -> now), max 448, none larger:
- rpg-implementer: 449 -> 446
- rpg-implementer-ubuntu: 452 -> 448
- agent-working-implementer: 444 -> 440
- testing-implementer: 387 -> 384
- codebase-implementer: 380 -> 377
- asset-implementer: 387 -> 384
- perf-implementer: 386 -> 383
- architecture-implementer: 405 -> 402
- architecture-implementer-u24: 411 -> 408
- platform-implementer: 408 -> 405
- platform-implementer-u24: 414 -> 411
- agent-working-implementer-u24: 441 -> 438
After Rule A (AC5): largest implementer 453 (rpg-implementer-ubuntu), largest planner 454 (rpg-planner-ubuntu); budget 456.
AC4 card tests: q234 (head d4282631e, through the queue): 1404 passed, 1 skipped (live-lib compare), covering tests/tools/test_session_*.py and test_host_queue_*.py. Also in q237 (958eecb39): 46 passed.

## Files Changed
docs/guidelines/session_roles/functions/{implementer,planner}.md, docs/guides/delivery_process.md, tools/sessions/cards/** (generated).

## Completion Summary
Short path carries the u24 and ubuntu run rules and the Rule A paragraph (owner #1093 7933612626, ubuntu lead OK via agent-working-planner-u24); cards regenerated and within budget.
