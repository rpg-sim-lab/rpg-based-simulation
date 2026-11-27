---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES
phase: open
date: 2026-11-27
tags: [cognition]
---

# TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES

## Title
Pass perceived neighbours into the domain phases (combat risk first), so they stop reading bodies they don't perceive.

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-27, deferred out of PERC-02b (TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION) by rpg-designer's ruling (relayed 2026-11-27; drafts/rpg-designer-perc02b-rulings-ownjob.md 3415bb88 plus the follow-up message). There, three decision reads sit in the domain layer BELOW src.engine and can't import src.engine.perceived_neighbours without new upward ignore_imports rows (baseline growth, ruled out):
- D22 combat_engagement/phase.py:332, the per-actor risk belief over nearby_entities r=10, called from pipeline.py:323;
- D24 strategy/role_model_phase.py:32, highest evolution_level in r=10, called from pipeline.py:187;
- D25 the domains/cooperation radius part, called from pipeline.py:220.
Each phase iterates its subjects internally. PERC-02b ships them as named K-rows in the P1 allowlist with their behaviour unchanged.

## Scope
- The pipeline builds a per-tick memo (subject_id, radius) → perceived_neighbours, and passes it as an optional parameter into the three phases.
- D22 FIRST: it's the combat risk belief, so a body can still weigh hostiles it doesn't perceive. That's RPG-core.
- Then D24, then D25's radius part only: cooperation's trust (memory) part stays, and its Euclidean cell grid doesn't fold into perceived_neighbours.
- Update the access-audit declarations (declarations.py:44/48/57) to the new signatures. Remove the K-rows from the P1 allowlist.

## Out of Scope
- New ignore_imports rows.

## Acceptance Criteria
- The P1 allowlist test has no D22/D24/D25 K-rows.
- An own-job read per moved site: PN 0 violations.
- import_contracts 0 broken with no new row.

## Related Tickets
- TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
- overlap scan: none known.

## Related Docs
- docs/guidelines/intentional_divergences.md (the PERC-02b entry), docs/engine/known_limitations.md

## Related Stored Artifacts
- PERC-02b staging artifacts (investigation.md rows D22/D24/D25)

## Related Code Areas
- src/engine/pipeline.py, src/domains/combat_engagement/phase.py, src/strategy/role_model_phase.py, src/domains/cooperation/phase.py, src/engine/access_audit/declarations.py

## Assumptions / Open Questions
- The memo's cost vs today's per-actor nearby_entities: report it as a perf FLAG (non-functional).

## Durable state, lifecycle and clocks
- None new unless stated in Scope.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
