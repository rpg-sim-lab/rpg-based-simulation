---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261218-M1-A-SPECIES-FIELD-EATS-OWN-KIND-REPLACES-THE-SAME-SPECIES-RULES
date: 2026-12-18
tags: []
---

# Plan v3: item 6 stage R2, species field `eats_own_kind` plus the people-only same-faction block

Parent: TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES. v1 (sha 0fb1b3ee) got NEEDS_CHANGES, v2 (834c27275ab1) got CONCERNS (hot-path cost, kit width, unknown-body split) from the plan-stage review (`.claude/handover/drafts/rpg-planner-item6-r2-design-review.md`). From main d7d6e8243. No code yet.

## Faction half: ruling A (rpg-designer 12-18, applies accepted CONFLICT-05; relayed by rpg-planner; recorded verbatim in the parent ticket)
- The same-faction PREDATION block (`hostility.py:106-107`) applies only when BOTH bodies are people-kinds. If either is non-people, the declared reasons plus appraisal decide; faction plays no part.
- People-kind test = the species trait `keeps_coin_and_trades` (2.103, `serves.py:20 TRADES_TRAIT`, `keeps_coin`), a trait predicate, not a name.
- `is_wild_creature` (`hostility.py:63-70`, keys on the faction's alignment bucket WILD) is an R2 row: re-key it to the same trait, unless the investigation shows the two always agree on gate content. First implementation step: enumerate species of every gate world (frontier_living_world s42 and the other gate worlds) with (has diet, faction bucket == WILD, trait keeps_coin_and_trades) and put the table in investigation.md; agree => keep, with a disagreement-pin test; disagree => re-key (and say what moves).
- `eats_own_kind` stands and also covers `known_places.py` (the carcass own-kind rule; now at :573, designer text said :550).
- Pins: (a) hungry troll next to a same-faction wolf: predation allowed; (b) two hungry people-kinds of one faction, can-eat true: no predation; (c) two hungry trolls: none; (d) a scavenger next to its own kind's corpse: none. The "allied faction blocks wild predation" pin is dropped.
- Bars stand: troll->wolf and any new pair go to rpg-designer before merge; any extinction is a STOP.

New `relation()` order: faction_hostile (unchanged) -> if neither side can eat the other, NONE (before appraise; see cost) -> appraise -> a PREDATION between two people-kinds of one faction becomes NONE. Pin (a) is now a deliberate new ecology (wild same-faction predation allowed), a divergence entry (new, plus 2.107).

## DESIGN (field half)
A new optional species field `eats_own_kind: bool` (default false) on `SpeciesDefinition` (`src/content/schema.py`, `extra="forbid"`, so the schema field lands before any data value). Static content, neutral identity, no lifecycle, no durable record. No species sets it true in this PR (no ruling names one).
Read in ONE predicate, the diet gate: "may kind A eat kind B's body".
- `appraisal.can_eat(eater, other)` (`appraisal.py:65-73`): false when the two share a species and `eats_own_kind` is false.
- A kind-level twin for carcass keys, `can_eat_kind(eater_species, dead_kind)`, beside it; `can_eat` calls it. Both read the field through `get_kind_properties` (`behavior_consumers.py:75-79`), the accessor the diet gate already uses, as a typed field (no `keeps_a_home`-style helper module).
Consumers become THREE, all on that one check:
1. `hostility.py:103-104` (`relation()` same-species branch): DELETED. Appraisal yields NONE for a same-species pair, because `can_eat` fails both ways, so PREDATION, WARY and THREATENING all drop out.
2. `known_places.py:573` (`_usable_carcass`): the `dead_kind == species_of(subject)` test becomes `can_eat_kind`. The `unknown` body refusal stays as is.
3. `tactical_rest.py:139-141` (`eat_at_corpse_in_place_update`): the `species_of(dead) == own` skip becomes `can_eat_kind`. It differs from known_places on an `unknown` body today (tactical_rest eats it); I keep each site's `unknown` behaviour and say so in the test; no change.
Field description states: true also turns on same-species WARY/THREATENING and changes `attack_allowed` and `is_feeding_kill` (`hostility.py:113-133`).
Limits recorded (design review 5): a cannibal culture needs a culture or faction property, not this bool; undead eat nothing and are not a consumer; mate choice (`births.py:139`) is a different concept and must not reuse it.

## Cost on the hot path (rpg-planner concern 1; not an optimisation, #715 7277753834 still holds)
Deleting the species branch sends every same-species pair (most pairs, e.g. villagers) through `appraise`, which calls the perception gate a second time (`faction_hostile` already did). In `relation()` I return NONE when neither side can eat the other BEFORE `appraise` (same answer for those pairs, names no kind), so cost stays at today's. Tick time is measured before/after in the gate-world run and reported.

## Unknown-body split (concern 3): kept for this PR
`tactical_rest` eats an unknown corpse, `known_places` refuses it, so a kind can eat its own once the dead record is gone. Needed here: a limits line (Bible 03:90 or divergence 2.107) saying so; a pin on the current split; a follow-up todo filed in this PR for a corpse that records its body kind (durable record plus checkpoint change; plan-stage review then).

## Behaviour
With every species false, same-species outcomes are unchanged at all three sites. Intended trajectory change: the people-only same-faction block lets same-faction wild pairs (troll/wolf in wild_beast_pack) prey on each other; every other pair is unchanged. Catalogue fingerprint: expected NOT to move (absent optional field; `_compute_fingerprint` hashes raw YAML, `repository.py:561-570`); verified in the kit by comparing a gate world's fingerprint before/after. Gate-world hashes: expected to move only where a same-faction wild pair meets with can-eat true; reported by kind pair to rpg-designer, extinction = STOP. A same-guild human/elf pair stays NONE (both people-kinds).

## Files
src/content/schema.py, src/engine/appraisal.py, src/engine/hostility.py, src/engine/known_places.py, src/engine/tactical_rest.py (and the `opening_steps.py:125` docstring), tests below, docs: `docs/mechanics/03_economic_laws.md:90`, `docs/world_rules/.../conflict-combat.md:82/:405`, `survival-needs.md:602`, divergence 2.107 plus a new entry, `registries/mechanisms.yaml:225/:230` (perceived_hostile, in_place_survival_update) and the known_places rows, a new parity-ledger row with a test_path. U-12 only if it is a pure data value (checked at investigation).

## Out of scope
U-14 and U-15: ALLOWLISTED with a disclosure line each (world_boss has no species entry; dragonkin needs a lair field; both behind the OFF flag). Any species set true.

## Tests
- Field: schema default false, rejects non-bool, accepts true.
- Two hungry wolves / two hungry trolls adjacent: relation NONE, no HUNT step, attack refused (pin c).
- A scavenger beside its own kind's corpse: no scavenging via known_places AND no eating via tactical_rest (pin d, plus review pin e).
- With the field true on a test species: same-species PREDATION appraised, `attack_allowed` and `is_feeding_kill` pinned (the effects the description names), and the corpse is eaten at both sites.
- Pins a-d from ruling A; a same-guild human/elf pair stays NONE; the unknown-body split pin; the is_wild_creature agreement pin (or re-key tests).
- Kit: tests/unit/engine, content, core, observability, mechanic_scenarios (@slow, listed in the PR body), tests/architecture, tests/tools (test_wolf_starve_kit.py), tests/unit/combat (test_catalog_hostility_sweep.py), mypy, code-health gate, import_contracts; fingerprint and gate-world hash comparison (slot asked from rpg-planner first).

## Bars
Predation by kind pair reported; any new pair to rpg-designer before merge; extinction in a gate world is a stop to rpg-designer.
