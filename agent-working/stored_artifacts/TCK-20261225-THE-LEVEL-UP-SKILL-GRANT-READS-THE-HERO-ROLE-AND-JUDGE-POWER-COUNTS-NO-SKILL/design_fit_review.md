---
status: active
layer: combat
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL
phase: open
date: 2026-12-25
tags: [combat, progression]
---

# Design-fit review (architecture-reviewer, plan stage)

A first run returned NOT REVIEWABLE (no seam list); its notes are answered in plan.md. Second run, verbatim:

DESIGN-FIT TCK-20261225-THE-LEVEL-UP-SKILL-GRANT-READS-THE-HERO-ROLE-AND-JUDGE-POWER-COUNTS-NO-SKILL
Identity: `FightBlow.skill_id` on its blow (attacker, defender, tick); `known_skill_ids` per observer and subject body.
Lifecycle: blow ids last one tick; known ids, capped at 10, are added on perceived blows and go when the `OpponentModel` is evicted.
Consumers: M1 property-bands appraisal unchanged yes; M1 content-only test kind unchanged yes (both inferred from their summaries and the plan)
Coupling: none
Accepted coupling: none
Seams: none
Principles: P5, P6, P7, P8 met
Verdict: FIT
Reason: The new field, functions and judgement fields name no kind, role or single use, and the only-strike-skills assumption has a tripwire.

Outside the verdict: the `kind_experience` difference is disclosed; it rests on rpg-planner's ruling, not an owner's. Read-only; nothing run.
