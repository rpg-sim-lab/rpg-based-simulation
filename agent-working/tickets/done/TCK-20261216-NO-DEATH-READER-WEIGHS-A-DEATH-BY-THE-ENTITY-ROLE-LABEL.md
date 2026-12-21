---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL
phase: done
date: 2026-12-16
tags: []
---

# TCK-20261216-NO-DEATH-READER-WEIGHS-A-DEATH-BY-THE-ENTITY-ROLE-LABEL

## Title
The four campaign death readers stop reading payload entity_role, which nothing writes (item 8 stage 8c steps 3-4)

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
files 10; src 1-150; layers 2

## Request Summary
A stage of TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP (item 8), filed as its own child ticket by rpg-planner-ubuntu on 2026-12-16 so that the stage's PR closes a completed ticket (delivery_process.md, "PR size"). The parent stays open until its last stage. Spec: the parent's plan.md, section 8c, steps 3-4 only. Rulings: #634 7739331577, #634 7740252357.

## Scope
Plan section 8c steps 3-4: remove the four dead payload["entity_role"] death readers and update their unit tests to 'label adds nothing'; file the todo ticket 'renown from deeds has no reader at death' (ID-02); replace the ch05 posthumous-fame row near 05_world_evolution.md:736 with a Known gap: line citing it; parity rows named in plan 8c Docs. Not 8c steps 1-2.

## Out of Scope
Every other item 8 stage; see the parent plan's Dependency Map.

## Acceptance Criteria
- No reader in src reads payload["entity_role"].
- The PR shows the writer grep for "entity_role" and its output (no writer).
- Run-neutral: final canonical hash equal before and after on urban_political, frontier_living_world and crowded_frontier at s42 (ruling Q6, #634 7740252357).
- The ID-02 gap ticket is filed and cited by the ch05 Known gap: line.

## Related Tickets
- Parent: TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_item_8.md

## Related Stored Artifacts
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/ (plan.md section 8c, steps 3-4 only, investigation.md, test_plan.md)

## Related Code Areas
the four derivers under src/domains/{chronicle,culture,fame,belief_institution}/

## Assumptions / Open Questions
None beyond the parent's.

## Durable state, lifecycle and clocks
No durable state change.

## Problem
Four death readers weigh a death by a payload entity_role label that no code writes: dead branches that encode a role privilege (ID-02).

## Approach
Delete the readers with no-writer evidence, prove run-neutral by hash, record the missing renown-from-deeds reader as a known gap with a ticket.

## Revert Path
Revert the PR. The stage is run-neutral, so nothing downstream depends on it before the next stage.

## Implementation Notes
Removed: the `hero_bonus` in `src/domains/chronicle/significance.py` (score is now `min(1.0, base)`); the `entity_role == "HERO"` branch in `src/domains/culture/deriver.py` (hero_veneration now has no source); the `entity_death` + HERO branch in `src/domains/fame/deriver.py`; the role-keyed origin selection in `src/domains/belief_institution/deriver.py` (`_select_origin_events` now uses `best_quest` only, over `sorted(best_quest)`). Tests now say a label adds nothing. Docs: ch05 hero_veneration row, the posthumous-fame source row replaced by a `Known gap:` line citing TCK-20261216-RENOWN-FROM-DEEDS-HAS-NO-READER-AT-DEATH; fame_legend and culture_drift contracts; parity rows SOC-CHRON-001 and WORLD-FAME-001 text (status stays verified) and the belief row's test_path.

Writer grep on head 46d1836883f7 (`git grep -nE "[\"']entity_role[\"']" -- src tools scripts frontend`, minus three unrelated tools/mechanism_registry mapping files that use the word as a card name): four hits, all docstring lines saying the key has no writer (belief_institution/deriver.py:137, chronicle/significance.py:13, culture/deriver.py:11, fame/deriver.py:10). No dict-literal key, subscript assign, kwarg or `.get` of it remains in src, tools, scripts or frontend. Earlier grep at 1bb36d42d found no writer either (the campaigns orchestrator copies world-event payloads unchanged); one false hit, `identity_role =` in entity_inspector.py, because "identity" contains "entity".

allowlist row CultureDeriver.derive 'HERO' removed with its switch; approved by testing-planner (tests/architecture/name_switch_allowlist.yaml, 6 lines; no other edit under tests/architecture/; test_no_name_switches_in_decision_paths.py 58 passed).

Base: merged the 8a0 branch 84b077c84 (which includes origin/main after #1140 and #1143) into this branch; merge, no rebase.

## Test Summary
Hash run (the 8c ticket's run-neutral criterion, ruling Q6 #634 7740252357), 2026-12-16 17:16:49 to 17:21:10 +07: `python -m tools.rpg_measure.paired --neutral --jobs 2`, BEFORE c6952a0cab8cd80211ede22b12cb8db57e4f2e46 (tree 89b1e9e70744324b6b9a2baf7506e28cfb8918ad) against AFTER 7c8c63d34337bfd50e6f6cbbc32c97b8709cf039 (src diff = the four derivers), seed 42, 1000 ticks each, taskset 4-5, 3G no-swap scope, cache on /data. frontier_living_world db7dd976d39c44f7 IDENTICAL; urban_political 77625b033f4e5a17 IDENTICAL; crowded_frontier a7733056eece598e IDENTICAL. NEUTRAL PASS (verdict.json outcome PASS). Root /data/vboxuser/item8-8c-hash/.
Pre-push set on 3b6ffc1e7 (later commits only merge main and add shards): observability 1394 passed, 1 failed (test_phase9_mining, DuckDB out-of-memory in the full run, passes alone); simulation_quality not slow 650 passed; static 200; architecture 273; tests/tools in 8 pieces all green except piece 2, which hit MemoryError in one process (each file passes alone; t2a/t2b rerun 553 passed); worldassembly not slow 183; worldbuilding 524 passed 4 deselected (the @slow long-run stability tests are skipped, as CI skips them); content integration 119; focused 333; make code-health, typecheck-py, docs-registry, lint-imports all rc=0 (17 contracts kept). test_no_name_switches_in_decision_paths.py 58 passed.

## Files Changed
src/domains/belief_institution/deriver.py, src/domains/chronicle/significance.py, src/domains/culture/deriver.py, src/domains/fame/deriver.py; tests/unit/domains/{belief_institution,chronicle,culture,fame} and tests/integration culture acceptance; tests/architecture/name_switch_allowlist.yaml (one row, approved by testing-planner); docs/mechanics/05_world_evolution.md (Known gap line), docs/parity_ledger/{social_narrative,world_dynamics}.yaml, docs/world/{culture_drift_contract,fame_legend_contract}.md; the filed gap ticket TCK-20261216-RENOWN-FROM-DEEDS-HAS-NO-READER-AT-DEATH. 19 files, +266 -118 against c6952a0ca (excluding monitoring).

## Completion Summary
The four campaign death readers no longer read payload["entity_role"], which nothing writes (writer grep in Implementation Notes). The ch05 posthumous-fame row is a Known gap line citing the ID-02 gap ticket, which is filed. Run-neutral: the final canonical hash is equal before and after on the three worlds at seed 42 (Test Summary). The parent TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP stays open at 8c. Scratch run data under /data/vboxuser/8c-tmp and /data/vboxuser/item8-8c-hash is the implementer's and is kept until the PR merges.
