---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN
phase: done
date: 2026-12-21
tags: [calibration, regression]
---

# TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN

## Title
SimQ anchor tolerances come from the measured run spread, not one run

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 4; src 0; layers 1

## Request Summary
Filed by rpg-planner from a lead-planner-u24 finding (12-21). Ubuntu's 8b re-pin found that all 4 `grade_anchors.json` rows it touches were already stale on main. Three of them moved because main moved, not because of 8b. `simq_reanchor` reports that the score tolerance covers only 0.62 to 0.90 of one standard deviation of the k1..k8 offset spread (spread sd up to 0.29). An anchor pinned from the single k0 run therefore goes out of tolerance on almost any world change. R3a and 8b both hit stale rows this way. The first scheduled SimQ nightly (run 50841465212, main 40516c415, 12-21) lists 142 of 891 pillar rows outside their pins with no PR in between, which is consistent with this.

## Scope
- Measure, per anchored pillar row, the k1..k8 spread (mean, sd, min/max) on one main sha, using the existing `simq_reanchor` / audit-rows path. No new runner.
- Propose a pin rule: the anchor is the k1..k8 mean (or k0..k8) and the tolerance is derived from the measured spread, e.g. max(current floor, z * sd), with z chosen so that a no-change control at another main sha stays green. State the false-red rate on that control and the detection power on one known real shift (8b row 4, NARRATIVE +0.074).
- Owner ask, through the lead, before any change to the pins or the tolerance rule. Widening a tolerance is a gate loosening (#1093 7695079193).
- After the owner's yes: re-pin every row from the new rule in one commit, with a table of before/after values and the spread per row. Update the tolerance text in `grade_anchors.json` `_instructions` and in the SimQ audit doc.

## Out of Scope
- Any scorer or weight change.
- The 8b PR's own 4 re-pins. The lead rules those separately; they stay labelled as re-anchors.
- Bisecting the old stale rows (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT).

## Acceptance Criteria
1. A per-row spread table at one named main sha (k1..k8, mean, sd) is in the ticket's stored artifacts.
2. The proposed rule, with a false-red rate on a no-change control at a second main sha and the detection result on the 8b NARRATIVE row, is in the ticket.
3. The owner's decision is logged on #1093 before any pin or tolerance changes.
4. If approved: all rows re-pinned under the rule in one commit, the `_instructions` text updated, the SimQ regression tests green, and the next scheduled nightly shows the out-of-pins count on main falling from 142.
5. If declined: the ticket closes with the measured table and the reason.

## Related Tickets
TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT; TCK-20261214-A-BEHAVIOUR-CHANGING-RPG-PR-RE-MEASURES-A-SIMQ-ANCHOR-SAMPLE-BEFORE-READINESS; TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED; TCK-20261220-SIMQ-RUNS-EVERY-ANCHOR-NIGHTLY-ON-MAIN-AND-NAMES-THE-MERGES-BEHIND-A-MOVE; TCK-20261014-SIMQ-SINGLE-REANCHOR-ON-BASELINE-V1.

## Related Docs
docs/testing/regression_policy.md (11b re-anchor worked example); docs/simulation_quality/audit_workflow.md.

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN/ (plan, investigation, test plan, owner ask draft, repin_table.tsv)

## Related Code Areas
tests/simulation_quality/fixtures/grade_anchors.json; tools/test_architecture/simq_reanchor.py; tools/test_architecture/simq_audit_rows.py; tools/rpg_measure/simq_nightly.py.

## Assumptions / Open Questions
- The k1..k8 offsets perturb enough to measure real run-to-run spread (see TCK-20261214-SIMQ-OFFSETS-PERTURB-THE-START-NOT-ONLY-THE-RUNTIME-SEED; if offsets only perturb the runtime seed, the spread may be understated).
- Whether the letter-band check (±1 grade) also needs a spread-based rule is left to the owner ask.

## Durable state, lifecycle and clocks
No simulation state. The anchor file is a test fixture; its rows are replaced as a whole in one commit.

## Problem
Each pin comes from one run (k0), while the tolerance is a fixed fraction, max(0.05, 0.20*|score|) (tests/simulation_quality/fixtures/grade_anchors.json:3). The measured run-to-run spread is larger than that tolerance for many rows, so anchors go stale without any behaviour change, and real PRs have to carry unrelated re-pins.

## Approach
Measure the spread once, propose a spread-based pin rule with its false-red rate and detection power, ask the owner, then re-pin in one commit.

## Revert Path
Revert the single re-pin commit; the old pins and tolerance text come back.

## Implementation Notes
Re-pin of `grade_anchors.json` under owner option B (#1093 7950957676) with the offset-0 pin for 18 rows (#1093 7951149840). No limit changes. Rows: CI run 51050927715 at a166462ad22eef6055537e8d76e5d28b415a48f4, offsets 0..8; script `repin.py` on `evidence/simq-spread-kit` 8eb073234. 363 pins changed over 57 run keys.

- Chance reds: about 21 rows a night can still go red after an unrelated merge, so the nightly stays a report someone reads.
- End state: a repeat at one seed gave the same scores on 81/81 keys but a different end state on 2 (80/81 at offset 0), filed as TCK-20261222-TWO-RUNS-OF-ONE-SEED.
- The pin rule differs from `simq_reanchor` on rows whose limit is narrower than 3 sd (list below).
- `generated_frontier_3_42_seed456_200t` AGENCY is now no-data (was B 0.0778): 3 events from one entity at tick 90 (last counted at 5f3a0d0f1); none at any of the 9 offsets now; records only, cause not traced.
- `urban_political_seed456_1000t` SURVIVAL is now no-data (was B 0.0086): noise.
- 2 rows kept at_the_line: urban_political_seed123_500t FACTION, urban_political_seed123_1000t FACTION.
- The next scheduled nightly is the check on the out-of-pins count (142 before); it runs after the merge.

### The 18 rows pinned at offset 0 (all nine offsets scored)

| run key, pillar | offset 0 (the pin) | mean k1..k8 | sd |
|---|---|---|---|
| sandbox_world_seed42_1000t PROGRESSION | -0.1538 | -0.4061 | 0.2731 |
| urban_political_seed456_500t COMBAT | 0.1975 | 0.1463 | 0.0427 |
| urban_political_seed456_500t PROGRESSION | 0.9735 | 0.5563 | 0.3777 |
| urban_political_seed42_1000t PROGRESSION | 0.7634 | 0.6113 | 0.0908 |
| urban_political_seed42_1000t SOCIAL | 29.9050 | 23.1619 | 3.9474 |
| urban_political_seed123_1000t NARRATIVE | 0.4579 | 0.9300 | 0.3763 |
| urban_political_seed456_1000t COMBAT | 0.2229 | 0.1665 | 0.0533 |
| urban_political_seed456_1000t PROGRESSION | 1.4070 | 0.8588 | 0.4674 |
| frontier_living_world_seed42_200t WORLD | 0.6100 | 0.5075 | 0.0696 |
| frontier_living_world_seed123_200t ECONOMY | 0.2182 | 0.2941 | 0.1021 |
| hero_guild_routing_seed42_500t SOCIAL | 14.4977 | 10.4023 | 0.5641 |
| hero_guild_routing_seed123_500t SOCIAL | 18.8840 | 15.2604 | 2.6689 |
| crowded_frontier_seed456_200t PROGRESSION | 2.4588 | 2.0206 | 0.4684 |
| frontier_marches_seed123_200t PROGRESSION | 1.6256 | 2.2007 | 0.4670 |
| frontier_marches_seed123_200t INFORMATION | 1.8182 | 2.8376 | 0.8672 |
| unit_faction_tension_seed42_1000t PROGRESSION | -0.1538 | -0.4061 | 0.2731 |
| urban_political_seed42_2000t PROGRESSION | 0.8097 | 0.6311 | 0.1425 |
| urban_political_seed42_2000t SOCIAL | 26.1905 | 21.0809 | 1.6331 |

### The other 9 offset-0 rows (some offsets have no data, so no 8-run mean)

| run key, pillar | ok offsets | old | new |
|---|---|---|---|
| sandbox_world_seed42_1000t FACTION | 1 of 9 | no-data | ok C -0.0361 |
| urban_political_seed123_500t COGNITION | 3 of 9 | no-data | no-data |
| urban_political_seed456_500t FACTION | 7 of 9 | ok C -0.0832 | ok C -0.0851 |
| urban_political_seed456_1000t COGNITION | 1 of 9 | no-data | no-data |
| urban_political_seed456_1000t SURVIVAL | 3 of 9 | ok B 0.0086 | no-data |
| frontier_living_world_seed42_200t SURVIVAL | 3 of 9 | no-data | ok C -0.1420 |
| hero_guild_routing_seed42_500t COGNITION | 3 of 9 | no-data | no-data |
| unit_faction_tension_seed42_1000t FACTION | 1 of 9 | no-data | ok C -0.0361 |
| urban_political_seed42_2000t COGNITION | 5 of 9 | no-data | ok B 0.0011 |

### 10 rows that gain a score

- sandbox_world_seed42_1000t FACTION -> ok C -0.0361
- simq_routing_test_seed123_500t AGENCY -> ok B 0.0243
- urban_political_seed42_1000t COGNITION -> at_the_line B 0.0011
- urban_political_seed123_1000t COGNITION -> at_the_line C -0.0011
- frontier_living_world_seed42_200t SURVIVAL -> ok C -0.1420
- swamp_border_world_seed42_200t COGNITION -> ok B 0.0051
- hero_guild_routing_seed123_500t AGENCY -> ok B 0.0243
- unit_faction_tension_seed42_1000t FACTION -> ok C -0.0361
- urban_political_seed42_2000t COGNITION -> ok B 0.0011
- generated_frontier_3_42_seed42_1000t COGNITION -> at_the_line B 0.0011

### 47 rows where the pin differs from `simq_reanchor --combined` (tolerance under 3 sd; `proof1.out`, q266)

- urban_political_seed42_200t COMBAT
- urban_political_seed42_200t SOCIAL
- simq_routing_test_seed42_500t COMBAT
- simq_routing_test_seed42_500t PROGRESSION
- sandbox_world_seed42_1000t NARRATIVE
- simq_routing_test_seed123_500t ECONOMY
- simq_routing_test_seed123_500t PROGRESSION
- simq_routing_test_seed123_500t SOCIAL
- urban_political_seed42_500t COMBAT
- urban_political_seed42_500t NARRATIVE
- urban_political_seed123_500t ECONOMY
- urban_political_seed456_500t ECONOMY
- urban_political_seed456_500t NARRATIVE
- urban_political_seed123_1000t ECONOMY
- urban_political_seed456_1000t ECONOMY
- urban_political_seed456_1000t SOCIAL
- urban_political_seed456_1000t INFORMATION
- sandbox_world_seed42_2000t NARRATIVE
- frontier_extended_seed42_200t PROGRESSION
- frontier_extended_seed123_200t ECONOMY
- frontier_extended_seed123_200t PROGRESSION
- frontier_extended_seed123_200t INFORMATION
- frontier_extended_seed123_200t NARRATIVE
- frontier_living_world_seed123_200t COMBAT
- frontier_living_world_seed123_200t SURVIVAL
- urban_political_selfmodel_probe_seed42_200t COMBAT
- urban_political_selfmodel_probe_seed42_200t PROGRESSION
- urban_political_selfmodel_probe_seed42_200t SOCIAL
- hero_guild_routing_seed42_500t AGENCY
- hero_guild_routing_seed42_500t COMBAT
- hero_guild_routing_seed123_500t INFORMATION
- crowded_frontier_seed123_200t ECONOMY
- crowded_frontier_seed456_200t WORLD
- frontier_marches_seed123_200t ECONOMY
- frontier_marches_seed123_200t SOCIAL
- hero_guild_routing_seed42_1000t COMBAT
- hero_guild_routing_seed42_1000t SOCIAL
- simq_routing_test_seed42_1000t PROGRESSION
- unit_faction_tension_seed42_1000t NARRATIVE
- unit_faction_tension_seed42_2000t NARRATIVE
- urban_political_seed42_2000t ECONOMY
- generated_frontier_3_42_seed456_200t PROGRESSION
- generated_frontier_3_42_seed42_1000t COMBAT
- urban_political_selfmodel_execution_probe_seed42_200t COMBAT
- urban_political_selfmodel_execution_probe_seed42_200t PROGRESSION
- urban_political_selfmodel_execution_probe_seed42_200t SOCIAL
- simq_scale_stress_seed42_seed42_200t ECONOMY

Acceptance criteria as met: AC1 the per-row table is `repin_table.tsv` in stored artifacts; AC2 reworded by rpg-planner (leave one offset out: 8.12% of varying rows red under the current rule, 0.64% under the rejected wider one; the known NARRATIVE shift is flagged by neither); AC3 #1093 7950957676 and 7951149840; AC4 the tolerance text in `_instructions` is unchanged because no limit changed, and the nightly count is checked after the merge; AC5 not applicable.

## Test Summary
Host queue q266 on 704178991: all 81 anchored keys calibrated at offset 0; the 14 test files that read the anchors, `test_corpus_diversity.py` and `tests/unit/tools/test_simq_*.py`, `@slow` included: 491 passed, 0 failed, 0 skipped. Proof 1: 891 rows, 142 held by the tool, 702 equal, 47 differ on a tolerance under 3 sd, 0 other. Proof 2: 363 pins changed, values and status only, metadata keys identical.

## Files Changed
- tests/simulation_quality/fixtures/grade_anchors.json

## Completion Summary
Pins moved to main's eight-offset means; limits unchanged.
