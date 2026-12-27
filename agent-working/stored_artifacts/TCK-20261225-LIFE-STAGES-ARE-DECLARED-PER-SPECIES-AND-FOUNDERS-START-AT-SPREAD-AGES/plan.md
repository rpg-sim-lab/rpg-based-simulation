---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES
artifact_type: plan
date: 2026-12-25
tags: [lifecycle]
---

# Plan: life stages per species, founders at spread ages
Ticket TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES. Read on main 1937b1fd5; nothing run. Values, rules, refusals and tests are the ticket's (rpg-designer); this plan does not restate them.

## Today
One lifespan (70 fantasy years, `core/state.py:173`). Stage boundaries are literals in two places (`ai/life_stage.py:42-57`, `domains/demographics/cohort.py:19-20`). Every founder, risen body and monster is age 0, stage ADULT; a newborn is age 0, CHILD. All go through V2EntityBuilder, but no shared function sets age. Species id is `entity.kind`.

## Design
**Data.** A `life_stages` block on each species in `data/content/living/species.yaml` (adult, old, death middle, in days). `data/content/living/life_settings.yaml` holds the shared values (death range, founder ceiling, young share, default life pace). A species without the block has no stages. Reader `src/content/life_stages.py`, like `danger_settings.py`: `life_stages(kind) -> Optional[LifeStages]`, `life_settings() -> LifeSettings`; warmed catalog, typed error, no defaults. The three loading refusals sit beside `check_reproduction_profiles`; pregnancy is compared with childhood after the smallest declared life pace.

**One pure module, `src/core/life_span.py`**, no content import:
- `stage_for(age, declaration, pace)`, `is_young(age, declaration, pace)` (young ADULT). `get_age_bracket` is deleted: it calls a child "young", and its one caller goes. The literals in `ai/life_stage.py` and `cohort.py` go with it.
- `start_of_life(declaration, pace, world_seed, entity_id, origin)` -> `LifeStart(age_ticks, max_age_ticks, life_stage)`, applied by `builder.life(start: LifeStart)`. Origin: FOUNDER (also any body generated later as an adult), NEWBORN, RISEN (age 0, stage ADULT; forward-only keeps it adult).

**Draws.** `DeterministicRNG(world_seed).get_float(Domain.SPAWN, 0, entity_id, sub_id)`, two new sub ids (death age, start age). Stateless and order independent; tick fixed at 0, so the same body gets the same ages whenever it is built.

**Where the death age lives:** the existing `LifecycleComponent.max_age_ticks`, which becomes `Optional`, default None = no old age (never a huge number). Readers that must accept None: `lifecycle.py:327`, `apply.py:194`, `routine.py:104`, the builder.

**Callers of `start_of_life`** (through one `builder.life(...)` method): world compile (`compiler.py:825`), catalog spawner both branches, `build_newborn`, `build_risen`, the generator's four spawns, campaign survivor rebuild and runner. Test, perf and certification builders keep the default (no stages unless they ask).

**Readers.** The lifecycle system and the routine young boost read the declaration by `entity.kind`. The elder attribute change is decided by the stage transition: `compute_elder_attribute_update(entity_id, attrs)`, no age check.

**Life pace** is a world setting, stored once on the authoritative state (newborns mid-run need it) with a checkpoint FieldRule, fill 1.0. Set on the world definition; 0.3 in one named test world.
Rejected: stamping adult/old ticks on every body (two more durable fields, and the pace is still needed for newborns).

A faster pace is for test worlds only (owner, #1093 8060150857). The PR body carries the path of the design-fit reply; lead-planner reads the plan before the merge ask.

## Old saves and recordings
- A save keeps each body's stored age and its stored 70-year maximum; nothing is redrawn. Stages then follow today's data, forward only. A save without life pace reads 1.0.
- A recording holds the created bodies' fields, so ages come from the record. Not verified: the replay sink's encoder; checked before code.

## PRs (one behaviour each)
1. Move to data at today's values (also closes TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA): declarations, reader, refusals, `life_span.py`, optional max age. Signal: same seed, same result. The only difference: kinds with no block can no longer turn old or die of age, which needs more than 60 years and no run reaches.
2. The chosen values: draws, founder spread, young, life pace, the Bible chapters 01 and 05 (`01_entity_anatomy.md:192` is already wrong today). Ledger and divergence rows named in the PR body. Expected effects as the ticket lists them. Canonical hashes move; gate baselines to be checked.
3. Later, separate: the stage multiplier names no goal has (`exploration` -> ADVENTURE_ROUTE, `combat` -> COMBAT_ENGAGE). Until it lands a child gets no exploration raise at goal scoring.
`life_stage_answer_factor` stays in the danger settings.

## Tests
No rule or test depends on an exact value. The ticket's relations, plus: a test that reads every world definition and fails if one outside the named test worlds declares a life pace other than 1.0 (owner's condition, #1093 8060150857: a faster pace is for test worlds only); a real world compile and a run with a birth and a rising, asserting every living body's kind resolves in species data (or is in the named non-living list), every body of a staged species has a death age and every other has none (catches a creation path that skips the function, or a kind that silently gets no stages); refusal cases; a checkpoint without life pace loads. Existing tests pinning 70y / 12y / 60y literals are rewritten to relations (list in the code map; expectation changes named to rpg-planner).

## Design-fit
architecture-reviewer, 2026-12-25: FIT, no coupling; its five plan fixes are in the text above. One consumer note: the parents-defend-young ticket wants "is a child" (`stage_for`), not `is_young`.

## Open points
- Campaign rebuild drops age, stage, parents and birth tick between episodes today. Unchanged here: a survivor redraws the same founder ages. Worth its own ticket?
- Perf profiles run lifecycle every 10th tick and age +1 per run, so bodies age 10x slower there. Unchanged; flag only.

## Cut set by rpg-planner
PR 1 is data at today's values with equal state hashes (same seed, two worlds): all species get a block; the no-old-age kinds, life pace, draws, founder spread and the young definition are PR 2. PR 2 also names birth spacing per species (ticket scope 6). A living body whose kind has no species row fails with a typed error at world compile, birth and spawn.
