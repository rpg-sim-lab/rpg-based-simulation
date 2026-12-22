---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-A-GUILD-HALL-AND-A-MEMBERSHIP-RECORD-JOINED-LEFT-AND-CLOSED-AT-DEATH

## Title
A guild hall and a membership record, joined, left and closed at death (item 8 stages 8b + JOIN/C1)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 30; src 300-600; layers 4

## Request Summary
This is a child of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP. It covers stage 8b (the guild record and the guild hall content) and stage JOIN/C1 (joining and leaving as their own unflagged step), in one PR as the plan requires: a record without its join writer would be durable state with no lifecycle. The design is the kernel spec `docs/plans/systemic_world/m1_kernel_spec_item_8.md` §3 point 5. The steps, files, do-not-touch lists, tests and docs are in the parent's `plan.md` sections "8b" and "JOIN/C1". This ticket does not restate them.

## Scope
- 8b steps 1-5 as in plan.md: GuildMembership/GuildState, the durability plumbing, all-membership lookups, the guild hall catalog entry and module content (one per world with the hall seeded at compile), and the shaped presenter.
- JOIN/C1 steps 1-4 as in plan.md:
  - Step 1, the join scorer, and step 3, the leave decision, follow owner Q1 = A (#1093 7740529631). Adventurer-family occupations declare a guild affinity as a typed content field, for example `guild_affinity: <guild hall catalog id>` on the occupation in `roles.yaml`, checked by the content validator. The scorer scores joining against the subject's other goals from that declared affinity, never from an occupation or role id. The starting trio are NOT pre-seeded as members.
  - Leaving follows loss of that occupation and needs no permission (ORG-05). Q2 = A is ruled (#634 7740252357): 8c lifts the CITIZEN gate (`occupation_change_scorer.py:33`) for adventurer-family occupations. Until 8c lands an adventurer cannot lose its occupation, so the leave half of step 3 WAITS ON 8C, which lands after the re-anchor and R3a. In this PR the LEAVE update, ApplyPath's LEFT closure and their tests are built and proven by unit tests (`test_leave_closes_with_left`). Live leave traffic starts when 8c merges; 8c's PR wires and measures it.
- Which occupations form the adventurer family: the 4-occupation reading confirmed in #634 7740252357 (hero, mage, hunter, shaman; `roles.yaml` :9, :126, :180, :189). The affinity is declared per occupation and never hardcoded.
- Ordering, refusals and the single writer exactly as in plan.md "Other writers to `AuthoritativeState.guilds`".

## Out of Scope
- `GuildNeedScorer`, `GuildVisitPhase`, `GuildAction.visit` and the quest flag at `pipeline.py:374` (C1: the quest visit is unchanged).
- `ClanState`.
- Any gift or privilege from membership (Q3: the guild gives nothing).
- `grade_anchors.json` and `tests/simulation_quality/**` before the ONE re-anchor merges.
- Stages 8a, 8c, 8d and 8e.

## Acceptance Criteria
- Module worlds have exactly one guild with its hall (G7: urban_political 1, crowded_frontier 1, frontier_living_world 0). Other worlds have none.
- Membership is typed durable state with join, leave and death closure. Only ApplyPath writes it. It round-trips through checkpoints, older checkpoints load with `{}`, and lookups return every membership sorted by guild id.
- Joins happen with the quest flag OFF (leave traffic from 8c on), from a declared occupation affinity, through typed GuildUpdates.
- Every test named under 8b and JOIN/C1 in plan.md and test_plan.md passes, and `test_guild_visit_phase.py` and `test_guild_need_scorer.py` stay green and unedited.
- Docs as in plan.md: ch07 :300/:302, ORG-05 implemented, `docs/core/state.md`, the `authoritative_pipeline.md` row, a regenerated `phase_inventory.md`, the `scorers.py` docstring, and a new parity row in `social_narrative.yaml`.
- Not run-neutral. Measure at the decision-76 floor (3 worlds × 5 seeds × 5000 ticks per arm, plus every world holding an affected known entry). Re-pin the 9 module worlds' SimQ cells with attribution, AFTER the ONE re-anchor.

## Related Tickets
- TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (parent)
- TCK-20261214-ONE-RE-ANCHOR-OF-THE-103-HELD-SIMQ-ROWS-AFTER-OFFSETS-AND-MIN-EVENTS (merge gate)
- TCK-20261028-CURRENT-PROJECT-CLEARED-WITHOUT-ENDING-LEAVES-ORPHANED-ACTIVE-RECORDS (complete the project, never clear it)
- TCK-20261216-EVERY-SRC-BODY-BUILDER-STATES-ITS-ROLE-AND-FACTION (8a0, merged in #1141)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md §3 point 5
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/{plan,investigation,test_plan}.md
- docs/mechanics/07_social_political_dynamics.md; docs/world_rules organizations (ORG-05)

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/state.py, src/core/update_models/world.py, src/core/updates.py, src/engine/apply.py, checkpoint.py, checkpoint_fields.py, executor.py, worker_protocol.py
- src/ai/goals/, src/engine/pipeline_phases/, src/engine/pipeline.py, src/engine/access_audit/declarations.py
- data/content/world/buildings.yaml, data/content/world_modules/hero_adventurers.yaml, roles.yaml, src/worldbuilding/compiler.py
- src/api/presenters/, src/api/schemas.py

## Assumptions / Open Questions
- The field name and shape of the affinity are the implementer's choice. It must be typed, validated and declared per occupation.
- Gate: code may be written now (owner go relayed by lead, 2026-12-16: no pytest/mypy before the re-anchor seal). The PR merges only after the ONE re-anchor, with its own attributed re-pin.
- 8b must land before 8d, because both edit hero_adventurers.yaml.

## Durable state, lifecycle and clocks
- `AuthoritativeState.guilds: Dict[str, GuildState]`.
- A record is created by a JOIN at the hall (joined_tick) and closed by a LEAVE (ended_by=LEFT, left_tick) or by death in the death tick (ended_by=DEATH). DISSOLVED is reserved.
- It is written only by ApplyPath, in checkpoint digests, and inspected through the shaped guild view.

## Problem
There is no guild record: the hero "guild" is a role label and a faction bucket, not membership a person chooses.

## Approach
A clan-shaped typed record, a hall in module content, and an unflagged join/leave/death lifecycle driven by a declared occupation affinity, per plan.md 8b and JOIN/C1.

## Revert Path
Revert the PR. Old checkpoints carry no guilds field, and the field rule fills it with `{}`, so the revert is load-safe.

## Implementation Notes
Branch rpg-ubuntu-item8-stage-8b-guild-membership, local; main 49e3302ab and the item 8 spec branch 04c5a6396 merged. Records: `GuildState`/`GuildMembership` (src/core/guild_state.py; the membership closes with `closed_by` = `GuildClosedBy` DEATH/LEFT, renamed from ended_by to keep the project-only ended_by guard exact, planner decision), apply in src/engine/guild_clan_apply.py, guild seeding in `_seed_guild_hall` (compiler.py). JOIN/C1: `RoleDefinition.guild_affinity` (CAT-REL-020), `GoalKind.GUILD_JOIN`, `GuildJoinScorer`, `GuildJoinPhase` (unflagged, after guild_visit), presenter + schemas (no route), divergence 2.280, parity SOC-282. Code health, no ceiling raised: compile 500 lines (ceiling 503; main 493), class 593 (596; 587), compile complexity 133 (143; 130).

## Test Summary
- Non-slow, in 4 parts under a 3G no-swap cap: core+engine 2732 passed, ai/world/factions/guild/content/strategic/worldassembly/worldbuilding 3301, api+architecture+integration/worldassembly 711, observability 1392 + 5 failed. The 5: three duckdb/phase9 tests hit a duckdb OutOfMemory under the cap and pass alone on 8b and on main (36/36 on each); the other two are the extractor pins below, now re-pinned. A first full run died in a socketserver-thread segfault that did not reproduce (environment/memory).
- @slow of the touched domains, all green: tests/mechanic_scenarios 3, tests/unit/engine 4, tests/integration/kernel 2; tests/unit/world and tests/integration/worldassembly have no slow tests.
- Reds caused by 8b, fixed with a stated reason: occupation-reader allowlist (+2 files that ask guild_affinity_of), true-map allowlist (GuildJoinScorer S2B_II like GuildNeedScorer; GuildJoinPhase._hall_reached CHOSEN_TARGET; follow-up count 14->15, retired by TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES), access_audit pin equals the static reads, project ended_by guard (guild field renamed closed_by), guild_action dormancy (docstring no longer names the quest action).
- Extractor characterization, lifecycle_full_coverage_world:42, calls 93, 104, 130, 136, 165, 186 re-pinned (dungeon_crawl unchanged), planner agreed. Cause: the guild hall (7th building, RNG draw) moves entity 6's brain wake. Call 104 (tick 105): update.entity_updates has 28 keys vs 27 at CONTROL 49e3302ab, keys differ by {6}, entity state identical; the rollback-path extractor then emits plateau (+biological under NORMAL) for entity 6. With the join patched out (guild_affinity_of -> None in scorer and phase) the update still appears, and 0 guild joins/projects occur in 188 ticks. Calls 93, 130, 136, 165, 186: same entity_updates keys, same entity state, same event set under both all_off configs, reordered only.
- Acceptance-criteria measurement (decision-76 floor and the 9 module worlds' SimQ cells): see Completion Summary.
- Post-merge (origin/main 40516c415, #1192, merge commit 0da13323d) non-slow, split, 3G no-swap cap: determinism suite + extractor characterization + simulation_quality + unit/tools 2332 passed (1 atlas pin, fixed below); core+engine 2734; ai/content/world/worldassembly/worldbuilding/strategic 3132; api+architecture+integration/worldassembly 725; tests/tools in 3 chunks 2440+1321+3939 passed (2 reds in the first chunk were MemoryError in generate_retro under the cap; both files pass alone, 15 passed); tests/unit/observability: 120 files each pass alone; the whole dir in one process segfaults in duckdb under the cap (environment; test_duckdb_query_service passes alone, 3). No determinism, digest, characterization or SimQ pin moved after the merge: #1192 is observer-only.
- Atlas pin test_mapping_covers_exactly_73_of_the_atlas_carded_mechanisms: guild_membership has no atlas card, unmapped set 42 to 43 (rpg-planner (a), 2026-12-22).
- Earlier non-slow parts did not include tests/tools, tests/unit/tools and tests/simulation_quality; they are covered by the post-merge run above.
- Live-signal golden (red in CI), re-recorded after the cause was proven: perf_counter_ns reads per tick are 69 x6 then 68 x10 both with and without the guild_join line; with the line removed the rows equal the old golden exactly; modes match on all 16 ticks. Scripted diff of old against new golden (only phase_runs +1 and the new key run_guild_join: 1 allowed, in signals.metrics, start and end): `ticks 16 unexpected: []`. This replaces the clock-read cause guessed in review 7936252221.
- The join's utility and reach moved to data/content/strategy/guild_settings.yaml (same values 25.0 and 1.0; test_guild_settings.py). After it: unit/content + ai/goals + guild join phase + golden 473 passed; determinism suite, extractor characterization, tests/architecture, unit/tools, corpus registry 2089 passed; mypy gate rc 0; code health OK.

## Files Changed
See the PR diff; main areas: src/core (guild_state, canonical_strata, state, update_models), src/engine (guild_clan_apply, pipeline_phases/guild_join, access_audit), src/ai/goals/guild_join_scorer.py, src/content/guild_affinity.py, src/worldassembly (compiler, building_profile), src/api (presenters/guilds, schemas), data/content (buildings, roles, hero_adventurers, activity_settings), tests, docs.

## Completion Summary
Decision-76 floor (CONTROL 49e3302ab vs TREATMENT 257507433, seeds 42-46, 5000t): PASS. frontier_living_world 125 to 125; urban_political 92 to 85 (mean -1.40, SE 1.94), no drift; crowded_frontier 129 to 134 (+5 = floor, mean +1.00 vs 2*SE 1.10): no drift, at the line (goblin COMBAT 43 to 42, human COMBAT 75 to 79, orc COMBAT 7 to 8, orc STARVATION 1 to 2; hall or join proximity untraced); no extinctions. hero_guild_routing pass: PASS, 72 to 73.
SimQ: this PR changes no anchor. The four stale rows (seed42_1000t and seed42_2000t PROGRESSION, seed456_1000t COMBAT and NARRATIVE) are re-pinned to CONTROL means in a separate fixture-only PR (rpg-planner review 7936252221); until it merges and main is merged here, those rows may be out of band on this branch. Evidence: stored_artifacts/<this ticket>/reanchor_provenance.tsv. Corpus registry regenerated (hall adds a building). CONTROL 49e3302ab vs main 40516c415: k0 rows identical, so CONTROL stays valid.
Hunger rows per day, base against head: not recorded by the decision-76 floor runs (their records hold final alive/death cause and movement counters only); no new run.
Mechanism registry: guild_membership entry added; wider-scope pins 437 to 438 / 284 to 285; atlas unmapped 42 to 43.
Run data: ids in stored_artifacts/<this ticket>/data_runs_ids.txt (1026) and data_runs_ids_postmerge.txt (482, written by the post-merge test runs), cleaned by id.
