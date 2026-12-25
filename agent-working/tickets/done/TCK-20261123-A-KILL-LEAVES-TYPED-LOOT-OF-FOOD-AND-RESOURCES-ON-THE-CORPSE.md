---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE
phase: done
date: 2026-11-23
tags: []
---

# TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE

## Title
A kill's corpse carries resources from body properties beside its meat, and a quest-evidence category is defined for the quest ticket

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 14 src; src L; layers 4

## Request Summary
OWNER DIRECTION, #715 7097367374: "one kill can feed the body -> a kill spawn loot, the loot contain the quest item (if the killer holding a quest related to that) and the other parts (which can be considered as food) and other resources".

rpg-designer RULED, 2026-11-23, relayed to rpg-planner, that the loot model gets its OWN ticket and that TCK-20261123-A-BROKE-BODY-CAN-EARN-BY-TAKING-A-QUEST depends on it. The reasons:
1. Loot follows every kill (hunting, defence, a fight, a quest), and most kills hold no quest.
2. The quest ticket needs only one hook from it: a typed quest-evidence slot.
3. The food side has to land, and be measured, alone. Moving meat into loot changes who can eat it and when, which is a #995-class hunger risk.

## Scope
CORRECTED by rpg-designer, 2026-11-23: the loot already EXISTS. It is the corpse's inventory. carcass.py body_meat puts meat on it at death (BODY_AT_DEATH); the dead body's coin and goods move to it (Bible 03 l.134); the sinks are CORPSE_FOOD, CORPSE loot and CORPSE_DECAY. This ticket adds NO new container.
1. The corpse inventory gains RESOURCE items at death, beside the meat, through the same death step and ledger. body_models.yaml gains `yields: [{item, quantity}]`, empty by default, and one `body_yield` sits next to body_meat. The ledger records BODY_AT_DEATH per item and CORPSE_DECAY, with RESOURCE_DECAYED alongside MEAT_DECAYED.
2. A QUEST_EVIDENCE item category is DEFINED here but never produced here; only the quest ticket produces it. It cannot be eaten or sold: one category check in the shop law refuses its sale.
3. Kind-neutral, from body properties, never a kind name. Kinds with no flesh declare their own yield, or none. Decision 44's own-kind rule for eating stays where it is.
4. The take rule is UNCHANGED: anyone eats or loots, as on main.
5. Hash control: with every `yields` empty, the plain run equals the base.
6. For the implementer to verify (inspected, not verified): whether the legacy undeclared diet would take a non-food item. If it would, the diet gate gains one "has a food_class" check.
7. Owner questions, from the designer's draft at main-checkout .claude/handover/drafts/rpg-designer-kill-loot-design-questions.md (dbae3e67), through the lead:
   - 4 design questions: which kinds yield in slice 1; whether to use hide and bone; whether yield is independent of the cause of death; whether resources rot with the corpse.
   - 3 data values, as numbers: hide 0/1/2 by size, bone 0/1/2, and the values (hide 2, bone 1, kept below a meal).
   OWNER-APPROVED, #715 7097645868, all as recommended:
   - Which bodies: the kinds in current worlds, by declared size band.
   - Items: hide and bone.
   - Cause: none; every death yields the same.
   - Rotting: with the corpse at death + 100.
   - Hide: small 0 / medium 1 / large 2.
   - Bone: small 0 / medium 1 / large 2.
   - Base value: hide 2 gold, bone 1 gold. A large body yields 6 gold, about one shift; the owner saw this before choosing.
   OWNER CORRECTION AND DIRECTION, #715 7097661739 and 7097668921. These WIDEN the "which bodies" and "items" answers above:
   - Yields depend on what a body is MADE OF, not on size alone. Each body model declares its items (meat, hide, bone or none). Size sets only the quantity, using the approved numbers. A body with no flesh yields no meat and no hide.
   - Drops differ BY KIND, as fits a fantasy world. Examples only, not values: a skeleton gives bone and no meat; a spirit gives nothing, or a spirit-only item; a winged reptile gives scale; a spider gives silk. Kinds have their own origins, not only natural species.
   - The mechanism is rpg-designer's choice, from data, never from name checks. One option is a per-species `yields` override of the body model's default, which also solves undead sharing `spirit_body` with true spirits (inspected at main).
   - rpg-designer drafts a PER-KIND TABLE (item, quantity by size, base value). It goes to the owner as numbers BEFORE data. The approved values (hide 0/1/2, bone 0/1/2, hide 2 g, bone 1 g) stand wherever those items appear.
   PER-KIND TABLE OWNER-APPROVED, #715 7097769107, all as recommended (draft main-checkout .claude/handover/drafts/rpg-designer-kill-loot-yield-table.md, 8fb98144):
   - Mechanism: each body model has a default `yields`; a species `yields` REPLACES it; each item has one `quantity_by_size` table in items.yaml. No names in code.
   - Body defaults: humanoid bone; quadruped hide + bone; arachnid silk; winged_reptilian scale + bone; amorphous slime_gel; spirit none.
   - Species overrides: lizardfolk scale + bone; troll hide + bone; undead bone, and no meat.
   - Humanoids yield by what they are made of, like every kind: a killed human, elf or dwarf yields bone 1.
   - Spirit: nothing.
   - New items: silk 1/2/3 at 2 g; scale 0/1/2 at 3 g; slime_gel 1/2/3 at 1 g. Kept: hide 0/1/2 at 2 g and bone 0/1/2 at 1 g. Small bodies keep hide and bone at 0. A body is worth at most 8 g (dragonkin).
8. Bible ch03 and ch05, world rules and parity, updated in the same change.

## Out of Scope
- Filling QUEST_EVIDENCE, the quest match, and quest-item rules (TCK-20261123-A-BROKE-BODY-CAN-EARN-BY-TAKING-A-QUEST).
- Prices for resources.

## Slice 1 as dispatched (rpg-planner, 2026-12-25; wins over Scope 2 and criteria 3 and 4 where they differ)
- The full approved per-kind table, as data rows, in one PR. Spirits yield nothing.
- QUEST_EVIDENCE is out: the category and its shop-law refusal move to TCK-20261123-A-BROKE-BODY-CAN-EARN-BY-TAKING-A-QUEST.
- Criterion 4 (W cell pair) is not run: checking rule #1093 8024911069 (CI, one kernel scenario with a control, one review).

## Acceptance Criteria
1. The owner's answers are recorded (#715 7097645868), and data matches them exactly: the per-kind table (owner-approved, #715 7097769107) by what each body is made of; quantities by size band; hide and bone at 0/1/2 with values 2 and 1 wherever they appear. No name checks in code.
2. A kill's corpse inventory gains its RESOURCE items from body properties beside unchanged meat. With all yields empty, the run hash equals the base (tests, plus a failing control).
3. Resources decay with the corpse (RESOURCE_DECAYED). QUEST_EVIDENCE is refused by the shop law. No kind name appears in the logic (a static or unit check).
4. Measurement: a W cell pair (hunger kit) with P2 HARD on food, plus kills → loot → taken counts grouped by MOTIVE, not diet (the owner's combat-motive rule). rpg-designer reads it.

## Related Tickets
- TCK-20261123-A-BROKE-BODY-CAN-EARN-BY-TAKING-A-QUEST (depends on this ticket)
- TCK-20261123-A-BODY-KEEPS-ITS-FOOD-AND-SELLS-ONLY-FOR-A-PURPOSE-IT-HAS-FOR-THE-COIN
- TCK-20261122-A-STARVING-PREDATOR-HAS-NO-FALLBACK-WAY-TO-EAT (carcass availability)

## Related Docs
- docs/mechanics/03_economic_laws.md; docs/mechanics/05_world_evolution.md; data body_models.yaml

## Related Stored Artifacts
- #715 7097367374 (owner direction)

## Related Code Areas
- the authoritative death step; corpse lifecycle; scavenging (SCAVENGE step); body_models meat_yield

## Assumptions / Open Questions
- rpg-designer drafts the design questions when this ticket is filed.
- Order: the backlog, ahead of the quest ticket. No dispatch.

## Durable state, lifecycle and clocks
No new durable container: RESOURCE items live in the existing corpse inventory, with its existing lifecycle (made at death, decaying at death + 100) and ledger. The new data is `yields` in body_models.yaml.

## Problem
A kill leaves only meat and what the dead carried. No body gives hide, bone, silk, scale or gel.

## Approach
Content declares each body's yields and each item's quantity by size; the one death step adds them to the corpse beside the meat. Detail: stored_artifacts plan.md.

## Revert Path
Revert the commit.

## Implementation Notes
- Bodies declare `yields`, a species `yields` replaces them, each item sizes itself (`quantity_by_size`) and says that it rots (`rots_with_corpse`). `carcass.body_yield` sits next to `body_meat` in the one death step. A content check (CAT-YIELD-001) refuses a yield that cannot work.
- At decay or rising those stacks leave the world with a `RESOURCE_DECAYED` record. A body's own yield goes on its corpse only, never to its heir. Hide or bone a body had picked up is an ordinary stack: the heir takes it as far as there is room, and what stays on the corpse rots with it.
- Design review: `agent-working/stored_artifacts/TCK-20261123-A-KILL-LEAVES-TYPED-LOOT-OF-FOOD-AND-RESOURCES-ON-THE-CORPSE/design_fit_review.md` (FIT).
- Rows for the milestone update, not edited: divergences and parity rows on corpse contents.

## Test Summary
- Kernel scenario `tests/mechanic_scenarios/test_a_dead_body_leaves_resources_of_what_it_is_made_of.py` (five kinds starve, one is struck down; control with the yields off; a looter's share does not rot).
- Unit: `tests/unit/content/test_body_yields.py` (the species table against the approved numbers, the load check, rising, no kind name in the logic).
- Old corpse tests (39 expectations in four files) now expect the body's own bone or hide, through `tests/helpers/own_yield.py`; the heir never gets it.
- Counts on 0b008e522: unit, architecture, mechanic scenarios and integration in three parts 39 failed (all this reason) and 7731 passed, 7774 passed, 645 passed; tests/tools 9337 passed. On 1bc2b9e4c: the four edited files, the kill-loot scenario and tests/architecture 450 passed; health OK.
- With the yields off, crowded_frontier seed 42, 1500 ticks: same final state hash as the base c20d04d21.

## Files Changed
src/content/{schema,validator}.py, src/core/items.py, src/engine/{carcass,apply_plan,corpse_goods,world_dynamics,risen,economy}.py, src/domains/world_emergence/schema.py, data items, body models and species, docs/mechanics ch03 3.3 and ch05, the two tests above, tests/helpers/own_yield.py and four old corpse test files.

## Completion Summary
A dead body now leaves the resources its kind is made of (bone, hide, silk, scale, slime gel by size) on its corpse, beside its meat and the goods no heir took. They are gone when the body decays.

