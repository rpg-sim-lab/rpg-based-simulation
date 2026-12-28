---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG
phase: open
date: 2026-11-29
tags: [cognition, lifecycle]
---

# TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG

## Title
Parents of kinds that care for their young stay near them and defend them.

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-29. Deferred to the post-M1 cognition plan, at the TOP of that list (owner #715 7242668577, the F1 condition, confirmed with option B in 7243168993).
Found by the #1020 newborn-death diagnosis (the designer's pre-registered rule F1: "no protect-young mechanism exists at all", a design gap, not a HARD on #1020).
Evidence (inspected, lane C, /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md 7522a687):
- **No kin-based behaviour exists.** "kin" and "offspring" have 0 hits in src. parent_a_entity_id and parent_b_entity_id are read only by births (state, builder, generator, archetype_factory, patches, body) and by ai/coming_of_age.py, never by targeting, appraisal or hostility.
- **The nearest behaviour** is src/engine/tactical.py:581-612: a group PROTECTOR guards the leader or a wounded ally of its own group. It's gated by the combat role and wounds, not by kin or life stage.
- ObjectiveKind.PROTECT (src/core/strategic.py:129) exists but is never read.
- **Parent behaviour, executed:**
  - On #1020's head, both parents were dead before their young died. The father was killed at t111, before the births. The mother fought in place 3-4 tiles from the young and died at t131.
  - On main, the father was alive 3 tiles from a dying newborn, at hp 10, and didn't engage.
  - No parent moved toward its young or the killer in either world.
- **World-rule constraint (inspected):** FAM-01 (docs/world_rules/social-lineage/family-kinship.md) says biological parentage implies no affection or loyalty by itself. So care must be a declared property of a kind or profile (data), not a blanket rule for every parent. Fantasy kinds differ: undead, constructs and demons may have no young or no care.

## Scope
- Design first (rpg-designer, with the cognition plan): which kinds declare parental care, and what it means: stay within a radius of dependent young, put itself between the young and a perceived acting hostile, defend, and flee together with the young. The data shape goes in content.
- Wire it through the cognition/strategy layer as an enduring direction (Strategic/Tactical rule: strategy owns the enduring "care for my young", tactics execute guarding). Don't stack tactical scoring.
- Feeding (added 2026-12-22, designer ruling on whether a child may work a shift): a kind that declares parental care also gives food to its dependent young. The food is the giver's own and moves as a typed transfer (SURV-06 "Receive: help from kin"); nothing is created. It applies to every kind that declares care, wolves as well as people. It adds a way to eat and closes none: an orphan, or a child whose parents have nothing, still forages or works a paid shift. The design goes to the owner through the lead, because players will see it.
- Tests: a caring parent with a dependent young and an acting hostile nearby moves to defend or guard; a non-caring kind doesn't; when the young comes of age, the care ends.

## Out of Scope
- A newborn's own flight: TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS (HARD, M1).
- Social parenthood, adoption and household rules beyond the biological-care data (FAM-01's other facts).

## Acceptance Criteria
- A designer ruling and a data declaration of parental care per kind; FAM-01 is respected.
- The behaviour lands through strategy (an enduring care direction) with tactical execution; tests cover care, no care, and the end of care at coming of age.
- A measured signal on a births world: young survival with care vs without, reported (balance is not gated).

## Related Tickets
- TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (#1019)
- TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT (#1020; its known-limits line cites this ticket)
- overlap scan: search_docs ("parents defend protect young offspring kin"). The hits are the reproduction tickets (spawning only) and FAM-01, so none is a duplicate.

## Related Docs
- docs/world_rules/social-lineage/family-kinship.md (FAM-01)
- docs/mechanics/04_strategic_cognition.md, docs/mechanics/07_social_political_dynamics.md (party coordination)
- docs/brainstorm/codex/2026-08-27-core-rpg-new-idea-portfolio.md §I (Caregiving and rescue)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/m1close/newborn_deaths_calibration_diagnosis.md (7522a687); drafts/rpg-designer-newborn-deaths-read.md (d697e246)

## Related Code Areas
- src/engine/tactical.py (Guarding Logic 581-612), src/core/strategic.py (ObjectiveKind.PROTECT), src/ai/coming_of_age.py, src/world/births.py, src/content (kind/profile data)

## Assumptions / Open Questions
- Is care per kind, per profile, or per individual temperament? The designer rules.
- Does care need a durable "dependent of" relation, or is it derived at read from parent ids plus life stage? (Durable State Rule: whichever is chosen gets a typed model.)

## Durable state, lifecycle and clocks
- To be stated at plan time. Care ends at coming of age; the life-stage boundaries come from data.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** The planner paused it. Its condition (wolves hold their land) is met by #1408, but it is not in the owner's present order. Keep in mind: The design in parents_and_young_design.md; parked branch de8dd4e40e.

## Test Summary

## Files Changed

## Completion Summary

## Ruling 2026-12-25
Built right after wolves hold their land (TCK-20261225-A-TERRITORIAL-BODY-HOLDS-ITS-OWN-LAND), before plans. (Owner, #1093 8067514804.)
Design: docs/plans/systemic_world/parents_and_young_design.md, with rpg-planner's three answers at its end.
