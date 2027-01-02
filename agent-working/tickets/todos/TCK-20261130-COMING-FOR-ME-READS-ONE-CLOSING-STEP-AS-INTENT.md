---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT
phase: open
date: 2026-11-30
tags: [cognition]
---

# TCK-20261130-COMING-FOR-ME-READS-ONE-CLOSING-STEP-AS-INTENT

## Title
'Coming for me' reads one closing step as intent; consider repeated closing, approach direction and sustained proximity, never the other body's task or target

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-30. HELD: deferred to the post-M1 cognition rework, not M1 (owner #715 7267456237, via lead-planner-u24). It's from an external AI review of #1024 (PERC-02b, approve, follow-ups only), an item no existing ticket covered.

src/engine/tactical_threat.py `coming_for` (PERC-02b) is true when the other body's last step closed the distance, or when it hit within the window. A single closing step is weak evidence: a passer-by that steps once toward the subject reads as hostile intent. That feeds appraisal THREATENING and `hostility.is_engaged`.

Overlap scan: search_docs (saliency top-K cap, perceived neighbours, coming_for, closing step intent) found TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT (done) and the PERC-02 tickets (done). Nothing open covers it.

## Scope
1. Show it (executed): a passer-by's single closing step makes the subject read THREATENING or engaged. Show the downstream effect (flee, held step).
2. Design (cognition plan): an observable-intent signal built from repeated closing over N ticks, approach direction (heading at the subject), and sustained proximity. It must still never read the other body's task, target or movement mode. If it needs a short history, that's typed state.
3. Build it with tests: a passer-by isn't read as coming for the subject; a real approacher still is; the existing #1024 tests keep their assertions.

## Out of Scope
- Any M1 change. This waits for the cognition plan.
- Reading another body's task, target or intent. A decision reads only what the body can observe (PERC-02b).

## Acceptance Criteria
- Designed with the cognition plan (rpg-designer), then built with tests that build the failing shape and show the decision-critical outcome.
- Docs: ch04 and the strategic_cognition ledger, plus a divergence entry if behaviour changes.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION (#1024, PERC-02b)
- TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT

## Related Docs
- docs/mechanics/04_strategic_cognition.md (perception), docs/guidelines/intentional_divergences.md 2.211

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION/

## Related Code Areas
- src/engine/tactical_threat.py (coming_for, closed_the_distance), src/engine/appraisal.py, src/engine/hostility.py (is_engaged)

## Assumptions / Open Questions
- HELD until the post-M1 cognition plan. The plan sets its order.

## Durable state, lifecycle and clocks
- To be stated at plan time. Any state that lasts across ticks (attention memory, an approach history) needs a typed model, a lifecycle and tests.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Still so: one closing step counts as intent (`observed_acts.py:24-38`).
