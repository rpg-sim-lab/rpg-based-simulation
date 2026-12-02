---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION
phase: done
date: 2026-11-17
tags: []
---

# TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION

## Title
Decisions see other bodies only through perception, and 'coming for me' reads observable intent only (PERC-02b)

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
PERC-02b, the second half of TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS: one perceived_neighbours(subject, state, radius=10) query, every decision read of another body through it, and observable intent only.

## Scope
1. perceived_neighbours(subject, state, radius=10) = radius pre-filter, sense gate, saliency top-k; each site keeps its current radius.
2. Move the ~13 decision reads of another body (and the sites 02a left day-by-default) onto it; list each site's audit verdict (decision read vs build/arrival read) in the PR body; misfits go to rpg-planner as ticket candidates.
3. _coming_for drops the task-payload read: it closed the distance on its last step, or hit within the existing hit window (the constant the hit-acting predicate uses).
4. The run-ledger sampler uses the same query.
5. Divergence 2.211, ledger STRAT-353.

## Out of Scope
- Stealth and concealment; weather's perception multiplier (unread today; it stays unread).
- Balance tuning (Phase 3).

## Acceptance Criteria
- P1: decision-path reads of another body that bypass perceived_neighbours: 0 (static allowlist test).
- P4: a 'coming for me' verdict that read another body's task: 0 (static plus unit).

## Related Tickets
- TCK-20261109-M1-HONEST-PERCEPTION-DEFAULTS (parent)
- TCK-20261117-EACH-BODY-PERCEIVES-BY-ITS-SPECIES-SENSES-AND-SIGNALS-FOLLOW-THE-BODY (02a, lands first; this branch stacks on it)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (Item 3)
- docs/world_rules/knowledge-agency/perception.md (PERC-02, on main with the planner's docs PR)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION/

## Related Code Areas
src/world/perception/, src/engine/appraisal.py, src/engine/hostility.py, src/engine/tactical*.py, data/content/living/

## Assumptions / Open Questions
None open; rulings by rpg-designer relayed by rpg-planner 2026-11-17 (split into 02a/02b; derive at read; unprofiled fixtures counted).

## Implementation Notes
Filed with 02a's PR; stacked on 02a. Landed with the staging artifacts in `agent-working/stored_artifacts/TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION/` (plan, investigation, test_plan, docs_draft). Merged with main after the calibration (#1020); owner rulings are cited in the Test Summary.

## Test Summary
Written at close (2026-11-29). Labels: executed (a run on the named head), inspected (a read only).

Executed on `b37cf02d7` (3b merged with main `001ba6538`, which carries the perception calibration #1020), marker filter "not slow and not extra_slow", outputs in `/mnt/data2/rpg-measure/perc02b_merge/`:
- `tests/unit` by directory: 11,731 passed, 0 failed (engine 1497 with 3 skipped, observability 1261, tools 1455, domains 1148, strategic 1104, world 717). Both `lifecycle_full_coverage_world` pin tests and both hash-seed tests pass.
- `tests/integration` by directory: 1,148 passed, 0 failed (campaigns 20, kernel 139, observability 136).
- `tests/integration/campaigns/test_catalog_entity_spawn_wiring.py` with slow included: 13 passed.
- `tests/architecture`: 262 passed.
- Static against `001ba6538` (80 changed files): code health rc 0, packages rc 0, import contracts rc 0, mypy baseline filter rc 0 with 0 lines.
- Static P1 allowlist (0 unlisted, 3 deferred: D22, D24, D25; `TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES`) and the P4 unit tests are part of the unit run above.

Reds met on the way, each stopped and decided by an owner or lead record (none edited on my own):
- Task-only fixtures re-driven with a felt hit or a closing step, one changed-expectation row per file (owner #715 7237767905, rows A-D).
- S3/S4 (`test_expanded_goals`): day clock, the xfails removed (designer ruling ba60c385, #715 7241988349).
- The two held-target night rows: foe moved from 4 to 8 tiles, a setup change (S8 #715 7248941667; at 4 tiles by night the gate gives 0.1701 against the 0.15 threshold, at 8 it refuses).
- The strict xfail on `test_real_campaign_episode_makes_deliberate_attacks` removed and its perceived-hostile mirror now calls `perceived_neighbours` (owner #715 7249493263, item 1).
- The kernel characterization fixture repinned for `lifecycle_full_coverage_world:42` (owner #715 7249493263, item 2): 293 outputs over 97 of 200 calls (103-199); `as_built` and `default_flags` 0 moved; `dungeon_crawl` and `unit_corpus` 0 moved; determinism holds (default and ALT_HASH_SEED runs identical). The cause is INFERENCE, not traced: the world forks at call 103 through this branch on top of the calibration's repin (which forked at 125).

Not run: the own-job run (P1 and P4 counts, wall time per tick); it follows CI and its S9. The STRAT-353 ledger row stays `missing` ("NOT RUN") until then.

## Files Changed
80 files against main `001ba6538`: 31 under `src/` (the `perceived_neighbours` query, the decision sites, `tactical_threat`, `appraisal`, `hostility`, the engagement-settings family), 31 under `tests/` plus the repinned fixture, and docs, registry, ticket and monitoring files. `git diff --stat origin/main..HEAD` is the list.

## Completion Summary
Done at `b37cf02d7` plus this close-out commit. A decision now sees another body only through `perceived_neighbours` (radius, sense gate, then saliency cap, with a felt hit counted), and "coming for me" reads a closing step or a hit within the window, never the other's task (divergence 2.211, STRAT-353). P1: 0 unlisted bypasses, 3 deferred (D22, D24, D25). P4: 0 "coming for me" verdicts read a task.

Open items, each with its own ticket or limits line: `TCK-20261006-CAMPAIGN-EPISODE-COMBAT-TEST-RED-BECAUSE-NO-DELIBERATE-ATTACK-ONLY-OPPORTUNITY-ATTACKS` stays OPEN (the test passes only with the calibration and this branch together, seed 42 at exactly 3, seed 1337 at 2); the own-job run was done after this text (stage 1 read 42ba67f0, 3 of 3 worlds; FC-1 found there was fixed, fc0a6105); the deferred domain-phase reads are `TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES`.
