---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS
phase: inprogress
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS

## Title
Each monster kind declares why it fights, replacing faction hostility for monsters (decision 62)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Roadmap §12.3 milestone 1, decision 62: "the undead hate the living, a spirit guards a place, a troll hunts by diet."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Declare a fight reason per monster kind in content.
2. Hostility for monsters reads the fight reason, not the faction.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- No monster hostility reads a faction label.
- Each declared fight reason has a test.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

- REQUIRED proofs in the code step, before the removal lands (rpg-designer (u24) via lead-planner, 2026-11-19):
  - (i) route hostility.py:67: a test that a wild wolf/human pair returns False, with a spy or assertion that the species step is never entered;
  - (ii) route legality :59/:265: a test that the verdict (upgraded to threat by wolf_to_human today) doesn't change attack_allowed for a wild pair (decision 47);
  - (iii) the NON-wild case, named: a camp-offspring wolf or spider (monster_horde, invader) WOULD reach the step. That's reachable only under ENABLE_CAMP_NEST_SPREAD, ON only in camp_maturity_calibration_pilot, and births retires it. The proof states: dead in every gate world, live only in that profile until births lands, with any change there disclosed in the divergence text.
  If (i) or (ii) fails, the code step STOPS and goes back to rpg-designer for (b) or (c).

## Related Tickets
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261107-A-COMBAT-ENGAGE-PROJECT-TARGETS-A-BODY-TACTICAL-NEVER-SEES-AS-HOSTILE (deferred; one hostility predicate is its fix lean)

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
src/domains/combat_engagement/, hostility predicates, content

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

- Owner decisions on the rule (rpg-designer review applied, owner batch at 0bfed107e): #715 6985558474. All eight questions answered on the recommended option (below). The rule text is accepted; the code step is not dispatched and waits on SPLIT-INTELLIGENCE-PY and the legality ceiling, then merges in its domain-3 segment.

### Owner answers
Owner answers, #715 6985558474 (lead-planner, 2026-11-19), the recommended option on all eight:
- Q1 (A): a new species field `fight_reasons`, closed set (hates_living, guards_place, hunts_by_diet), validated at content load.
- Q2 (A): a REQUIRED body-model property `living`, no default (true for flesh; false for spirit and amorphous bodies).
- Q3 (A): a spirit guards its home tile: it engages a perceived body not of its own species within a reach declared per species in content. The tile is set at spawn and never changes, no territory record; revisit when places land.
- Q4 (C, declare nothing): slime declares nothing now (no slime archetype exists). With no declared reason a slime only fights back, and the content-load check requires a reason of any monster kind that gets one.
- Q5 (B): a people-kind regards a body as an aggressor when THAT body's declared reason names it, so guards keep clearing undead with no faction label.
- Q6 (A): attack permission is symmetric whenever either side's reason names the other (extends CONFLICT-03).
- Q7 (A): the same species is never a target, as relation does today.
- Q8 (A): REPLACE. For any pair where either side is a non-people kind, the declared reason is the only hostility source; species_relations keeps people-people pairs only; a load-time check refuses a non-people entry; the monster entries are removed in the same change, each listed in the ticket with its current effect.
- slime (wild_beast_pack, diet []): faction-judged until the code step (row 62 scope, 2.107 INTERIM); after it, no declared reason, so it only fights back (CONFLICT-05). Runtime camp slimes (spawn_monster) are covered the same way. A future slime archetype must declare a reason (load check).
- RESOLVED (was OPEN, blocked the content step; rpg-designer FINDING, 2026-11-19, via rpg-planner (u24)): the owner-accepted text (conflict-combat.md:135) says 'a troll or dragonkin hunts by its diet', but dragonkin's need profile is elemental_stability (species.yaml:248; need_profiles.yaml:56-63, hunger 'none'). hunts_by_diet needs PREDATION, which needs hunger, so it can never fire; a dragonkin with only hunts_by_diet would only fight back. Options: guards_place (boss.py:260 spawns it as a place occupant) or a hunger need for dragonkin. Either may need the owner, since it touches owner-accepted text. rpg-designer rules before content.
  - 2026-11-19, rpg-designer via rpg-planner (u24): recommends guards_place; owner ask sent to #715 via lead-planner-u24, answer pending. Until the owner answers, the content step leaves dragonkin OUT and the rule doc stays untouched. Rejected by the designer: a hunger need (changes every compiled dragonkin) and declaring both reasons (inert, so dishonest). If approved:
    - conflict-combat.md:130-131 (and the CONFLICT-03 copy near :135, if present), BEFORE: "the undead hate the living, a spirit guards a place, a troll / or dragonkin hunts by its diet and the appraisal."
    - AFTER: "the undead hate the living, a spirit or a dragonkin guards a place, a troll / hunts by its diet and the appraisal (a dragonkin declares no hunger, so it cannot hunt by its diet)."
    - Content: dragonkin fight_reasons ["guards_place"], with the ticket's guard reach for guards_place kinds (report-only balance number; a different value needs a reason).
  - RESOLVED 2026-11-19: owner approved guards_place (#715 6997605774, answer to 6997592200). Rule text applied at conflict-combat.md:130-131 and 2.107 (intentional_divergences.md:3257, text accepted by rpg-designer via rpg-planner (u24)). Content for the code step, approved: dragonkin fight_reasons ["guards_place"], with the same guard reach as the other guards_place kinds unless a reason is given.

## Durable state, lifecycle and clocks
- Durable field: a guard's home tile (`guards_place` only), a coordinate on the body.
- Creation: spawn sets it to the spawn tile; one writer (the spawn path); creation is idempotent across two passes (the same spawn tile).
- Update: it never changes; there is no merge and no replace after spawn.
- Exit and bound: none to exit; it dies with the body, so one per guarding body.
- Clearing: removed with the entity; no other writer clears it.
- Checkpoint/replay: it survives both, as part of the body.
- Clock: none. The reach is a content number declared per species, not a code constant. Reasons themselves (the declared `fight_reasons`) are content, not state.

## Implementation Notes
Phase 1 (rule text) is accepted; see the owner answers under Assumptions. The code step has not started.
### Species relations entries removed by the code step (Q8)

`data/content/social/species_relations.yaml`: the ten entries naming wolf, spider, troll, undead or dragonkin on either side are REMOVED in the code step's change (not ignored); the 14 people-people entries stay; a load-time check refuses any future entry naming a non-people kind. People-kind = a species with the trait `keeps_coin_and_trades` (2.103), so goblin, orc and lizardfolk entries stay. Current effect of each (relation.py:246-249, step 3.5, upgrade-only, and only through `faction_hostile` and attack legality, the two paths that pass species):

| entry (source -> target) | hostility axis | upgrade it makes today |
|---|---|---|
| wolf -> human | medium_contextual | label below threat becomes threat |
| human -> wolf | medium_contextual | label below threat becomes threat |
| spider -> human | medium_contextual | label below threat becomes threat |
| human -> spider | medium_contextual | label below threat becomes threat |
| troll -> human | high | label below enemy becomes enemy |
| human -> troll | medium_contextual | label below threat becomes threat |
| undead -> human | high | label below enemy becomes enemy |
| human -> undead | high | label below enemy becomes enemy (the second route, besides the invader verdict, by which people attack undead; Q5's aggressor reading replaces it) |
| dragonkin -> human | medium_contextual | label below threat becomes threat |
| human -> dragonkin | low_base_contextual | label below threat becomes threat |

For a wolf or spider (and a wild troll) the entry is already moot on the `faction_hostile` path, which returns before the context is built (`hostility.py:63`); it still applies in `LegalityServiceV2._attack_permitted`. The code step re-lists each entry's effect measured, if the tier requires it.

- 2026-11-19, rpg-designer via rpg-planner (u24): slime is the same rule at two times. Before the code step it is faction-judged (wild_beast_pack, amorphous_body diet [], row 62 and CONFLICT-03). After it, it declares no reason and only fights back (CONFLICT-05). The earlier "declare its reason to fight" wording was withdrawn by rpg-designer on 2026-11-19, via rpg-planner (u24).

- 2026-11-19, rpg-designer via rpg-planner (u24): After step 5 (#965), the certification goblin (scenarios.py:74, fixture only) has keeps_coin True (species.yaml:63), so it is a people-kind under 2.103 for CONFLICT-05's people/non-people split. Step 5 gives runtime spawn_monster bodies their species profile, as compiled bodies already had (divergence 2.216, flag-gated or fixture-only).
- 2026-11-19, cross-ticket dependency agreed by rpg-planner (u24) and rpg-planner-ubuntu: src/domains/cooperation/providers.py:111 (the are_entities_hostile call in get_candidates, ~23% of samples in perf-planner's SOLO before-profile, mixed 400, c505357b3) is owned by TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK. SOLO lands first. Its scope guard keeps :111 as one are_entities_hostile call with the same RelationContext arguments and results, and inlines no faction or species logic there. The extraction rebases onto SOLO, and in the direct-faction-site list :111 becomes 'already a seam call; no change'.


## Test Summary

## Files Changed

## Completion Summary
