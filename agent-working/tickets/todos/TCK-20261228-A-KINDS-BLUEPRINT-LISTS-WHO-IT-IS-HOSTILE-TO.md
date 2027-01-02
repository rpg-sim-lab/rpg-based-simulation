---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO
phase: open
date: 2026-12-28
tags: []
---

# TCK-20261228-A-KINDS-BLUEPRINT-LISTS-WHO-IT-IS-HOSTILE-TO

## Title
A kind's own blueprint lists whom it is hostile to by default

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 10; src 60-150; layers 2

## Request Summary
The owner's example of what belongs in data (#1093 8142474941). On 2026-12-28 he put it right after the milestone, as its own change (#1093 8142743587).

## Scope
1. Each of the 14 blueprints lists the kinds it is hostile to by default; the rows written pair by pair fold into it (12 of 66 pairs today, the rest neutral).
2. Faction rows still go first.
3. The code says only what hostile means and what follows from it.
4. An entry is a kind plus a condition the code knows by name: `on_sight`, or `when_close` (within 5 tiles or already fighting; the 5 moves to data). A missing list, an unknown kind or an unknown condition fails at load; an empty list is a visible choice.
5. REPAIR IN THE SAME CHANGE: `is_hostile_compat` (`src/content_semantics/faction.py`) answers from the faction name guess before it reaches the kind rows when the source faction has no perspective and no row for the target. So half of the kinds' rows are never read, and a list would change nothing for them. The list must be asked for every pair with nothing written (found by rpg-designer, confirmed in source by rpg-planner on main 2ce92d372f).

## Out of Scope
Decision 47 (with a wild animal on either side, hunger and danger decide) stays as it is. Special cases of a single body or people. The guess from a faction's name belongs to TCK-20261225-SEVENTY-NINE-NAME-READS-STILL-DECIDE-BEHAVIOUR-AFTER-MILESTONE-ONE.

## Acceptance Criteria
- Changing one entry of a blueprint changes who fights whom, with no code change.
- The PR body lists every pair whose answer changes; a new people-on-people pair other than these two (orc and elf, orc and human mage) stops the change.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (its separate reason field is folded into this list; only "guards a place" stays there)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (must be finished first)

## Related Docs
docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the species relations data; src/engine/hostility.py

## Assumptions / Open Questions
First lists for all 14 kinds (rpg-designer v1, sha256 6ca9b7d2). On sight: human: goblin, undead; goblin: human, elf, dwarf; undead: human, goblin, orc, elf, dwarf, lizardfolk, dragonkin. When close: human: orc, lizardfolk, dragonkin; orc: human, elf, dwarf; elf and dwarf: goblin, orc; lizardfolk and dragonkin: human. Empty: spirit, slime, wolf, spider, troll, small plant eater.
- Paper count: 13 of 153 pairs change, none loses its permission. Two new people-on-people pairs, orc and human mage, orc and elf, only within five tiles: **yes** by the owner (#1093 8143554847), as rows in the data.
- The plan checks that nothing reads the other values of the 24 pair rows (fear, trust) before they go.
- Scene: an orc and a travelling merchant pass within five tiles and again far apart; control without the orc's human entry.

## Durable state, lifecycle and clocks
N/A: content only, nothing stored on a body.

## Problem
No kind says itself whom it holds as an enemy, and most pairs are silently neutral.

## Approach
The present reader of the relations takes the lists; the pair rows go.

## Revert Path
Revert the PR; its rows and its code go together.

## Added 2027-01-02: one answer to "who is an enemy" (rpg-private#2 8303224790)
About twelve places ask only whether two factions are hostile and skip the fuller question (prey, an attacker of one's own side). Read in the code; whether any outcome differs is not known. For each place this change answers: is the faction question alone meant? Yes: one comment says so. No: it asks the fuller one. The places: legality, damage, danger reports, cognition phase, perceived neighbours, tactical threat, providers of companionship, quest intake and the strategic pass.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.

## Ruling 2027-01-02 (rpg-designer)
Two tickets fold in here. TCK-20261225-INVADER-ALIGNMENT-RATES-WILD-FAUNA-AND-NEUTRAL-BODIES-AS-ENEMIES: the guess from a faction's alignment goes for wild animals and neutral bodies; control: goblins still attack the people their list or a row names. TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS: guarding a place as a reason to fight (proposed by rpg-planner-ubuntu, rpg-planner decides).
