---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK
phase: done
date: 2026-11-18
tags: []
---

# TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK

## Title
Bodies spawned mid-run by EntityGenerator (heroes, monsters, offspring, demonic entities) skip PERC-02a's senses check; lairs, bosses and calamities run in M1 cells

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
PERC-02a's law (Bible ch. 04, divergence 2.210, STRAT-352): at build, on every path, a body's sense profile is its species' sense_profile, and a species with no usable profile is refused with a typed SenseProfileError.

The five EntityGenerator spawn paths in src/systems/world_systems/generator.py on main 346c2dc78 build bodies with V2EntityBuilder and run NO check (rpg-designer's site list; lead-planner-u24 found it, inspected):
- spawn_hero :140
- spawn_monster :166
- spawn_natural_creature_offspring :205
- spawn_magical_demonic_entity :239
- spawn_humanoid_offspring :285

The mid-run callers include creature_territory.py:65 (lairs), boss.py:148 and :260, calamity.py:63 and :82, and certification/scenarios.py:74. These run in M1 cells.

A species spawned mid-run need not be in the compiled population, so nothing checks it. An unprofiled one goes blind, and the gate logs ERROR on every read. Empty logging_errors is an M1 HARD bar.

Split from TCK-20261118-CAMPAIGN-RUNNER-AND-RESTORED-BODIES-SKIP-THE-BUILD-TIME-SENSES-CHECK because this part is stricter: rpg-designer set it to P1, HARD before the Phase-3 measurement.

## Scope
1. A build-time check in each of the five spawn_* paths: require_species_sense_profile(species, where="EntityGenerator.<name>"), or the shared checked-build helper if the sibling ticket lands one first. This is the law, and it stays as the backstop.
2. A CONTENT-LOAD check over every species that spawner content can name: generator spawn tables, lair, boss and calamity content, and the offspring species. It refuses an unprofiled species before any tick. A spawn-time check alone would move the raise mid-run, which is a crash (rpg-designer).
3. Covered by the sibling ticket's source-scan test: these five sites must call the check, never be allowlisted.
4. Docs: the Bible ch. 04 and 2.210 path list gains "mid-run spawners"; STRAT-352's v2_evidence cites the new tests; the known_limitations §1.3 line drops this path when the ticket closes.

## Out of Scope
- The campaign, scenario-runner and restore paths (the sibling ticket).
- Births' newborn_archetype content-load check: rpg-designer ruled (A'), on the births branch.
- Changing which species spawn, or spawn rates.

## Acceptance Criteria
- Each spawn_* path refuses, at build, a species in content with no usable sense profile (SenseProfileError naming the site). A kind not in content keeps baseline senses and a DEBUG line (divergence 2.210 item 3). A profiled species spawns exactly as before. (Amended by rpg-planner ruling B, 2026-12-20.)
- The content-load check refuses spawner content naming an unprofiled species, before any tick, and accepts all committed content.
- On every committed M1 gate world, a short run logs no sense-gate ERROR. This is the existing HARD bar; it is measured under an S9 record if it needs a kernel run.
- No existing test expectation changes. If one must change, that is an owner ask.
- Statics and targeted tests run after every src commit.
- The perf NFR rule: no measurable spawn-path regression. It's a single dict lookup; state that in the PR.

## Related Tickets
- TCK-20261118-CAMPAIGN-RUNNER-AND-RESTORED-BODIES-SKIP-THE-BUILD-TIME-SENSES-CHECK (the sibling; P2)
- TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY (PERC-02a, done in #955)
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (births: (A') covers newborn_archetype)
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/mechanics/04_strategic_cognition.md, docs/guidelines/intentional_divergences.md 2.210, docs/parity_ledger/strategic_cognition.yaml STRAT-352, docs/engine/known_limitations.md §1.3

## Related Stored Artifacts
- None.

## Related Code Areas
- src/systems/world_systems/generator.py (EntityGenerator)
- its callers: creature_territory.py, boss.py, calamity.py, certification/scenarios.py
- src/content/species_senses.py

## Durable state, lifecycle and clocks
No new durable state. The check reads the catalog's species sense_profile at content load and at spawn. No record, field or clock is added.

## Assumptions / Open Questions
- Whether every species committed spawner content can name is already profiled. If one isn't, the content-load check refuses committed content. Then a content fix comes first, and this ticket can't land green until it does. AGREED (rpg-designer): bring the designer the species and the file naming it; the designer rules the content fix (give it a profile, or remove or rename the reference) before the check lands. The check is NEVER loosened to let content through.
- KNOWN CONTENT ROWS (lane B, inspected, 2026-11-19, from the step-5 #965 trace): spawn_monster occupations bear, harpy and golem have NO entry in data/content/living/species.yaml. Only wolf (:30), spider (:81) and slime (:267) exist. Yet generator.py SPAWN_KIND_CATALOG_FACTION (:37-39) gives them wild_beast_pack. get_kind_properties returns (None, None) for them, so they are neither profiled nor wild. The content-load check will refuse them, so the designer rules the content fix first. slime has a species but amorphous_body `diet: []` (body_models.yaml:75); rpg-designer (2026-11-19) ruled slime an INTENDED interim: no diet means it stays faction-judged (owner row 62, CONFLICT-03), so it is not a content row here.
- DESIGN CHOICE BEFORE CODE (rpg-designer): once the load check refuses unprofiled kinds, camps that roll bear, harpy or golem will fail. This ticket must choose, and the designer rules before code: (i) add species entries (body, diet, senses) for them, or (ii) drop them from the camp tables and SPAWN_KIND_CATALOG_FACTION. The check must NOT land while camps can still roll them.

## Problem
`EntityGenerator`'s spawn paths built bodies with no sense check, so a species with no usable sense profile spawned mid-run would have gone blind, and a species in no compiled world was never checked at all.

## Approach
The spawn paths build through the checked seam (`species_builder`), and every world compile now checks all species' sense profiles before tick 0. No species, spawn rate or content row changed.

## Revert Path
Revert the merge commit. No durable state, record or content changed.

## Implementation Notes
- 2026-12-17, RULED NOT M1 HARD; filed for after M1 (rpg-planner under owner pace #1093 7799757328 (f): a defect is M1 HARD only if it breaks an M1 done item).
  - Evidence: lane B read 3699fa408 through a subagent, nothing run. All 14 species entries resolve a sense profile. Every mid-run spawn caller is flag-OFF (WORLD_BOSS, CREATURE_TERRITORY, MAGICAL_DEMONIC) or certification/tools, so no gate world reaches an unprofiled kind. The only unprofiled kinds are world_boss and magical_demonic_entity, both flag-OFF and on the non-living allowlist. No gate-error hit was found in the 12 newest rpg-measure dirs, though these were not confirmed gate runs and logging_errors json was not searched. The content side already rules the path out.
  - The ticket text is STALE, so re-scope before pickup:
    - A kind with NO species entry gets baseline senses and a DEBUG line, not an ERROR, and is not blind. ERROR comes only when an entry's profile fails to resolve.
    - Both `*_offspring` spawn methods are gone.
    - No spawn path calls a senses check today, so scope 1 and 3 still stand for the remaining paths.
  - Re-check if any of those flags turns ON in a gate world.

- 2026-12-20, M1 HARD by owner order #1093 7884048859 item (2); the 12-17 'not M1 HARD' note above is superseded.
- 2026-12-20, rpg-planner ruling B (checked build, `species_builder`), GO with conditions: a real compile-path test for the load refusal; a mutant check on the source scan; kit EQUAL in both cells. The bear/harpy/golem labels: rpg-planner sent 'leave the rows' to rpg-designer; ruling pending, to be recorded here before the PR. Plan: staging artifacts.

- 2026-12-20, rpg-designer ruled (d) = (iii), LEAVE the faction-map rows (investigation.md 9aa749b7 §(d), generator.py:38-40), with two conditions:
  1. PR-body disclosure, verbatim: "bear/harpy/golem (and goblin_warrior, goblin_raider, orc_warrior, bandit) are occupation-label keys of SPAWN_KIND_CATALOG_FACTION with no species; unreachable today. If a spawner ever passes one, check B gives baseline senses at DEBUG, the silent fallback the kernel spec forbids for species."
  2. Skippable work, no ticket of its own: drop these keys the next time generator.py's map is touched for another reason.

- 2026-12-20, expectation change ruled by rpg-planner 12-20 (q143 @ 802e3fb5c), reason below. It lifts plan item (e) "no existing expectation changes" for two tests only; the all-species compile preflight and `species_builder` stay.
  1. `test_every_production_kind_writer_is_one_of_the_tested_sites`: `generator.py` leaves the expected set. Its writers moved into the checked seam (`checked_builder.py`), which is already listed; the set shrinking is the intended result. The per-spawn-method tests in `test_mid_run_spawn_senses.py` now guard `generator.py`.
  2. The campaign-site test's premise (a species in no compiled world, so the compile path does not reach it) is the gap this ticket closes. Split: a new test shows the compile preflight refuses the species before any campaign body is built; the site test patches the preflight to a no-op so the site check stays proven as defence in depth.
- 2026-12-20, q143 result: gate worlds EQUAL, 0 logged errors in both arms. The 2 SimQ reds (`simq_routing` seed42 500t and 1000t COGNITION) also fail at base: disclose in the PR body.

## Test Summary
Kit `verify_kit_v1.sh` (sha256 1a4c7d61) at d1e5b2270, base c06874b56: 4512 items, `-m "not extra_slow"` (slow included), 4503 passed, 2 failed (the pre-existing `simq_routing` seed42 500t and 1000t COGNITION tests, red on base too), 0 INTERNALERROR. Gate worlds `crowded_frontier` s42, `frontier_living_world` s456, `urban_political` s42 at 1000 ticks: 10/10 hashes EQUAL, 0 logged errors on both arms. The capture control (`capture_control_v2.sh`) proved the error handler records a `src` logger ERROR (1 row, 1 hit; q150, `out_capture2`; the kit run is q147, `out_verify2`). mypy, code health and import contracts pass. The last commit tightens one test assertion after that run; CI covers it.

Lint note: the kit's static step lists 2 ruff findings on `compiler.py` `compile`. Both rows exist at base (46 > 10 at :476; 45 > 10 at :487 at head): the count improved, and the matcher reads a changed count as new.

## Files Changed
`src/systems/world_systems/generator.py`, `src/content/repository.py`, `src/worldbuilding/compiler.py`; tests under `tests/unit/{world,worldbuilding,core,domains/campaigns}`; Bible ch. 04, divergence 2.210, STRAT-352, known_limitations.

## Completion Summary
Mid-run spawners and every world compile refuse a content species with no usable sense profile. Gate worlds are unchanged. The designer disclosure in Implementation Notes goes into the PR body. `compiler.py` health headroom (compile 494/503, class 587/596) is left on purpose for ubuntu 8b (+7); ceilings were not tightened. Per-spawn cost is one dict lookup.
