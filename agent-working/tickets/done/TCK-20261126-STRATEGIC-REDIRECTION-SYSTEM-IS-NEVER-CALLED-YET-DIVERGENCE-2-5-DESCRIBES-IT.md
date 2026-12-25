---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT
phase: done
date: 2026-11-26
tags: [cognition]
---

# TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT

## Title
StrategicRedirectionSystem is never called by the pipeline, yet intentional divergence 2.5 describes it as live behaviour.

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26, DEFERRED until after M1 (owner #715 7187036170). rpg-designer classed it SKIPPABLE: a non-behaviour cleanup.

Evidence (inspected, a source read by rpg-implementer at 4af5ef2a3 and f5a520daf; also executed as a 0-call count on a read-only wrapper in the DEATH-CLOSES smoke and STAGE=1 runs):
- No pipeline phase calls StrategicRedirectionSystem.
- The only references outside its own file and its re-export shim are a comment at intelligence.py:518, "Hoisted logic from StrategicRedirectionSystem", and a "redirection" domain name in dirty.py.
- docs/guidelines/intentional_divergences.md §2.5 "Proactive Strategic Redirection" still names `StrategicRedirectionSystem` as the new behaviour.

## Scope
- Confirm the hoisted logic in intelligence.py carries the §2.5 behaviour. If it does, point §2.5 (and any Bible/parity text) at the real code. If it doesn't, record the behaviour as missing.
- Remove the dead class and its shim (or mark it with the retire path), plus the unused dirty.py domain name if it's unused.

## Out of Scope
- Changing redirection behaviour.

## Acceptance Criteria
- §2.5 and the parity ledger cite the code that actually runs.
- The dead class is gone or tracked for retirement, with no behaviour change (run hash equal).

## Related Tickets
- TCK-20261031-DEATH-CLOSES-NO-PROJECT (found it)
- TCK-20261109-AN-ADVISORY-GUARD-LISTS-TESTS-WHOSE-SUBJECT-SYSTEM-THE-PIPELINE-NEVER-RUNS (same family)
- overlap scan: search_docs run 2026-11-26, no duplicate.

## Related Docs
- docs/guidelines/intentional_divergences.md §2.5
- docs/simulation/intelligence_system_contract.md

## Related Stored Artifacts
- None.

## Related Code Areas
- StrategicRedirectionSystem (src/systems/strategic_systems/), intelligence.py:518, dirty.py

## Assumptions / Open Questions
- Do any tests still instantiate the dead class directly? If so, they test code the pipeline never runs.

## Durable state, lifecycle and clocks
- None.

## Implementation Notes
- Not started.

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
Merged into TCK-20261117-EVALUATE-ALL-STRATEGIC-INTENTS-IS-DEAD-CODE-THAT-SKIPS-THE-SUSPENSION-EXPIRY, which carries what is left: make divergence 2.5 and the parity ledger cite the code that runs, and remove the uncalled redirection class (or track it) with the run hash equal. Evidence for the merge: The dead-code ticket already covers retiring this class; carry the divergence text fix with it. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261126-STRATEGIC-REDIRECTION-SYSTEM-IS-NEVER-CALLED-YET-DIVERGENCE-2-5-DESCRIBES-IT: merge into TCK-20261117-EVALUATE-ALL-STRATEGIC-INTENTS-IS-DEAD-CODE-THAT-SKIPS-THE-SUSPENSION-EXPIRY
```
