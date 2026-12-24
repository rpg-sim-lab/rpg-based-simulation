---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN
artifact_type: plan
tags: [testing, architecture]
---

# Plan: hunger and predation spies, their tables, and findings from the cells stage

Plan only; goes to testing-planner first (rpg-planner, 2026-12-22). Base origin/main 0b27ceafc. No host run yet.

## Changes
1. `BP/spies/hunger.py` (patch spy on `ApplyPath.apply_generation`): port of `hunger_spy.py`'s Observer; plain-value state copied during calls; `records()` returns the per-species per-day rows. Bar values (95, 85, 2400, 0.10) come from a small data file beside the spy, covered by the pin.
2. `BP/spies/hunger_summary.py`: the four per-day rows per side, unresolved crossings on head that base lacks ("starved" or "still unresolved, not censored" only), extinct-kind line; byte-compatible with the q92 table lines.
3. `BP/spies/predation.py`: predation events by (predator kind, prey kind). **Target: decision needed (Q1).**
4. `BP/spies/predation_summary.py`: pair counts base vs head; a new same-kind or person-on-person pair on head.
5. Library change in `BK/cells_stage.py` (testing-planner's tree): `summarise` may return findings and stops beside notes (proposed: return a small result with `notes`, `findings`, `stops`; a plain list stays notes, so current summaries are unchanged). Add first-diff tick per cell from the recorded hashes.
6. `BK/default.yaml` / `job`: allow `hash_every` as a job override (AC1 needs 1); `stages: [cells]` for the AC1 run. Spy-declared environment (the OFF flags and no_replay) applied by the host before kernel build (Q3).
7. Docs: `BK/README.md:5` and `standard_behaviour_kit.md` rows for the cells stage.

## Not in this ticket
Timing medians (Q4), taboo sections, tests and SimQ stages, any `src/` change.

## Questions
- Q1 (rpg-planner, what is measured): predation target. (a) the kill/death apply, as `spies/__init__.py:19-20` advises: counts real predation, will not reproduce q94's section D, so AC3 is met by explaining the difference; (b) rebind every by-name import of `relation`: reproduces q94 but needs a multi-target rule in the library and counts evaluations, not kills. I recommend (a).
- Q2 (testing-planner): table logic in `BP/spies/*_summary.py` (where #1204 loads it) rather than in the kit as scope 3 says. I recommend following #1204.
- Q3 (testing-planner): how the host takes the run conditions the hunger spy needs.
- Q4 (rpg-planner): timing medians: in this ticket or a follow-up? I recommend a follow-up.
- Q5 (testing-planner): AC2 asks the twin on all 9 cells once; the stage twins 3. Add a `--twin-all` job flag for a new probe version.

## Order
Library change (5, 6) with testing-planner's review, then the hunger spy and AC1, then predation and AC3.

## N1: per output row, the cause record (#1192) or a patch spy (rpg-planner's rule; read from source, nothing run)

| Output fact | Cause record | Source used / what is missing |
|---|---|---|
| living at start of day, births and arrivals | `body` and `death` rows, `REMOVED` listed apart | read |
| starvation and other deaths | `death.cause` | read |
| starving-line (95) crossings | `line` rows, `starving`, `up` (a body first seen above the line gets one: `_hunger` defaults to 0.0) | read |
| weakened body-days (85) | `line` rows, `weakened`, up and down, one per transition, not sampled | read; derived per day from the intervals. To verify against hunger_spy on one cell |
| unresolved-crossing outcome | `line`, `meal` and `death` rows | read; the free-meal count per episode and "backed meal" must be checked against the meal rows before relying on them |
| extinct kind | `body` and `death` rows | read |
| predation pair: attacker kind, victim kind | `attack` rows with `hit or kill` (species, person) | read |
| predation yes/no per kill | **not in the record** (no relation or predation field; death has cause COMBAT/DEFEAT and killer) | patch spy on the kill apply, for this field only |
| first-diff tick | not the record's job | library (state hashes) |

So the hunger rows look readable without a patch spy, contrary to the expectation that body-days are sampled. Needed for that: the host sets `OBS_CAUSE_RECORD_DIR` for every cell before the kernel is built (a library setting beside `recording`), and the record's own refusal of incomplete files is kept.

**Trees older than #1192:** f5eabfcb (AC1 base) and 20318ae1 (AC1 head) both lack 40516c415 (`merge-base --is-ancestor` says no). Every record-based row prints "not available" there, never 0. AC1 needs all the `day N <kind>:` rows, first-diff and FINDINGS on those two trees, so as written it needs either a patch hunger spy or a newer AC1 base and head. rpg-planner decides.

## Decisions since
Q1 (a): patch the kill apply; each row carries attacker kind, victim kind and predation yes/no; AC3 reports both numbers and the difference. Q4: timing medians move to a P3 follow-up filed in the kit #2 PR; edit ticket scope 4.

Library part (items 5 and 6, review notes N2-N8) is coded; no spy yet. Built beyond the review text: the host loads the cause record with the refusing reader and hands spies both the file (`ctx.cause_record`) and the parsed record (`ctx.cause_rows`), and the probe sets and clears the cell's environment itself.

## Spies coded: patch spies, and why the cause record cannot supply each row (answers N1; rpg-planner 2026-12-22)

Both spies patch `ApplyPath.apply_generation` (a staticmethod looked up on the class at each call, so no by-name import bypasses it). `cause_record.py` is unchanged; `cause_record: on|off` stays, default off.

| Output row | Why the cause record cannot supply it |
|---|---|
| `day N <kind>` start-of-day living | no row for a revived body, so the count drifts; a body alive at the start and a birth on the first tick both show as a `body` row |
| `day N <kind>` starvation / other deaths | `death` rows would give it; it rides on the same pass because the living count cannot |
| `day N <kind>` crossings of 95 | a first sight above 95 writes an `up` row that is not a crossing and has to be inferred |
| `day N <kind>` weakened body-days | derivable from `line` rows, but on the same living set as above |
| unresolved crossings and FINDINGS | "backed meal" needs the eater's inventory or the corpse to move; a meal row has neither, and a drop under `meal_min_drop` has no row |
| hunger-bearing totals and extinct line | the need rate is not recorded |
| first-diff tick | not the record's job: the library's state hashes |
| predation pair and relation | no relation on a kill (`death` has cause and killer only) |
