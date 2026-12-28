---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
phase: inprogress
date: 2026-11-09
tags: []
---

# TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES

## Title
Retire behaviour that branches on role, kind or faction names, in stages, measured each time, including the camp tether (decision 57)

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Roadmap §12.3 milestone 1: "Retire behaviour that branches on role, kind or faction names, in stages, measured each time. This includes the fixed camp tether, replaced by a home range (decision 57)."

Child of TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.

Filed by rpg-planner on 2026-11-09 as a filing only (no code), on lead-planner-u24's go relaying the owner (#715 6731822583). This follows roadmap §12.5: "Each item becomes a ticket under the milestone 1 epic before work starts."

## Scope
1. Inventory every name branch in decision paths (the probe ticket gives the list).
2. Retire them in stages, and measure each stage as its own step.
3. Replace the fixed camp tether with a home range.
- Rule work before code (§12.3, "How the path runs"): the catalog text and kernel spec come first. Owner-level choices go to the owner as questions with options and a recommendation when the milestone starts. The forward design's proposed recommendations are not rulings.
- Measured as its own step, once at fold against its parent (decision 76), on the cumulative watch that restarts at v1.1, with the §12.5 per-step stop rules. Those rules and the watch are not trimmed without an owner ruling (#715 6731822583). The measurement tier is stated at dispatch under the standing depth rule (#715 6731764470). It is never below the floor (#715 6731822583): the paired default tier plus every world where an affected known entry lives. A hash-equal check alone proves only an observability change. Decision 76 (§12.3) sets a behaviour step at 3 worlds x 5 seeds x 5000 ticks per arm, and going below it needs an owner ruling.
- Carried from the closed de-hero epic (owner #715 6875278006). Step 1's inventory also covers every place `EntityRole.HERO` or the word "hero" grants or implies behaviour. Each row gets a code citation, a one-line reason and exactly one category:
  1. a privilege to remove (no in-world basis);
  2. a capability to re-ground on real state (skills, equipment, reputation, standing), naming that state and the rule that requires it (CAUSE-04, ID-02);
  3. harmless naming, recorded and left alone.
- Open question carried, not pre-answered: is `HERO_KILL` (`src/engine/combat_rewards.py:14`, `:43`; xp 20 / gold 50 against MONSTER's 10 / 5, Bible 02 reward table) a privilege (category 1) or a difficulty signal keyed on role (category 2)?
- A row that is a rule violation rather than a preference goes to rpg-designer for a rule-level ruling. The inventory also answers whether `EntityRole.HERO` can go, or must stay as pure classification.

## Out of Scope
- §12.4 (packs, herds, territory), milestones 2 and 3, and any rule work not listed in §12.3 (owner ruling only).

## Acceptance Criteria
- The no-name-check probe finds no name switch left in a decision path.
- The camp tether is gone and the home range is declared.
- Tests for the new behaviour, plus the parity ledger and Bible updates in the same change.

## Related Tickets
- TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS (stage R1, done; owner #1093 7799757328)
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC
- TCK-20261001-EPIC-DEHERO-ROLE-GATED-PRIVILEGE-INVENTORY (adopt its HERO inventory; don't duplicate it)
- TCK-20261109-M1-NO-NAME-CHECKS-PROBE-AND-CONTENT-ALONE-KIND-PROBE

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (the kernel spec + this item's own-job counts; owner answers Q1-Q10, #715 6937049127)
- docs/plans/systemic_world/roadmap.md (§12.3 milestone 1, §12.5 done criteria)
- docs/plans/systemic_world/owner_decision_memo.md

## Related Stored Artifacts
None.

## Related Code Areas
src/strategy/, src/systems/, decision code

## Assumptions / Open Questions
- Order (roadmap §12.5, memo rows 89/93/95): the v1-disclosure repairs, then D80C, then the decision-73 step (#781, the v1.1 record), then the §12.3 items. Starting this item needs the owner's dispatch yes, brought by rpg-planner via lead-planner-u24.
- Owner-level choices are asked when the milestone starts, not guessed here.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Done together with TCK-20261225-SEVENTY-NINE-NAME-READS-STILL-DECIDE-BEHAVIOUR-AFTER-MILESTONE-ONE; both stay open because rows elsewhere name this ticket as owner. Stages R1, R2, R3b and R3c are done; that epic was written to take over the remaining reads. Keep in mind: Not in the epic's list: rows D3 (R3-16, R3-25, U-05 to U-08, U-11, EntityRole.HERO) and L3 (home range). Point the disclosure rows at the epic.
- 2026-12-17, INVENTORY AND RULINGS (rpg-planner record).
  - **Inventory:** lane B commit 6a8df6a39 (branch rpg-m1-item6-name-branch-inventory), investigation.md. 59 rows: R1 3, R2 15, R3 25, uncovered 16; categories 12/37/10.
  - **Rulings:** rpg-designer's mapping in main-checkout .claude/handover/drafts/rpg-designer-item6-inventory-mapping.md (sha256 7610da24de73f8c8...). R1/R2/R3 accepted as grouped.
    - U-01 (`providers.py:118`, a hostile SHOPKEEPER stays a partner candidate) and U-02 (a hidden 20-gold hireling cost): category 1, R3, U-01 first.
    - R2-14: predation is ruled by the declared relation between the two factions (people's factions are allied to themselves), plus a species field "own species is never prey" (default false). Owed: what stops wolf-on-wolf predation today, and a two-hungry-wolves test.
    - U-03/U-04 are dead: delete them. U-05 becomes occupation "guard" (R3, after 8a). U-06 becomes a vacancy field in data (after 8a). U-07: the party role comes from the derived stance (R3, measured). U-12 is a species value (R2).
    - U-14/U-15 (boss, flag OFF): R2 if a one- or two-line edit, else allowlisted with a disclosure line (rpg-planner's pick).
    - R1 home = the declared camp or den position, else the placement tile; camp members share one home.
    - HERO_KILL is category 1, removed under TCK-20261203-KILL-GOLD (no double level pay, item 2 S5). EntityRole.HERO goes last.
  - **Probe gaps** (enum aliases, int literals, tables with no role word in the name): sent to testing-planner 12-17. They must be closed before R3 closes.
  - **R1 is dispatched to lane B 12-17:** plan and kit first. Owner pace is #1093 7799439206.
  - **R1 = option C** (owner #1093 7799757328): delete only the per-spawn tether numbers; home_range stays declared in data; the drift-back pull (RETURN_TO_RANGE, R1b, R1c) moves after M1 with a disclosure line. The test expectation change `test_spawned_entity_validity.py:40-41` (> 0 becomes == 0) is approved by rpg-planner. Lane B code is at 1efba9eab.
  - **R2 rulings (rpg-designer 12-17, from lane B's wolf read):**
    - One species field `eats_own_kind` (default false) replaces both `hostility.py:103-104` (same-species NONE) and `known_places.py:550` (no scavenging own kind).
    - wild_beast_pack declares no alliance, so diet plus the appraisal decide between its species. R2 reads the declared relation inside `relation()`'s appraisal branch.
    - A hungry troll may hunt a same-faction wolf: new ecology, accepted.
    - Bars: predation is reported by kind pair, and any new pair goes to rpg-designer before merge. An extinction in a gate world is a stop and goes back to rpg-designer.
    - Pins: (a) troll next to a same-faction wolf: predation; (b) the same pair with the faction declared allied: none; (c) two hungry trolls: none; (d) a scavenger next to its own kind's corpse: no scavenging.
    - R2 gets a plan-stage design review, because it adds a species field.
  - **Item 8 overlap:** party_composition is live (confirmed by ubuntu). 8a's occupation writer shifts party roles, and R3 owns re-grounding that read.
- 2026-11-17 (M1 step 4, rpg-designer 3045e98a and the Q2 ruling): (1) **stronghold**: no entity writer has existed since D71. The step-3 reader (`src/world/environment.py:86`, now on `occupation`) and the `tests/unit/world/test_aura.py` fixture stay as a dead branch in the kind=species item; remove them in one of these stages. (2) **A species-valued label on a camp spawn**: a wolf, spider, troll or slime camp spawn writes `occupation` = the species string (what `CampService.spawn_kind` returns where the species declares no `camp_spawn_kind`), so the label equals the species. Clean that label up in these stages (goblin_warrior and orc_warrior come from the species' own `camp_spawn_kind`).

- 2026-12-15 (rpg-planner ruling A, #634 7739331577): **R3a split out** as TCK-20261215-M1-THE-HERO-ROLE-GRANTS-NO-MOVEMENT-PRIORITY-TAX-OR-DEBUFF (ubuntu builds it): the movement priority (`legality.py`, `occupancy_snapshot.py`), the dead hero-only tax and conquered debuff (`regional_sovereignty.py:48, :82`), the four HERO-legacy occupations (hero, mage, hunter, shaman) and STRAT-243's cite fix. Everything else in point 2 and points 1, 3 and 4 stays in R3, as does the camp tether.
- 2026-12-16 (rpg-planner, from rpg-planner-ubuntu via lead-planner-u24): R3a (code 9485512cc, local on ubuntu) DELETES `src/world/regional_sovereignty.py` whole, since RegionalSovereigntyService held only the two dead methods. So **R2 has no MONSTER_HORDE sovereignty branch (old `regional_sovereignty.py:88`) left to re-key**; drop it from R2's site list once R3a merges. The mechanism entry `regional_levy_and_conquest_debuffs` is removed in the R3a PR (rpg-planner ruling A).

- 2026-12-17, R1 = option C (owner #1093 7799757328, relayed by rpg-planner): delete the three spawn-path leash literals, keep `species.home_range` in data, move drift-back (R1b, R1c, `RETURN_TO_RANGE`, home at the camp) to after M1 with a disclosure line (divergence 2.276). Approved test expectation change (rpg-planner, under 7799757328): `test_spawned_entity_validity.py` `leash_radius > 0` becomes `== 0`. The dormant leash code stays.
- After-M1 pull-home note (PR #1158 review, comment 7801600446): the drift-home pull must gate on kind data (`keeps_a_home`), not on `home_position`, because `EntityGenerator.spawn_*` set a home for every kind. Two stale texts to fix with that work: the `description` of module `goblin_camp_forage` ("the range its warriors keep to (their leash)"; a data field, editing it moves the module fingerprint) and the `default_leash` docstring in `src/content/home_range.py` (calls the tiles table item 6 R1).

- 2026-12-18, R2 faction half = ruling A (rpg-designer, applies accepted CONFLICT-05; relayed by rpg-planner), verbatim: "The same-faction PREDATION block (hostility.py:106-107) applies only when BOTH bodies are people-kinds. If either is non-people, the declared reasons + appraisal decide; faction plays no part. People-kind test = the species trait keeps_coin_and_trades (2.103), a trait predicate, not a name. is_wild_creature (hostility.py:~69) keys on the faction's alignment bucket: list it as an R2 row to re-key to the same trait, unless you show the two always agree on gate content. eats_own_kind stands; it also covers known_places.py:550. Pins: (a) hungry troll next to a same-faction wolf: predation allowed; (b) two hungry people-kinds of one faction, can-eat true: no predation; (c) two hungry trolls: none; (d) scavenger next to own kind's corpse: none. Drop the 'allied faction blocks wild predation' pin. Bars stand: troll->wolf and any new pair go to rpg-designer before merge; any extinction is a STOP." Plan v3 staged under TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES.
- 2026-12-18, R2 owner decision #1093 7835337051 (replaces 7835305636; relayed by rpg-planner, supersedes ruling A's people-only code block): "R2 becomes ONE declared food-taboo list, read generically by the diet check: no people branch, no keeps_coin_and_trades read. The species declares the default (own_species, which replaces eats_own_kind, plus anything biological); a culture adds to it (own_faction for people cultures); a body's list = species list + culture list. Kept: the conflict-combat.md:405 rewrite (now to this data rule) + divergence entry, and the gate run with the predation-by-pair spy, where an extinction OR any people-on-people PREDATION pair is a STOP." Plan v4 staged under TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES (finding: no culture content catalogue exists; the faction record carries the culture-level list unless told otherwise).

- 2026-12-21 (rpg-planner, owner #1093 7921032607 item A: ubuntu takes a second M1 item, code-only): **R3b split out** as TCK-20261221-M1-R3B-ROLE-NAME-PRIVILEGES-AND-DEAD-ROLE-BRANCHES-ARE-REMOVED (ubuntu writes the ticket file; base main 40516c415). Rows: R3-06, R3-07, R3-09, R3-14, R3-15, R3-24, U-01 (first), U-02, U-03, U-04, U-09 (category 1 privileges and category 3 dead code, no item-8 dependency). Stays here: category-2 re-grounds and the rows tied to 8a (R3-08/10/11/12/13/16-21, U-05..U-08); R3-03 has its own ticket; R3-22/23/25 are allowlist rows.
- 2026-12-24 (rpg-planner, owner #1093 8024823309): **R3c split out** as TCK-20261224-M1-R3C-ADVENTURING-AND-JOB-CHOICE-READ-THE-OCCUPATION-NOT-A-ROLE-NUMBER: R3-08, 10, 11, 12, 13, 17, 18, 19, 20, 21. It lands before cognition code. **Known gaps after milestone 1:** R3-16 (person needs by role), R3-25 (reporting labels), U-05 (only guards defend a region), U-06 (vacancy events for two jobs), U-07 (party role from a table of occupation names), U-08 (role id to EntityRole by substring), U-11 (unread role index) and EntityRole.HERO itself. They are listed in the milestone 1 record ticket. R3-03 keeps its own ticket and lands before cognition C1.

## Test Summary

R1: done as TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS (its ticket holds the run record).

## Files Changed

## Completion Summary
