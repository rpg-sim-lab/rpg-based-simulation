---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE
artifact_type: plan
tags: [cognition]
---

# Plan v2 (last, amended for design-fit): a body takes a lesson from a stronger one (TCK-20261226-A-BODY-TAKES-A-LESSON-FROM-A-STRONGER-ONE, #1093 8086210617)
Read-only; nothing run. Read: main 3377b9ea76, news head dcd7a8d1c9, rpg-shop-at-the-door 2ed5ef7af7, plan_buy_gear_v2. Code branches from the news head once rpg-planner has passed it.
On the news head: `ErrandWorld(ground_remains, can_ask, nothing_to_tell)`, `ErrandActSpec.rests_the_act`, `news.willing_tellers`/`can_be_asked`, `can_understand`. Not there: buying's `offer` and way row, the meal reserve (quests PR 2). Build none twice.

## Ticket amendments (first commit)
- Scope 2: "any stronger body it knows ... free and willing" -> "a body it perceives now that `can_be_asked` (awake, not lodged, not in a fight), is not hostile, understands it and is at least one level above". Willing = not hostile and the price paid; no answer decision.
- Acceptance "one level below gains nothing" -> "a body never reaches the teacher's level by lessons" (a level caused by same-tick fight XP is accepted).
- PR Watch: "A lesson counts as a way once the daily batch shows lessons: accepted LESSON transfers per world per day; 0 everywhere = not yet a way."
- No seeded levels; day 1 has none. rpg-planner, last batch: one level above happens usually 3-15 per world.
- Price 10 + reserve 20: merchants, blacksmith, mage, ranger, warlords can pay; guards (20), workers, goblins, beasts cannot. No-archetype heroes: left.

## Design
- `GoalKind.STRENGTH = "strength"`. The PROJECT kind is that same value, with no `ProjectKind` member, as curiosity does. A later fight way settles its relation to combat goals in its own ticket.
- `data/content/strategy/strength_settings.yaml`: STRENGTH option rows (id, act, bid_base, bid_per_level, bid_cap, give_up_ticks) and per-ACT values `lesson: {price: 10, xp: 30, talk_tiles: 2}`. Validate xp x 1.5 < 100.
- Teacher: the nearest of `willing_tellers` with grant >= 1 (ties: highest level, id). Level is known through speech: read only for these bodies (ch04, one sentence). No memory of teachers.
- Grant, computed at PLAN time and carried on the intent: headroom = XP to the teacher's level - current points - 1; g = min(row xp, largest g with int(g x multiplier) <= headroom). g < 1: no offer, no bid, no intent, so no coin moves.
- Transfer: `source_kind="LESSON"`, `source_id`=teacher, `gold_cost`=price, `reward_upd=RewardUpdate(xp_gain=g)`, `transaction_id`. The resolver checks ONLY the transaction id (existing check) and the student's coin.
- Coin: student `gold_delta=-price`; teacher `SourceDebit` with `gold_delta=+price` (`_apply_source_debits` passes its negation to `taking`, so positive credits). Comment the sign in code.
- Layering: `core/conservation.py` imports no engine, progression or content; its branch reads intent fields only.
- One a day: id `lesson:{student}:{tick // TICKS_PER_DAY}` in `processed_transaction_ids`. That list grows and is not pruned; any future pruning must keep the current day's ids.
- Errand: `ErrandAct.LESSON`, target `body_target(teacher)`, `moving=True`, `rests_the_act={REFUSED, ARRIVED}`. `present` = existing `can_ask` (name kept). `at_place`: `offer` true -> None, else REFUSED. `on_the_way`: today's or previous tick's id -> ARRIVED; `tick >= until_tick` -> TIME_SPENT.
- ErrandWorld gets nothing of the lesson's own: only `can_ask` (existing) and `offer`, which buying adds.
- A failed task ends REFUSED, resting the act: each refusal cause (teacher gone, coin, grant) reads false in `offer`, so `at_place` says REFUSED; a used id reads ARRIVED. A LESSON row in `_ENDS_HELD_REASONS_BY_ACTION` ends the task.
- Time limit: the brief's `until_tick`, as ask: `ErrandSearch((), (), tick + give_up_ticks)`. No new field or clock. The name "Search" no longer fits a lesson: RENAME RULING asked (`ErrandBrief`).
- The scorer does not scan the id list: it uses `resting()`. A body superseded after paying may set out again and ends ARRIVED at once; count transfers, never ARRIVED ends.
- Bid = min(40, max(duty, aggression) x (bid_base + bid_per_level x (gap - 1))); first values 20, 10, unmeasured.

## Seam list (every new or newly shared call across modules)
| Seam | Signature | Caller |
|---|---|---|
| core/strategic (new) | `lesson_transaction_id(student_id: int, tick: int) -> str` | strategy/errand, engine/lesson |
| engine/lesson (new) | `find_teacher(state, student) -> Optional[EntityState]` | ai/goals/strength_scorer |
| engine/lesson (new) | `offer_lesson(state, body, project, objective) -> bool` | buying's way table, behind `ErrandWorld.offer` |
| engine/lesson (new) | `lesson_task(state, body, project, objective) -> Optional[dict]` | buying's way table (door task), from the reach step within `talk_tiles` |
| engine/lesson (new) | `plan_lesson(state, student, teacher_id: int) -> ResourceTransferIntent \| ReasonCode` | engine/domain/action_router (`LESSON`) |
| engine/evolution (extracted) | `xp_multiplier(entity, tick: int) -> float` | engine/lesson, evolution itself |
| content/strength_settings (new) | `strength_settings() -> StrengthSettings` | strength_scorer, engine/lesson |
| ai/goals (new) | `StrengthScorer` registered for `GoalKind.STRENGTH` | GoalRegistry |
| core/conservation (new branch) | source kind `LESSON` -> internal `_lesson_result` | existing resolver dispatch |
| engine/news (existing) | `willing_tellers(state, asker) -> List[EntityState]` | engine/lesson (new caller) |
| engine/news (existing) | `can_ask(state, asker, teller_id: int) -> bool` | `ErrandWorld.can_ask`, now also LESSON's `present` |
| strategy/errand (buying adds) | `ErrandWorld.offer(state, body, project, objective) -> bool` | LESSON's `at_place`; wired in live_record_route |
| src/economy (quests PR 2) | reserve accessor, name set there | engine/lesson |
Inside engine/lesson only: `lesson_grant(student, teacher_level: int, tick: int) -> int`, the one grant function (find_teacher, offer, plan).

## Steps (one commit each), then tests
1 ticket amendments + data/schema; 2 grant, `engine/lesson`, resolver; 3 act, way row, task, router; 4 scorer + GoalKind; 5 scene, ch01/ch04, divergence. Design-fit review before code.
Unit: each gate; gap 0 none; gap 1 stops 1 XP short; rested clamp; AT THE CEILING (own row: bid 0, no walk, no intent, no coin moved); second same day refused, next day accepted; short purse: no coin, no XP; teacher gone: REFUSED, act rests; coin conserved; no shared language: level not read; midnight ARRIVED; save/load; same seed same result.
Scene, real kernel, default flags, human and elf, teacher one and two levels up: walks, pays, gains; no second that day; never reaches the teacher; control without coin never walks. Count REFUSED ends and accepted transfers. Plus architecture, mypy, whole unit/integration/mechanic_scenarios/tools.

## Pins likely to move; limits
Enum/goal registry drift test, `goal_classes.json` + cognition_metrics, ErrandAct values, catalog fingerprint, settings matrix, content_usage_matrix, gate digests, SimQ anchors, mechanisms.yaml.
Limits: no lesson until fights raise someone a level; teachers only in sight; a teacher takes any number and spends no time; a level-up heals fully (levelling rework); no skills or formula.

## Design-fit FITS WITH NOTES (round 2, 2026-12-26)
1 STRENGTH scorer looks up a (project kind, act) row returning target + gain, as buying does; find_teacher sits behind it (no direct call). bid_per_level -> bid_per_gain.
2 Check transaction ids for every day from set-out to now (late pass after midnight); test a pass several ticks after midnight.
3 ErrandSearch -> ErrandBrief rename: own commit, waits for rpg-planner's ruling.
4 Test: two students, one teacher, same tick: coin conserved.

## rpg-planner 2026-12-26: APPROVED with notes 1, 2, 4
2: check ids for days from set-out tick to now (two or three at most). 3: rename ErrandSearch -> ErrandBrief, own commit, first in the lesson branch, after search B and news are on main, no behaviour change; if the checkpoint stores the class or field name `errand_search`, rename class only, leave field, no alias. Order: gear-buying act, then lesson; full sha of each to planner.

## Deviations
- No separate `offer_lesson`: `way_has_offer` (the way's task is not None) is the offer.
- The way row lives in `engine/gear_ways`, renamed `Way`/`WAYS`, with `from_reach` (the act is taken from `talk_tiles`, without walking the last tile).
- `find_teacher` takes an `accept` filter (resting teachers); `lesson_prospect` added as the way's offer before setting out.
- `bid_per_level` of this plan is `bid_per_gain` (the task note).
- `keeps_coin` is not checked: a lesson spends coin only.
- Static checks found the walk step, the resolver and the scorer's signature over limits: `_walk_or_use` and `_paid_work_result` extracted.
- A `strength` row in the day-rhythm table.
- rpg-planner ruling: `bid_base` 20 to 40, `bid_cap` 40 to 45 (the planned values left a one-level teacher at 18, under the winner floor 20). A unit row pins the floor; the scene keeps one and two levels up.
- The `better_gear` day-rhythm row and the `gear_settings` matrix row now come from the gear branch (merged in).
- `compile_context.json` files are not regenerated here (the kit does it; the catalog fingerprint moves).
- Main brought in after gear buying: the kept-back coin is set there, so the lesson acts in real worlds and competes with better gear for the same coin (rpg-planner: wanted).
- `strength_errand_started` / `strength_errand_ended` added, on changes only, unscored.
- `engine/gear_ways` renamed `engine/errand_ways` (rpg-planner). The scene reads the real reserve (rpg-planner).
- The door step takes the finished task, to stay within the argument limit; no rule changes.
- Review of the finished diff (architecture-reviewer, read by rpg-planner): refused only within talk reach (a moved teacher is followed); the teacher's side is read at the answer, shared with news (`news.teller_in_reach`, `news.will_answer`); a student in a fight is not refused; the pulling drives are a list in the settings row (#1093 8142474941); the held bid reads the way's prospect. The schema keeps its own copy of 1.5 and 100 (a validator sees one record and may not import the engine); a test holds them to the real values.
- `plan_lesson` no longer asks whether today's lesson id is processed: the walk step runs on a worker without the processed ids (the full run's executor tests failed on it). The resolver refuses a second one a day, as before.
