---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE
date: 2026-12-19
tags: []
---

# Test plan

Written at plan stage; no test run. Host jobs only via rpg-planner slot.

## Unit (new or extended)
- `test_food_taboos_table.py`: `any_people` row exists; matcher True only when `body.people is True`, False for False/None, independent of the eater; known, unknown and empty facts over the full `_ALL_FACTS` grid (now three fields); `TABOO_NEEDS` key equality; a matcher reads only its declared needs (existing test, new row).
- `test_food_taboos_read_by_the_diet_check.py`: (1) two hungry people, different people factions both declaring `any_people`, diet fits: `can_eat` False both ways and `relation` NONE both ways (not PREDATION, WARY or THREATENING); (2) a declaring person and a wild body (wolf): the wolf still can_eat the person, the person unchanged toward the wolf; (3) a person of a non-declaring faction toward a person: can eat (unchanged), declared as the known gap; (4) `refuses_body_kind` for a carcass key of a people kind refuses for a declaring eater, allows for a non-declaring one; unknown kind allows (C1 limit); (5) a faction id absent from the catalogue gives no taboo (unchanged); (6) catalogue swap does not read a stale `people` answer (cache weak key).
- Content: the factions declaring `any_people` equal those declaring `own_faction`; every `food_taboos` value is in the table keys; every people species (declared people trait) resolves `people=True`, every other species False.
- Schema: a faction with an unknown taboo name is rejected; `any_people` accepted on species and faction.
- Existing pins to re-run: scope pin 426 (no new src file, so unchanged), mechanism registry check, `tests/architecture` name-switch allowlist (no kind or faction name added), tests naming `appraisal`, `food_taboos`, `hostility`, `known_places`.

## Domains (all @slow, `-m "not extra_slow"`, kit)
tests/unit/engine, content, content_semantics, core, combat, observability, tools; mechanic_scenarios; integration; wolf_starve; tests/architecture; mypy; import_contracts; code-health gate; repo-config ruff. Known base reds from R2 (q100 list: two order-dependent kernel tests, two corpus_diversity, one registry drift test) are compared by test id, not count.

## Behaviour kit (BEHAVIOUR tier)
Arms: base = #1170 head ac3431867, head = this branch. Worlds crowded_frontier, frontier_living_world, urban_political, seed 42, 7200 ticks, 3 repeats for ticks. Reports per cell: trajectory and canonical hash equal/different with the reason; hunger rows per day; predation and relation counts by kind pair (people-on-people empty); orc and human deaths and hunger (orc starvation is a reported finding); extinction lines; tick median ratio <= 1.03; SimQ k0 anchors (#1123 rule: behaviour PRs move pillars, re-measure); `is_wild_creature` agreement and faction-resolution table (every placed body resolves to a catalogued faction; list any people body in a non-declaring faction); catalogue fingerprint expected to move (factions.yaml).

## v2 additions
- Content: `person` in `natural_traits` of exactly human, goblin, orc, elf, dwarf, lizardfolk; `any_people` factions equal `own_faction` factions.
- Unit: a culture declaring `any_people` WITHOUT `own_faction` refuses a person body and not a non-person body through `can_eat` (no-faction branch); `kind_facts` fills species and people for known, unknown and empty ids; `species_pair`, `refuses_body_kind`, `facts` and the no-faction branch all produce `people` filled (one parametrised case over the four sites); `relation()` NONE for two declaring people of hostile factions beyond 5 tiles and FACTION_HOSTILE inside 5 (a `threat` label pair, range case); `attack_allowed` False for declaring people with a False faction verdict and no recent hit, True with a recent hit; `is_feeding_kill` False for a declaring person killing a person.
- Kit: t0 hashes for head A (trait only) reported before B; hostile-list-empty check and the range counts as in plan.md "Kit".
