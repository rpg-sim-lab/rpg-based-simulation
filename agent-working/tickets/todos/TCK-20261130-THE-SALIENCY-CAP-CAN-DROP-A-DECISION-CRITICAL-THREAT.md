---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261130-THE-SALIENCY-CAP-CAN-DROP-A-DECISION-CRITICAL-THREAT
phase: open
date: 2026-11-30
tags: [cognition]
---

# TCK-20261130-THE-SALIENCY-CAP-CAN-DROP-A-DECISION-CRITICAL-THREAT

## Title
The saliency top-K cap on perceived neighbours (DEFAULT_MAX_TARGETS = 5) can drop a decision-critical threat; perception and attention may need to be separate views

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

src/engine/perceived_neighbours.py:27 caps the perceived-neighbour view at DEFAULT_MAX_TARGETS = 5 ("the saliency cap every decision site already used"). With more than five bodies in view, a threat that matters to the decision (an acting hostile, a predator closing in) can fall outside the top five and go unseen by the decision, even though the body perceives it.

Overlap scan: search_docs (saliency top-K cap, perceived neighbours, coming_for, closing step intent) found TCK-20261020-A-DEAD-BODY-IS-NOT-A-PERCEIVED-THREAT (done) and the PERC-02 tickets (done). Nothing open covers it.

## Scope
1. Show the gap (executed): a scene with more than five perceived bodies in which an acting hostile ranks sixth or lower. Show whether the decision ignores it.
2. Design (cognition plan): separate perception (everything the gate admits) from attention (what a decision weighs). Decide whether threats get a reserved slot or bypass the cap, and set the bound that keeps it cheap.
3. Build it with tests: the capped-out threat case, plus a control where the cap still trims harmless bodies.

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
- src/engine/perceived_neighbours.py (DEFAULT_MAX_TARGETS, perceived_neighbours), src/ai/goals/perceived_view.py, src/engine/tactical_threat.py

## Assumptions / Open Questions
- HELD until the post-M1 cognition plan. The plan sets its order.

## Durable state, lifecycle and clocks
- To be stated at plan time. Any state that lasts across ticks (attention memory, an approach history) needs a typed model, a lifecycle and tests.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
