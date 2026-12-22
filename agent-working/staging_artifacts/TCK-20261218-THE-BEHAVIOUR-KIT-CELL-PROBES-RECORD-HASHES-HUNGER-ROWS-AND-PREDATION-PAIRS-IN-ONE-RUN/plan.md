---
status: active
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
