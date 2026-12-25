---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN
phase: open
date: 2026-12-23
tags: [simulation-quality, calibration, regression]
---

# TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN

## Title
The SimQ pins are re-measured once on main, after the last behaviour PR of the current landing chain

## Status
BLOCKED (waits for the landing chain and for an owner yes; not dispatched)

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 5; src none; layers 2

## Request Summary
R3b (role-name privileges) moves 57 of 891 SimQ anchor rows out of their pins, on 30 of 81 run keys. Its base has 0 rows out. Measured in its final kit, base d4b3f3b4c against head 3b57a3401, offset 0, with `compare_pillar`; rechecked by rpg-planner-ubuntu on 2026-12-23.

Several behaviour PRs land after it within days and move the same rows. Re-pinning in each PR would repeat the work and record pins from a branch. rpg-planner agreed on 2026-12-23: no PR of the chain edits a pin; one re-pin follows on main.

Chain, in no fixed order here: R3b; stage 8d; the guild fix; the due-body sweep fix; town defence step A; KindExperience. rpg-planner adds the u24 PR numbers.

Rows moved by each PR of the chain, against its own base:

| PR | row | base | head | cause |
|---|---|---|---|---|
| stage 8d (1e60394da to cd5fac2f3) | urban_political_seed42_500t FACTION | no data (1 event) | C -0.0868 (4 events) | the trio's fights with bandits count for the council, so the pair turns hostile at tick 357, not 865 |
| stage 8d | urban_political_seed42_1000t FACTION | C -0.0358 | C -0.0868 | the same |

## Scope
1. After the last PR of the chain is on main: run every key at offset 0 (a pair) and offsets 1 to 8 with `simq_reanchor --combined`, on one main sha.
2. One owner ask through the lead: the table of moved rows with old value, new value, spread and the PR that moved them.
3. After the yes: write the pins, the provenance record and the before/after table in one PR.
4. Remove the known-red entries that cite this ticket.
5. If the chain is not finished by 2026-12-30, rpg-planner and rpg-planner-ubuntu decide whether to re-pin what has landed.

## Out of Scope
- Any tolerance change or skip.
- A row whose move is a defect: that is fixed at its cause, not pinned.

## Acceptance Criteria
- All new pins come from one main sha, through the writer, with provenance as `baseline_change_policy.md` asks.
- Every row that leaves its old band names its cause or is listed as held, with an owner.
- The three tests below pass, and no known-red entry cites this ticket any more.
- The next scheduled SimQ nightly lists only rows that are held or explained.

## Related Tickets
- TCK-20261221-SIMQ-ANCHOR-TOLERANCES-COME-FROM-THE-MEASURED-RUN-SPREAD-NOT-ONE-RUN (the last re-pin, #1230)
- TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md
- docs/simulation_quality/audit_workflow.md

## Related Stored Artifacts
R3b's row file, committed with its PR.

## Related Code Areas
- tests/simulation_quality/fixtures/grade_anchors.json
- tests/unit/worldassembly/test_corpus_diversity.py
- tools/test_architecture/simq_reanchor.py
- tools/test_architecture/slow_known_reds.yaml

## Assumptions / Open Questions
- From TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED (closed 2026-12-25 without an answer): is a pillar with exactly `min_events` events a real score or noise?
- The known-red entries that cited this ticket were removed with their tests on 2026-12-25 (owner #1093 8052442722, point 2), so scope 4 has nothing left to remove.
- Depends on TCK-20261223-TESTS-RUN-THE-ENGINE-WITH-HARDCODED-ITEM-PRICES-INSTEAD-OF-THE-CONTENT-PRICES, which lands first as its own PR (rpg-planner, 2026-12-23). Otherwise the pins hold game-price values while the guards run at test prices.
- The owner's yes #1093 7950957676 covered only the re-pin of #1230. This one needs its own.
- Landing R3b with the three slow tests red is a separate owner yes, asked together with R3b's merge.
- testing-planner agreed on 2026-12-23: known-red entries for the three tests only after an owner yes, expiry 2027-01-31, removed by the re-pin PR.
- urban_political 123 500t COGNITION sits at `min_events` (3). If its 9 readings hold both a score and no data, it belongs in `at_the_line_cells.json`.

## Durable state, lifecycle and clocks
No durable state.

## Problem
The pins describe main before the chain. After it they are red without a defect, and per-PR re-pins would be repeated for the same rows.

## Approach
Every PR of the chain compares with its own base and lists its own moved rows. The pins move once, at the end, on main.

## Revert Path
Revert the re-pin PR.

## Implementation Notes
Slow tests red on R3b's head and green on its base, all in `test_corpus_diversity.py`:

| test | row | head | pin |
|---|---|---|---|
| test_urban_political_seed123_500t_cognition_grade_stability | COGNITION | scored | no data |
| test_urban_political_seed42_1000t_social_grade_stability | SOCIAL | 14.02 | 29.9 |
| test_frontier_living_world_seed123_200t_combat_narrative_grade_stability | COMBAT; NARRATIVE | 0.345; 3.03 | 0.268; 2.45 |

urban_political 42 1000t SOCIAL is not separable from chance: the means of offsets 1 to 8 are 23.2 on base and 20.4 on head, SE 3.0. Keys measured only at offset 0 do not separate effect from chance.

Main after R3b, no other behaviour PR landed (rpg-planner, 2026-12-23): nightly dispatch run 51318436449 at 856a1755d. All 891 rows equal R3b's recorded head scores in `r3b_simq_rows.jsonl`, to 1e-6. The run lists 61 NEW moves and 14 status flips against run 51083178143; every one is R3b's. 57 rows are out of their pins: 49 of the 61 and 8 of the 14. The other 12 and 6 moved inside their pins.

Consequence for the next PR of the chain: compare its rows with this run, not with 51083178143.

- 2026-12-24 (rpg-planner), PARKED until the milestone 1 review: owner #1093 8024911069 has SimQ scores reviewed once per milestone.

## Test Summary

## Files Changed

## Completion Summary
