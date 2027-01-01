---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-REPORT-SHOWS-THE-POWER-SCORE
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan

One worker run. No change under `src/`, no change of a check or an alarm.

## 1. The numbers of one run: `tools/test_architecture/nightly_batch_power.py` (new, no `src` import)

- `load_weights(path)`: date, commit, `human_level_1` and the five weights from `first_test_result.yaml`.
- `score(stats, weights)`: `100 / human_level_1 x health^w x attack^w x (1 + defence)^w x quickness^w / (1 - graze)^w`. A body without attack, health or quickness has score 0. Graze of 1 or more, or a missing stat: no score (`None`), never a guess.
- `fights_of(attacks, deaths, gap_ticks)`: the blows of one unordered pair, in order; a new fight when more than `gap_ticks` ticks pass without a blow of the pair, or after a death of one of them. Per fight: first striker, first and last tick, whether a third body struck or was struck by either of the two between the first and last tick (**helped**), and the winner: the one that killed the other, by the death row's `killer` (death tick from the last blow to 2 ticks after it). No death: no winner.
- `power_of(events, attacks, deaths, final_bodies, kind_of, weights, settings)` -> the block for `summary.json`:
  - `weights`: date and commit; `settings` used.
  - `began`: kind of the first striker -> `[stronger, about equal, weaker, less than half]`, fights of two only.
  - `began_helped`: the same four numbers for all kinds together, for helped fights.
  - `winners`: three gaps (under a fifth, a fifth to double, more than double) -> `[fights with a winner, won by the weaker]`, fights of two only; `no_winner`: how many judged fights of two had none.
  - `fights`: all fights, and `judged`: those with a score for both.
  - `scores`: kind -> list of `[level, score]` of the bodies alive at the end, at full health, rounded to whole numbers.
- **The two scores at the start of a fight** come from the first `combat_engagement_started` event of that pair inside the fight, current health in place of the largest. It counts only when no blow with damage of this pair came before it in the fight. Map the snapshots by body id, never by "attacker": **who began is the first striker in the blows**. Otherwise the fight is not judged.
- **Buckets**, with r = the beginner's score / the other's: stronger r > 1.2; about equal 1/1.2 <= r <= 1.2; weaker 0.5 <= r < 1/1.2; less than half r < 0.5. Gaps of table 2 use larger / smaller: up to 1.2, up to 2, above 2. Equal scores have no weaker one: left out of `winners`. One score of 0: the largest gap.
- The limits (1.2, 2, 100 ticks, fewest fights for the watch line 10) live in `nightly_batch/daily_report_activity.yaml` as `power:`, loaded like `growth:`.

## 2. Filling it: `nightly_batch_metrics.py`

`power(run_artifacts, record)` beside `quests` and `land_towns`: reads the events with `_read_events`, the rows from the record, the final bodies from `run_artifacts.state` (alive only; final stats: max health, `atk`, `def_stat`, `readiness_speed`, `evasion`; the same fields `bodies.sheet` reads). Kinds as the review record names them (`species_of`). Any failure gives `{not_read: reason}` like the others, so the other numbers stay. When fewer `combat_engagement_started` rows are in the file than the run's event count says, it is `not_read` too. Check that `summary.json` carries a new key of the cell; if the collector lists keys, add `power`.

## 3. The page: `tools/test_architecture/daily_report_power.py` (new), called after "Creatures of one kind grow apart" in section 3

Title `### How strong are they?` Use the kinds' plain names and order of the growth table. Today's batch only, all runs added together. Runs that are `not_read` are left out and their number is said; none left: one line "not measured". An older summary without the block prints the same line and never fails.

1. **"Who begins a fight against whom"**: kind | fights begun | against a weaker one | about equal | against a stronger one | against one more than twice as strong. Percent of the row. (A beginner that is stronger fights a weaker one.) Last row "With helpers, all kinds". Under it the watch line: the kind that most often begins a fight against one more than twice as strong, among kinds with 10 fights or more: "Most often against one more than twice as strong: wolves (12 of 80)". None: leave the line out.
2. **"Does the stronger win? (one against one)"**: gap | fights with a winner | won by the weaker one, as percent and count. Under it: "N more ended without a death. A weaker winner is no fault: wounds, tiredness, skills and flight decide too."
3. **"How strong bodies of one kind are at the end"**: kind | bodies | lowest | middle | highest | the same three for the level most of them have, with that level. A kind without living bodies: dashes. Middle = the median.
4. Foot, in small sentences: a level-1 human is 100; scores from a test of melee fights without skills, magic or special gear (weights of DATE, commit SHORT); in the first two tables health at that moment counts, which that test did not check; only fights that begin with a hit on an unhurt body can be judged: JUDGED of FIGHTS.

Under the pairs table of `daily_report_growth.py` add the sentence: "Full health only: bodies that differ in strength, endurance, agility, perception or spirit do not show here."

## 4. Runbook: one row for the new part and one short paragraph on how a fight is put together.

## Changes made while building

- `power_of` takes no `kind_of`: the beginner's kind is in the blow row, and each living body is passed with its kind.
- The settings are named `gap_ticks`, `equal_up_to` (1.2), `double` (2) and `watch_fewest`.
- The watch line picks the kind with the largest share of such fights (among kinds with `watch_fewest` fights or more), then the largest count.
- The record keeps one attacker per struck body and tick, so a helper whose every blow lands on the same tick as a partner's is not seen. Said in the runbook.
- The fewest fights for the watch line is 20, not 10 (rpg-designer after the trial page).
