---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS

## Title
A badly hurt body walks and runs slower until it heals

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 12; src 51-150; layers 3

## Request Summary
New gameplay designed by rpg-designer on 2026-12-25. Owner: yes, #1093 8061637941, "yes, but don't hardcode that only, they enter the state like weak or injured". All bodies move at the same speed, so no hunter catches running prey in the open. In 30 staged chases (q637), hunters caught 17 before #1373, 15 of them because the prey was stuck at its region's edge; with #1373 they catch 9, mostly at the edge of the world. Nobody caught a running quarry in the open on either side.

## Scope
- A badly hurt body enters a named state (injured) and leaves it when it heals. Slower movement is one effect of the state. Its start, its end and its effects are values in a data file, provisional, the same for every kind unless a natural trait differs.
- The state lives in an existing record. Proposed: the status effect on the body, which nothing creates today; not the wound, because wounds never heal by an earlier decision. rpg-designer rules on this before the plan.
- The step's time is multiplied by the pace the state declares.
- It goes into the existing step-time rule, in one shared function used by steps, swaps and yields.
- Mechanics Bible movement text says the same.

## Out of Scope
- Weighing flight by the slower pace: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (known gap, named in the PR body).
- Other causes (hunger, exhaustion) and other effects of the state.
- A speed per kind or per movement mode; healthy bodies do not change.
- Tuning after the first run.

## Acceptance Criteria
- [x] Design-fit reply on the plan before code; sent to the lead (rpg-planner passes the reply to the lead with the merge ask).
- [x] The movement code names no health share and no state by name; it asks for the pace of the body's states.
- [x] A body enters the state once and leaves it once while it heals (no flipping), read from typed events.
- [x] Real kernel, in the open far from any edge, wolf and human, each on a small plant eater, rows by the share left (rpg-designer, 2026-12-26): a blow that leaves the prey under 70% of today's maximum makes it injured and it is run down; a blow that leaves it at 70% or more does not slow it and it gets away; a second blow that takes it under 70% does. Control: the state declared without a movement effect; the prey gets away.
- [x] An injured hunter falls behind a healthy quarry.
- [x] Health moving between 70% and 80% does not flip the state; at 80% it ends and the pace is normal.
- [x] A body never injured travels in exactly as many ticks as before.
- [x] The PR body says that hurt townspeople escape less often.

## Related Tickets
- TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND (#1373), which lands first
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Related Docs
- docs/mechanics/ (movement and terrain cost)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS/ (plan, investigation, test_plan, design_fit_reply)

## Related Code Areas
- src/engine/movement.py
- src/engine/pipeline_phases/movement.py

## Assumptions / Open Questions
- TCK-20261114-REROUTE-RUNG (ubuntu) edits the same movement files; whoever merges second rechecks.

## Durable state, lifecycle and clocks
The state is durable: entered below one health share, left above a higher one or at death, in the checkpoint and visible to the inspector.

## Problem
A wounded animal runs as fast as a healthy one, so wounding prey does not help a hunter.

## Approach
A data row declares the state; one pure rule enters and leaves it at apply and at world compile; the step-time rule asks for the slowest held pace. Left out: weighing flight by the slower pace, other causes, and settling at checkpoint load.

## Revert Path
Revert the PR that lands it.

## Implementation Notes
- 2026-12-25, RULING (rpg-designer; replaces the health steps and the straight line of earlier today):
  - The state is a status effect of kind "injured", one state with one pace. Entered below 70% health, left at 80% or above; pace 1.4 (a step takes 1.4 times as long). All provisional, in data. Not half: one wolf bite leaves a small plant eater at 55%, one human blow at 65% (by formula), and one blow then an escape is how 24 of 59 wolf hunts and 114 of 180 human hunts failed (24 daily runs, d1641d699).
  - Movement asks what pace the body's states give; it never looks for the name or at health. With two slowing states the slowest counts; they do not multiply.
  - One place decides entering and leaving: where a health change is committed (blows, healing, rest, level-up, a change of maximum health). A body that starts the world hurt enters it at the start.
  - Held at most once; ended by its health rule only, never by an expiry tick.
  - The places that read "frozen" and "stunned" by name stay as they are.
  - Shown wherever a body's condition is shown.
  - "Weak" (hunger, tiredness) is named for later and not built. Design-fit checks on paper that it could be added as data plus its own start rule, with no change to movement.
  - If the catching test fails, the distance per tick goes to rpg-designer before a number changes.
- 2026-12-25, implementation:
  - Commit 1: the `combat.body_states` content family; `WOUNDED_HP_RATIO` and `_APPARENT_POWER_WOUNDED_HP_RATIO` are gone and both readers use `wounded_health_share()`.
  - Commit 2: `settled_effects` / `with_body_states` (`src/content/body_states.py`), `settle_body_states` / `step_cost` (`src/engine/body_states.py`), called from `ApplyPath._compute_entity_changes`, `MovementSystem._step_ready_tick` and `WorldCompiler.compile`; `body_state_events` in the all-bodies pass; `conditions` in the three entity views.
  - Deviation: the rule itself is in `src/content/body_states.py`, not `src/engine/`: the world compiler may not import a new engine module without a new import-linter exception.
  - Deviation: no API schema change: the entity detail has no typed schema that lists its fields. The frontend types are not changed.
  - Old limit: a hurt body in an older checkpoint enters at its next health change.
  - Unmerged PR #1394 adds `src/engine/decision/danger_reading.py`, which imports the removed `WOUNDED_HP_RATIO`; whoever merges second switches it to `wounded_health_share()`.
  - Open: `test_mechanism_registry_completeness_check` pins 284 unbound files; the two new `body_states.py` modules make it 286 by the check's own output. Binding or re-pinning is rpg-planner's ruling.
  - Test plan rows 10, 11, 16 (test_a_badly_hurt_quarry_is_run_down.py), 14 (test_a_badly_hurt_body_eats_no_later.py) and 18 (two tests in tests/unit/engine/test_body_states.py) are written and not yet run; their acceptance criteria stay unchecked until they pass. Row 18 compares an unhurt world's hash with and without the state rows, not with a hash taken from the old build; row 14 covers eating only.
  - First run (out_injured_1): the 8 reds in the walk and chase scenes were scene faults, fixed: held moves staged without a stored target purpose ended on tick 1; the hunter at hunger 85 struck weakened (person 5 of 20, quarry at 75 %, not injured; wolf 7, 65 %); the awake quarry moved off before the first blow. Not rerun.
  - Second run (out_injured_2): 38 pass, 1 red, one_blow[human], and it stays red: the scene is right and row 10 does not hold for a person. The blow wounds (over 25 % of max HP) and the wound cuts max HP from 20 to 17, so the quarry is at 13 of 17 (76 %), never injured, not slowed and not caught. A wolf: 11 of 16 (69 %), injured. The ruling's "by formula" 65 % and 55 % leave the wound out. For rpg-designer before any number or measure changes. This replaces the first run's "a fed person's blow leaves 65 %".
  - Row 10 is the catching test: if it fails at pace 1.4, the distance per tick goes to rpg-designer before a number changes.
- 2026-12-26, the second-blow row expects 6 of 13: the planner's 14 was wrong because the second wound lowers the maximum again.
- 2026-12-26, RULING (rpg-planner), test_fleeing_body_decides_again_when_its_leg_ends.py, a badly hurt body being slower: the human row keeps the shipped rules and 3 legs, its window is 80 ticks, and its idle ticks count from the first flight step until the hunted body dies or the window ends, in both arms.
- 2026-12-26, RULING (rpg-planner, after the probe rows): the undead row goes, because badly hurt the undead now turns and fights after three flight legs. In its place: a small plant eater at full health (20/20) hunted by a wolf (hunger 70), frontier_extended seed 42, four tiles apart, 90 ticks. Idle ticks are counted one way for both rows (first flight step until death or the window's end); MIN_LEGS and the assertions are unchanged.
- Probe figures (not a test run), wake / control with the wake off:
  - Old, base 19770e06f: human 2 or more legs and no idle / idles; undead 7 legs / idles 13 ticks.
  - On this branch before restaging: human control idles 7 ticks, then dies at 29; the undead turns to fight after 3 legs.
  - After: human (window 80) 6 legs, no idle, dies at 77; plant eater (window 90) 6 ended legs and one open, no idle / 3 ended legs and one open, idles 19 ticks with the wolf after it.
- 2026-12-26, RULING (rpg-designer): the one-blow rows go by the share left, not by hunter kind, and the share stays against today's maximum: wounds never heal, so against the unwounded maximum a small twice-wounded body could never reach 80%.

- 2026-12-26, after merging main: two older chase scenes were red because their hurt quarry is now injured and slower. the_undead_chases' quarry starts at 56 of 80 hp; the_human_flees' hunted human is a healthy timid equal of the undead. Both rows assert the runner is never injured; no expectation changed.
- 2026-12-26, the mechanism-registry pin note above is resolved: the two `body_states.py` files are bound to `status_effects` in registries/mechanisms.yaml, the pin is unchanged, and the completeness test passed (q791).
- 2026-12-26, the "not yet run" and "stays red" notes above are superseded by the runs in Test Summary.
- 2026-12-26, after review 8085953496 (rpg-planner rulings): a merge had brought back the unused `CAUTIOUS_SAFETY_PRESSURE` and its allowlist row; both removed. The opponent estimate's `wounded` sign now reads `wounded_health_share()` (same value, 0.70). The guard-a-wounded-ally branch (0.7, leader 0.8, `src/engine/tactical.py`) and the self estimate (0.5) ask other questions and keep their own shares. Not yet run.
- Restaged rows, exactly: `the_undead_chases` quarry starts at 56 of 80 hp (was 3), 60 ticks unchanged. `the_human_flees` hunted human starts healthy as a timid equal of the undead (was 3 hp), window 80 (was 30), idle ticks counted until death or window end (was until the last flight step), control still the wake switched off. `the_undead_flees` (90 ticks) is replaced by `the_plant_eater_flees` (90 ticks). "The 56 of 80 start and the healthy hunted human are right: both rows ask what a runner does when its leg ends, not how a dying body runs; at 3 hp they would test the new slowness instead. The hurt runner has its own rows; the controls still fail with the wake off (rpg-planner, 2026-12-26)."
- Design-fit reply recorded (FIT on plan version two). The later seam change `step_cost(entity, tile_cost)` was read by rpg-planner on 2026-12-26: FIT, no second design review (movement names no state or health number, one caller, a new state needs only a data row). rpg-planner passes the reply to the lead with the merge ask.
- 2026-12-26, merge of main 1501e70d4: `matrix_entry.py` and `settings_schema.py` take main's text, with `BodyStateDefinition` added to the schema file; `repository.py` keeps both families. `matrix.py` passed 1000 lines with both sides' rows, so the 17 rule-settings rows moved to `src/content/matrix_settings.py`, joined in at the same position (key order checked with `ast`, unchanged). `content_usage_matrix.md` was written by a stdlib script that reads the row literals in the generator's format (the generator imports `src` and was not run); it gains the `own_land` row main lacked and puts `combat/body_states` in sorted place. `matrix_settings.py` is cited by no mechanism, like `matrix.py` and `matrix_entry.py`: the completeness check reads 291 unbound files against a pin of 290. The pin is not raised; binding or re-pinning is rpg-planner's ruling.
- 2026-12-26, q815 passed on acba3f39f, which holds the review 8085953496 changes (supersedes "Not yet run" above). Review outcome: finding 1 fixed (5cb012400); finding 2 fixed for the opponent estimate (5cb012400), the guard-a-wounded-ally branch and the self estimate keep their own shares and the docs say so; finding 3 kept by rpg-planner's ruling above; findings 4 and 5 not changed.

## Test Summary
Result: q815 on acba3f39f (merged head): content 531, new tests 54, completeness 14, architecture 406 passed, 0 failed; mypy gate, code health and import contracts green.
Earlier q809: 54, 526, 406 and 7 passed.
Earlier q802 on 49318788f: 468 passed, 0 failed (54 scene and branch tests, architecture 406, arena quests 3, traceability 5, the last two run serially); mypy gate, code health and import contracts green.
Earlier q791 touched run: 9750 passed, 5 failed and 2 errors in arena quests and traceability; the same ids passed on base and passed serially in q802 (parallel-run effects: memory envelope in a long-lived xdist worker, shared run id). Its 4 failures in two older chase scenes were fixed by the healthy runners.
Known gap: a slowed body still weighs flight as if it could run (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN).
Known gap: one blow from a person does not injure or slow a small plant eater.

## Files Changed
- data/content/combat/body_states.yaml
- src/content/body_states.py, schema.py, repository.py, matrix.py, validator.py
- src/content/settings_schema.py, matrix_entry.py (split for the module line limit: `BodyStateDefinition` and `ContentFamilyMatrixEntry` moved there, no behaviour change)
- src/content/matrix_settings.py (the rule-settings rows, moved from matrix.py at the merge of main)
- tests/unit/content/test_content_usage_evidence.py
- src/engine/body_states.py, apply.py, movement.py, decision/threat_reading.py, decision/danger_reading.py
- src/domains/combat_engagement/power.py, perception.py
- src/worldbuilding/compiler.py
- src/observability/extraction/body_states.py, bodies.py
- src/api/presenters/state_presenter.py
- registries/mechanisms.yaml
- docs/mechanics/02_combat_laws.md, content_usage_matrix.md
- docs/engine/authoritative_pipeline.md, known_limitations.md, contracts/observability_contract.md
- tests/unit/content/test_body_states.py, tests/unit/engine/test_body_states.py
- tests/mechanic_scenarios/test_a_badly_hurt_body_walks_slower_until_it_heals.py, test_a_badly_hurt_quarry_is_run_down.py, test_a_badly_hurt_body_eats_no_later.py
- tests/mechanic_scenarios/test_fleeing_body_decides_again_when_its_leg_ends.py, test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- docs/brainstorm/rpg_feature_atlas.html, simulation_capabilities.html
- agent-working/stored_artifacts/TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS/{plan,investigation,test_plan,design_fit_reply}.md

## Completion Summary
A body below 70% health holds the state `injured` until 80% or death, and its steps take 1.4 times as long. The change is reported as typed events and shown in the entity views. The values are in a content file, which the brain's wounded judgements, apparent power and the opponent estimate also read. Hurt townspeople escape less often.
