---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS
phase: open
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS

## Title
Each monster kind declares why it fights, replacing faction hostility for monsters (decision 62)

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Roadmap §12.3 milestone 1, decision 62: "the undead hate the living, a spirit guards a place, a troll hunts by diet."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

**Cut down on 2026-12-28 by rpg-planner:** "hates the living" becomes the undead's list in TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO, and "hunts by diet" is hunger and danger already. What stays here is "guards a place", as a third condition of that list, once own land is ready. No separate field. This wins over the text below.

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
- 2026-12-02, #1045 7332882672: D (A) dragonkin guards a place; its `home_range` becomes small (in item 4 slice 0 or this code step, whichever writes it first). E (A) an explicit empty `fight_reasons` list is allowed; the field is required. Q4's slime therefore declares `fight_reasons: []`.

## Durable state, lifecycle and clocks
- Durable field: none new. A guard reads the body's `navigation.home_position` (written at placement or spawn, milestone 1 item 4 slice 0); a kind that declares `guards_place` declares a home range other than none (content check). (Currency read 2026-12-01: this replaces the earlier home-tile field.)
- Creation: the home position's own writer (item 4 slice 0), not this item.
- Update: it never changes; there is no merge and no replace after spawn.
- Exit and bound: none to exit; it dies with the body, so one per guarding body.
- Clearing: removed with the entity; no other writer clears it.
- Checkpoint/replay: it survives both, as part of the body.
- Clock: none. The reach is a content number declared per species, not a code constant. Reasons themselves (the declared `fight_reasons`) are content, not state.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Parked. The owner moved it to the lead-in of milestone P5 (#1093 7836541049, disclosure D1). Not built: no `fight_reasons` in src or data. Keep in mind: Move it out of inprogress. Investigation branch 19afca12.
- 2026-12-16 (rpg-planner), INVESTIGATION PHASE 2 by lane B (rpg-implementer-2, commit 19afca12fc on local branch rpg-monster-kind-why-it-fights-investigation; executed read kit species_entry_effect_read_v1.py sha 673fa739, out effect_v1.out sha 0d3e6ce9, a model of the two species paths, not the engine verdict). Order ruled by rpg-planner: the code step waits for item 2's power seam (epic line 110); judge_power does not exist in src yet. For the code step:
  - Faction-only hostility sites (tactical_threat.perceived_threats, legality flanking, and the others in investigation.md A.2) have no wild-creature veto, so they can call a wolf hostile while faction_hostile says no. All of them plus is_wild_creature and hostility.py:106 go through one predicate, or "no monster hostility reads a faction label" fails.
  - Of the 10 entries Q8 removes, only undead_to_human, human_to_undead and human_to_dragonkin change a verdict; wolf, spider and troll entries change labels only (attack_allowed discards them).
  - The step 3.5 defect (not upgrade-only) is filed separately: TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT.
  - Removal reds test_species_relations_catalog.py:51-54 and test_species_relations_coverage.py:40 (7 pairs < 12): test-expectation changes ruled by rpg-planner at the code step.
  - Q8 vs #715 7074277591 (no person split, kinds equal) and #1093 7651419538: a POSSIBLE CONFLICT, reported not resolved (investigation.md C). It goes to the owner via the lead together with the code-step dispatch yes, before any code.
  - Item 8: guild.py reads no hostility (no overlap).
- 2026-12-02, owner answers #1045 7332882672 (ask m1close/item7_dragonkin_and_empty_reasons_owner_ask.md 2c0de8cf; designer currency read 34e5b06b section 4): D = A, dragonkin guards a place and declares `home_range` small (in slice 0 or this code step), and the rule text moves it from hunts to guards; E = A, an explicit empty reason list is allowed (edit (d): the load check requires the field, not a reason in it). Rule text only; the text edits go in with the next docs change, and the code step is its own ask.
- 2026-11-22, the owner's direction (#715 7078469868, relayed by lead-planner-u24), scoped by rpg-designer: fight dispositions differ by kind, declared from properties and kind-neutral in code. This ticket owns the declaration. SLICE 1, which TCK-20261122-AN-ATTACKED-SUBJECT-CHOOSES-TO-FIGHT-BACK-WHEN-FLIGHT-FAILS-OR-IT-CAN-WIN (Step B) DEPENDS on:
  - a typed per-kind `fight_disposition` in content with the values ALWAYS_FLEES, FIGHTS_BACK (the visible default for an undeclared kind, AGENCY-08) and STRIKES_FIRST_IF_CAN_WIN;
  - a load-time validation;
  - a declared value for every existing kind, chosen from its properties. It's proposed as a per-kind TABLE that's owner-visible before it lands.
  Later slices: AGGRESSIVE (strikes first by nature) and GUARDS / TERRITORIAL, which need territory or motive data. Order: Step A → this slice 1 → Step B → TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM.

Phase 1 (rule text) is accepted; see the owner answers under Assumptions. The code step has not started.
- 2026-12-10 status (rpg-planner): HELD, not orphaned. Phase 1 (rule text, CONFLICT-05) landed in #1047; the code step is not dispatched and has no branch. It waits on rpg-planner's M1 order, behind M1 item 4 slices S2b and S3. Raised by agent-working-planner-u24 as a possible orphan.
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


## Test Summary

## Files Changed

## Completion Summary

## Age Check 2027-01-02
Read against main f988ec2a3, nothing run. Its one part left (guarding a place as a reason to fight) has the same core as TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO; build it there and close this one with it.
