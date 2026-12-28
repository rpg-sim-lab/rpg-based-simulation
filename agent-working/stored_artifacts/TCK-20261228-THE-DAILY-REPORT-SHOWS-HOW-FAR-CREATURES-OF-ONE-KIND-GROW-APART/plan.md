---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART
artifact_type: plan
date: 2026-12-28
tags: [testing, observability]
---

# Plan

## Scope guards
- Change only the files named below. No change in `src/`, `data/`, `config/`, and none in `rpg_gate_run.py`, `rpg_gate_harness.py` or `kernel_pinning.py`.
- Everything else on the page stays as it is. No item in section 1, no alarm.

## Steps
1. `nightly_batch/daily_report_activity.yaml`: a block `growth` with `pair_level_from: 2`, `apart_percent: 10`, `grown_level: 3`, each with a short comment. `nightly_batch_activity.py`: a frozen dataclass `Growth` in the settings, as `Danger` is.
2. New module `nightly_batch_growth.py` (standard library only, no `src` import): `growth_of(bodies, pair_level_from, apart_percent, grown_level) -> Dict[str, Any]`, where `bodies` gives `(kind, work, level, full health)` per body; `work` may be None.
   - A group is the bodies of one kind, work and level, with level >= `pair_level_from`. Every pair of two bodies in a group counts once. A pair is apart when `100 * |a - b| >= apart_percent * min(a, b)`.
   - Returns `{"pair_level_from": .., "apart_percent": .., "grown_level": .., "kinds": {kind: [apart, pairs, grown, bodies, highest level]}}`; `grown` is the bodies at `grown_level` or more. A kind without pairs has zeros there.
3. `nightly_batch_activity.py`: keep each body's `occupation` from its `body` row; `summary()` gets the key `growth`, made from the last `level` and `max_hp` of every body ever seen, dead ones too. A body that never got both fields is left out. Update the module docstring.
4. New module `daily_report_growth.py` (no `src` import, no yaml; the posting job imports it):
   - `lines(side, old, before, label_of) -> List[str]`: the sub-section `### Creatures of one kind grow apart`. `side` and `old` are cells as in `daily_report_town.lines`, over the runs both days have; `before` is the content of the "before" file or None; `label_of` maps a kind to the name the page uses (kinds with one name are added together).
   - Table 1, `Pairs of the same kind, work and level that are 10% or more apart in full health`; table 2, `Creatures at level 3 or more (highest level)`. The 10 and the 3 come from the block. Columns: kind, `Before (run N)` only when there is a "before" file, `Last`, `Now`. First row `All kinds`, then the kinds, most creatures first. A cell in table 1 is `3% (10 of 397)`, in table 2 `2% (12 of 1,071), highest 3`. The now cell is bold.
   - Runs are added together before dividing. A side with a run that has no `growth` shows a dash in all its cells. Runs, or a "before", with other limits than today's show a dash. A kind with no pairs on any side has no row in table 1; no pairs on one side only shows a dash there.
   - One line under the tables: "Goal of the milestone: 10 in 100 for all kinds together. Only totals over all runs count, and a few points up or down are chance. Dead creatures count with their last level and full health."
   - `read_before(path) -> Optional[Mapping]`: None when the file is missing or cannot be read. `BEFORE = nightly_batch/creature_milestone_before.json` beside the module; do not create that file.
   - `main`: `python3 -m tools.test_architecture.daily_report_growth --summary <summary.json> --run <id> --date <YYYY-MM-DD> --out <file>` writes `{"run", "date", "runs", "growth"}` with the runs added together; it refuses (exit 2, one plain line) when a run of the batch has no `growth`.
5. `daily_report_sections.py`: the sub-section goes right after the one of `daily_report_town`. Share number and percent helpers with `daily_report_town` instead of writing them again.
6. `docs/testing/nightly_batch_runbook.md`: name the new sub-section where the section table lists them; a short `### Creatures of one kind grow apart` explains the two numbers, why the pairs are printed, when a dash shows, how the "before" file is written, and that the brothers' scene is not in it.
7. Tests as in `test_plan.md`. Bring the ticket's Implementation Notes and Files Changed up to date.

## Acceptance criteria map
| AC | Step |
|---|---|
| 1, 2, 3, 4 | 1 to 5, tests |
| 5, 6 | testing-planner, on the kept records and the rendered page; not the worker |

## Stop and report instead of deciding
- A test outside the named files goes red.
- A step needs a file that is not named here.
