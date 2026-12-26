---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID
phase: done
date: 2026-12-26
tags: []
---

# TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID

## Title
Quests can be done and are paid

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 25; src 200-400; layers 3

## Request Summary
PR 1 of TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD. Quests carried no objective, several could never be completed, and a placeholder building id meant no holder paid their coin.

## Scope
Offer only quests with a progress rule, each with its objective, to a body that keeps coin, one at a time, paid by the visited hall's holder; templates and numbers in the catalog; experience one plain number.

## Out of Scope
Pursuit of a held quest and its expiry (PR 2, the parent ticket).

## Acceptance Criteria
- Only survey and wolf cull are offered, each with an objective.
- No offer when the hall has no holder, the holder cannot pay, or the body keeps no coin or already holds a quest.
- A survey completes in the running game when the body is at its place; before, none could.
- A completed survey moves coin from the holder's treasury to the body; total coin is unchanged.
- A hall visit is bid for only when the hall can give a quest or a new vein lead.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD

## Related Docs
docs/simulation/quest_contract.md; docs/mechanics/04_strategic_cognition.md; docs/guidelines/intentional_divergences.md 2.304

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261226-QUESTS-CAN-BE-DONE-AND-ARE-PAID/
- agent-working/stored_artifacts/TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD/plan.md

## Related Code Areas
src/town/quest_offer.py, src/town/guild.py, src/quests/generator.py, data/content/strategy/

## Assumptions / Open Questions
None open. Experience 33 is the owner's "use simple" ruling of 2026-12-26.

## Durable state, lifecycle and clocks
No new durable field. The quest record now carries its objective and posting hall from the start.

## Problem
Bodies took quests that could not be completed and that no one paid for.

## Approach
One offer predicate, the hall's holder as payer, an objective per offered quest, numbers in data.

## Revert Path
Revert the PR's commits; old saves load either way.

## Implementation Notes
Design-fit: not triggered, because no new durable field, no shared mechanism and no cross-domain seam. A town treasury that pays quests has less for wages; a short treasury records an owed debt. A quest in an old save with no objective keeps its slot until PR 2. The changed test rows are listed in the parent ticket's Test Summary.

## Test Summary
tests/unit/quest/test_quest_offer.py and tests/mechanic_scenarios/test_a_guild_quest_is_paid_by_the_town.py (staged town with control; offer on the compiled frontier world).
Short kit on 7d90e2a48 (before main 5f60d6ae5 was merged in); its result and CI are in the PR.

## Files Changed
`data/content/strategy/guild_settings.yaml`, `data/content/strategy/quest_templates.yaml`, `registries/mechanisms.yaml`, `src/ai/goals/scorers.py`, `src/content/guild_affinity.py`, `src/content/guild_schema.py`, `src/content/matrix_settings.py`, `src/content/repository.py`, `src/content/schema.py`, `src/engine/domain/movement_actions.py`, `src/engine/domain_logic.py`, `src/engine/pipeline_phases/guild_visit.py`, `src/engine/pipeline_phases/quests.py`, `src/quests/generator.py`, `src/town/guild.py`, `src/town/quest_offer.py`, tests and docs.

## Completion Summary
Only survey and wolf cull are offered, each with its objective, paid by the town from its treasury. Watch: wages where quests are paid; wrong if wages stop there.
