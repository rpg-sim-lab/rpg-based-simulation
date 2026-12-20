---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE
phase: done
date: 2026-12-19
tags: []
---

# TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE

## Title
People cultures declare a taboo on eating any people, read generically from the declared food-taboo list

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
files 8; src 1-150; layers 3

## Request Summary
Owner #1093 7859255892 (relayed by lead-planner-u24, 12-19): people must not eat other people. Today orc_clan orcs eat merchant_league humans in crowded_frontier (seed 42, 185 PREDATION evaluations over 7200 ticks; identical at main and on R2 #1170). R2's own_faction taboo stops it only inside one faction. The fix is one more entry in R2's declared food-taboo vocabulary, declared by people cultures and read by the same generic matcher path, with no people-only code branch. Lane B's next ticket, straight after R2 (#1170).

## Scope
- A new taboo id in `src/core/food_taboos.py` (name chosen at plan stage, e.g. `any_people`) with its matcher and its `TABOO_NEEDS` row. The matcher reads a declared body fact (for example a declared people-ness property of the species/body model, never a kind or faction name).
- If `BodyFacts` gains a field: the field, how `facts()` fills it, and its lifetime. That makes it a plan-stage design review trigger (architecture-reviewer + rpg-designer alongside; summary to the lead before code; #1093 7799831239).
- Content: the people factions declare the new taboo in `data/content/social/factions.yaml`. The species-pair memo (`species_pair`) may hold it only if the fact is catalogue-pure per kind.
- Docs: divergence entry (extends 2.277), ch03, COMB-372 or a new ledger row, CONFLICT/SURV world-rule lines.

## Out of Scope
- The scavenge-path own_faction gap (TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND), unless the plan shows the same fix closes both.
- Fighting between people factions (#1093 7836541049 covers fighting, not eating).

## Acceptance Criteria
- No people body appraises another people body as PREDATION in any gate world (kit: predation by kind pair shows no people-on-people pair; the STOP line for people-on-people is empty).
- Behaviour kit (BEHAVIOUR tier, #1093 7836193209): hashes vs base (a change is expected where orc-on-human predation stops; diff reported per cell), hunger rows, predation by pair, SimQ k0, touched @slow, tick ratio <= 1.03.
- Tests pin: two people of different people factions, hungry, diet fits: NONE both ways; a people body and a wild body: unchanged; the matcher reads only its declared facts (existing projection test covers the new row).

## Related Tickets
TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES (R2, #1170); TCK-20261218-A-CORPSE-RECORDS-ITS-BODY-KIND-SO-AN-UNKNOWN-BODY-IS-NO-LONGER-EATEN-OWN-KIND.

## Related Docs
docs/guidelines/intentional_divergences.md 2.277; docs/mechanics/03_economic_laws.md; docs/world_rules/capability-progression/conflict-combat.md; docs/world_rules/design_principles.md (P6).

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES/ (plan, design note with the culture_of tripwire).

## Related Code Areas
src/core/food_taboos.py; src/engine/appraisal.py; src/content/schema.py; data/content/social/factions.yaml.

## Assumptions / Open Questions
- Which declared property marks a people body (existing trait such as keeps_coin_and_trades, or a new declared field)? Decide at plan stage with rpg-designer; the matcher must read a declared property, not a name.
- Evidence: q100 out_v5 section F (orc eats human, same_faction=False, people_on_people=True).

## Durable state, lifecycle and clocks
Static content only (declared taboo list); any new BodyFacts field is derived per call, not stored.

## Problem
People of different factions eat each other (orc_clan on merchant_league), which the owner rules must not happen.

## Approach
Add one declared taboo to the existing vocabulary and declare it on people cultures; the generic diet gate does the rest.

## Revert Path
Revert the PR; the taboo list returns to R2's entries.

## Implementation Notes
- `kind_facts`: no kind id gives no facts; an id the catalogue lacks keeps its species (so `own_species` behaves as before) and leaves `people` unknown.
- Test expectations changed with commit B, all following the new behaviour: the taboo vocabulary tuple gains `any_people`; a people body's taboo set gains it; the own-faction test's control eater is now in `neutral` (a goblin in another declaring faction is refused).
- Ruling (rpg-planner 2026-12-19): the human trait pins in `tests/unit/content/test_resolvers.py` move from 4 to 5 with `person` appended (commit A follow-up; pins are a planner decision, #1045 7580614369). Goes in the PR body.
- Commit A hash report (job q104, 744b89c82 against ca6a3f470): t0 state and canonical hashes equal in 9/9 cells, 7200-tick seed-42 hashes equal in 3/3 worlds (every 100 ticks); only the catalogue fingerprint moved.
- Ruling (rpg-planner 2026-12-19): `engine/appraisal.py` joins `DECLARED_TRAIT_GATES` in `tests/unit/content/test_kind_properties.py` as the second declared trait reader (`kind_facts`, plan N2). The read is not moved into the content layer; the is_person (D43) unify follow-up collapses the readers later. Goes in the PR body.
- Amendment 2 (plan.md): the taboo also applies where a body takes the item. A declaring looter leaves a people corpse's raw meat (`carcass.takeable_items`, `conservation.py` keeps untaken stacks); a corpse with nothing takeable starts no interaction. Static health follow-ups moved branches into helpers with behaviour equal (q136).
- Gate lists (rpg-planner): `engine/body_verdicts.py` joins `DECLARED_TRAIT_GATES`; true-map lookup allowlist rows `carcass.lootable_corpse corpses` (added) and `resolve->_corpse_result corpses` (moved).
- Re-anchor (owner #1093 7883055505): `frontier_extended_seed42_200t` NARRATIVE 2.0201 -> 2.9344, the 8-offset mean, grade S unchanged, from q129 rows (sha d2dcb5e6, head 283e0068a).
- Fresh-eyes review of #1176: an eat-point guard in `eat_at_corpse_update` reads the same kind taboos as selection (`refuses_body_kind`), per rpg-planner; `own_faction` there stays with TCK-20261218-A-CORPSE-RECORDS-... Tests for both eat sites.
- Gate ledger: no unresolved verdict row for this ticket.

## Test Summary
Result: PASS at 53b88c49f: 1960 passed, 4 skipped, 2 xfailed, 1 xpassed over 153 test files incl. @slow (q136); static verdict 0 items; code health OK.
- Behaviour equivalence, 283e0068a vs 53b88c49f: crowded_frontier s42 and frontier_living_world s456 hashes equal 10/10 (q136).
- Re-anchor (q138, 691fbcdc2): 17 passed, 82 skipped; the RED4 narrative stability test PASSED.
- simq_routing seed42 500t/1000t red at base too; the hunting test XPASSes at base and head; reds seen only in the full run have an environment cause (q129).
- SimQ anchor sample (q129): 47 PASS, 17 OUT, 2 PARTIAL; 20 cells moved against base.
Known gap: grade_regression 16 passed, 82 skipped in the archive tree (no calibration report), so the re-anchored cell is checked by the RED4 stability test only.
Known gap: tick median ratios over 1.03 (crowded_frontier 1.099, frontier_living_world 1.052), accepted by the owner (#1093 7883055505).

## Files Changed
- src: core/food_taboos.py, core/conservation.py, content/schema.py, engine/{appraisal,body_verdicts,carcass,hostility,interaction}.py, engine/pipeline_phases/interactions.py
- data: content/foundation/traits.yaml, content/living/species.yaml, content/social/factions.yaml
- docs: guidelines/intentional_divergences.md (2.278), mechanics/03 and 04, parity_ledger (COMB-373, TOWN-076), mechanics/resource_conservation_contract.md (partial corpse take), world_rules (conflict-combat, survival-needs); registries/mechanisms.yaml
- tests: unit/content (person trait, kind properties, resolvers), unit/core (taboo table), unit/engine (diet check, loot taboo, known_place_of), architecture allowlist, simulation_quality grade anchor fixture

## Completion Summary
People cultures declare `any_people`, so a person of a declaring culture eats no person in place, by scavenge selection or by loot. People-meat meals by declaring cultures fell from 48 to 0 in the measured cells. No new durable record; the rule is declared content read by the existing taboo path.
Known gap: extinct at head and not at base: orc (crowded_frontier s42), goblin (crowded_frontier s456), small_plant_eater (frontier_living_world s42); deaths 212 -> 213, starvation 0 -> 3 (#1093 7883066824).
