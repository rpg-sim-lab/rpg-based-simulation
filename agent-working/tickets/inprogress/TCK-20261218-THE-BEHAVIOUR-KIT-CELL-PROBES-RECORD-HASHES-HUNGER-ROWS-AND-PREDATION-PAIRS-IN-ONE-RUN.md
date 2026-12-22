---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN
phase: open
date: 2026-12-18
tags: [testing, architecture]
---

# TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN

## Title
The behaviour kit cell probes record hashes, hunger rows and predation pairs in one run

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Ticket 2 of 4 in `docs/plans/test_architecture/standard_behaviour_kit.md` (owner #1093 7836193209; lead approved with notes on 2026-12-18). Lane B's disk-only measurement code (the q92 leash/hunger kit and the q94 food-taboos kit) moves into tracked, parameterised probes, and the kit gets its cells stage. Ownership was ruled by rpg-planner on 2026-12-18: the probes live in `tools/rpg_measure/behaviour_probes/` (rpg-planner's tree, rpg-planner reviews what they measure), and the cells stage wiring is in testing-planner's `tools/test_architecture/behaviour_kit/`. rpg-planner dispatches this ticket to rpg-implementer-2 after item 6 R2's merge ask.

## Scope
1. Probe `tools/rpg_measure/behaviour_probes/cell_probe.py <world> <seed> <ticks> <out.json>`. It builds the world with `tools/test_architecture/rpg_gate_run.py::build_kernel` and records, in one run:
   - the per-tick `CanonicalStateHasher` hash;
   - the hunger spy's per-day data (ported from lane B `hunger_spy.py`);
   - predation events by (predator kind, prey kind) (ported from the run mode of lane B `food_taboo_pair_probe_v2.py`, with the taboo, faction and static-catalogue parts dropped).

   The file name matches busy_gate's heavy-word rule (`*_probe.py`).
2. Spy-neutrality control: a no-spy twin run of the same cell must end on the same final hash. The kit runs it on one cell per kit run (rpg-planner: the twin check stays in the kit). It runs on the full matrix when the probe version changes.
3. Table logic (no `src` import; it lives in `behaviour_probes/spies/<name>_summary.py`, where the cells stage loads it, per testing-planner 2026-12-22): first-diff tick per cell; the four per-day hunger rows per side (starvation deaths over hunger-bearing living bodies, crossings of line 95, weakened ≥85 body-days, the 10% one-day flag; owner #715 6999193768, 6999218200); unresolved crossings on head that base lacks (only "starved" or "still unresolved, not censored" is a FINDING); predation pair counts base vs head. Generic STOP lines: a kind goes extinct on head but not on base; a new same-kind or person-on-person pair appears on head.
4. The cells stage in `behaviour_kit`. It runs the matrix from `default.yaml` (rpg-planner 2026-12-18: crowded_frontier, frontier_living_world, urban_political x seeds 42/123/456 x 7200 ticks; the timing medians moved to TCK-20261222-THE-BEHAVIOUR-KIT-CELLS-STAGE-REPORTS-NO-TICK-TIME-MEDIANS, rpg-planner 2026-12-22) strictly after the static stage and never alongside tests. Its summary line ends the `.out`.

## Out of Scope
Taboo-specific sections (q94 E/H, faction tables). The tests stage (ticket 3) and SimQ (ticket 4). Any change to `src/`.

## Acceptance Criteria
- AC1 (lead note 5, bit for bit): a kit run on base 40516c415 (#1192) and head 02764455725cebb4ae4470fdc3faacd61ef8a91d (#1203) reproduces the reference table's per-day hunger-row lines (`day N <kind>: base ... -> head ...`), its first-diff lines and its FINDINGS line byte for byte. The reference is q92's `table.out` in lane B's `leash-r1/hunger_rows_v2` on the measurement disk, 172 lines, sha256 `4b3e11101e266249103c299e71b3919ee2e9a9c726523248773d656a366a2b93`. The leash-specific lines (EntityGenerator calls, leash flags) are excluded by a filter that the PR states. Amended by rpg-planner 2026-12-22: the hunger rows come from the cause record, which #1158's f5eabfcb and 20318ae1 predate; the q92 table above is for that old pair, so the bit-for-bit reference for the new pair is to be re-stated by rpg-planner before this AC is run.
- AC2: the spy-neutrality control passes on all 9 cells once (a new probe version).
- AC3: predation pair counts on one q94 cell match q94's section D for the same cell and head, or the PR explains each difference.
- AC4: the table logic has unit tests on fixtures cut from the real q92 and q94 outputs (CI, no host slot); the probes' own tests run in a host slot.
- AC5: mypy and code health are clean; tests/architecture passes.

## Related Tickets
TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT (ticket 1; this ticket starts after it lands or stacks on it).

## Related Docs
docs/plans/test_architecture/standard_behaviour_kit.md.

## Related Stored Artifacts
None tracked. The lane B sources (leash-r1 hunger kit, food-taboos-r2 pair probe and table) are on the measurement disk; rpg-implementer-2 wrote them.

## Related Code Areas
tools/rpg_measure/behaviour_probes/ (new); tools/test_architecture/behaviour_kit/ (cells stage, tables); tools/test_architecture/rpg_gate_run.py (build_kernel, read only).

## Assumptions / Open Questions
- Every probe run needs rpg-planner's HOST GO, and the stages run in series.
- Not on M1's critical path.

## Durable state, lifecycle and clocks
None in the sim. The probes read state and never write it; the twin check guards that.

## Problem
The hunger rows, first-diff tick and predation pairs are only measured by disk-only scripts written for one PR each.

## Approach
Port the lane B probes once, generically. The kit's cells stage runs them over the matrix held in config.

## Revert Path
Revert the PR. The kit's cells stage goes back to "not yet automated: hand step".

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
