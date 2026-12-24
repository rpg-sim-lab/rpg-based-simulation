---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA
artifact_type: plan
date: 2026-12-24
tags: [cognition]
---

# Implementation Plan: scored brain, slice 1 (flee, strike, eat here or carry on), v2.2

v2.2 = v2.1 + design-fit findings 1 to 8 + the designer's last answers. (v2.1 = v2 + the designer's answers, 0ff8f5f7.)

Status: design-fit review done (FITS WITH CHANGES, db7d53ce; the changes are in this text); rpg-designer's answers are in. No code written, no test or simulation run. Replaces v1; v1 is not needed.

**Rulings, later wins:** design v3; plan input v2; plan answers v1; C3 answer v2; answers on plan v2 (0ff8f5f7); two answers by message, 2026-12-24. Owner: #1093 8024911069, 8025134361, 8026826158.
**Evidence:** every code fact is INSPECTED at origin/main `9fabe2a8c` (includes #1284) or at `9aa411196` (#1275), `1e97ff007` (#1289). #1276 is merged (`1789e42cf`) and was read again on main at `a4c709a03`; the only src files that differ there from `9fabe2a8c` are `strategic.py`, `lodging.py`, `tactical_objective.py`, `tactical_rest.py`, `intelligence.py` and four files under `src/api`. #1275 and #1289 are still open. Nothing was executed; "paper" means the designer's arithmetic.

## Summary
Four small PRs come first, each correct alone: (a) resting in place never walks, (b) one threat reading with no behaviour change, (c) a finished flight leg wakes the brain, (d) the current project keeps its live score. Then PR 1 adds the numbers, the arithmetic and two durable records, with no caller. PR 2 switches the brain to one comparison, deletes the reflexes it replaces, and carries the wakes, the flight hold, the docs and one kernel scenario. No off switch, no live-scorer port, no scorer call from the brain.

## What the inputs got wrong, or did not see
1. **"The stored score is the one from creation" is only half true.** On a switch the suspended record already gets the live score, because `evaluate_project_switch` receives the entity from `with_live_current_score`. Only the project that stays current goes stale. PR (d) fixes that case.
2. **v1's swing wake would fire every tick.** The brain's own ATTACK is routed in the same tick. If the body is not ready, `pipeline_phases/actions.py` marks the payload `outcome: FAILURE`, reason `INSUFFICIENT_READINESS`, and keeps the task. "Payload holds an outcome" would match it. Step 2.6 excludes that reason.
3. **Deciding after each swing sends archers into melee.** `held_swing_update` needs adjacency. An unready ranged body gets None and falls through to pursuit. Today the repeated ATTACK task hides this. Step 2.3 fixes it.
4. **`recently_fought` has a second reader**, `engagement_candidates.py`. "Change it there only" also moves that one.
5. **`held_work_is_threatened` has four readers, not one:** the scheduler wake, `building_arrival`, `work_shift` and `opening_steps`. C10 changes all four.
6. **The two early returns in `execute_brain` are dead for normal bodies.** They need `work_kind == "IDLE"`, which nothing in src writes, and the second can never be reached after the first. PR 2 deletes them.
7. **A silent attacker is lost after 10 ticks.** `_felt_hit` keeps an unseen hitter perceived for 10 ticks; danger lasts 21. A limit here, not a fix (Q4); the defect has its own ticket, `TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS` (slice 3).
8. **Scores of `ProjectKind` projects:** the designer's statement holds; all four branches store `raw_score`.

## Order
#1276 is merged, so (a) and (c) may start. #1275 -> PR 1, which merges only once PR 2's plan is approved. (a) to (d) and PR 1 -> PR 2.
(a) to (d) do not depend on each other in behaviour, but they share files: (a) and (d) `core/strategic.py` and `intelligence.py`; (a) and (b) `tactical_rest.py`; (a), (c) and (d) ch04. **So they land one after another: (c); then (b), after #1289; then (d), after R3c.** (a) is never open beside one it shares a file with. (b) waits for #1289 because that changes the engage scorer beside its caller.

---

## Pre-core PR (a): resting in place never walks
Ticket written: `TCK-20261224-A-BODY-RESTING-WHERE-IT-STANDS-STILL-WALKS`. It carries C11 and design-fit finding 3. PR 2 assumes it is merged and only adds the row "flight just ended, rest-here tile 2 away: rests, no move", for recover and sleep.

## Pre-core PR (b): one threat reading, no behaviour change
- **Ticket:** `TCK-20261224-THE-PRESENT-THREAT-TEST-IS-READ-IN-ONE-PLACE-AND-SAYS-WHAT-EACH-THREAT-DOES`.
- **Title:** The present-threat test is read in one place, and says what each threat is doing. *Tier* standard, *type* refactor, *route* R2.
- **Problem:** the test is one function over a list, but its callers ask it in five modules and get back a flat list of terms. The scored brain needs the facts per body.
- **Files:** new `src/engine/decision/__init__.py`, new `src/engine/decision/threat_reading.py`; `src/engine/{tactical,tactical_threat,tactical_rest,work_wake}.py`; `src/ai/goals/present_threat.py`; `registries/mechanisms.yaml` (its rows cite `present_threat_terms`, `present_threats`, `safety_retreat_warranted`).
- **Change:** `read_threats(entity, hostiles, state) -> ThreatReading`. The reading holds the group terms in today's order (WOUNDED, ADJACENT, TARGETED, CLOSING, OUTMATCHED), one `ThreatFacts` per body (id, distance, adjacent, coming for me, closing), and `is_present`. It replaces `present_threat_terms` and `present_threats`, which are deleted. `ThreatTerm` and the three constants beside it move to the new module, and `tactical_threat` imports from it, never the reverse.
- **Which list each caller passes stays as it is.** This is what keeps behaviour identical:

| Caller | List today, unchanged |
|---|---|
| Panic flight in `evaluate_entity_intent` | `perceived_threats` over the neighbours (catalog hostility) |
| Safety retreat, same function | `hood.hostiles` (pair relation), a different list |
| `tactical_rest.in_danger` | the caller's list |
| `held_work_is_threatened` | `perceived_threats` within 10 tiles |
| `present_threat_to` (retreat scorer, `retreat_outcome`, `retreat_window_update`, `escalated_need_takes_switch`) | `perceived_hostiles` |

- **Do not touch:** `acting_threat_to`, `need_yields`, `_threat_resolved` (it asks another question), who is hostile, any distance or window, `src/systems` imports.
- **Acceptance criteria and tests**
  - AC1: a grid test of term lists, written and passing on the parent commit first, passes unchanged after. Rows: wounded alone, idle far hostile, adjacent, coming, closing, one equal and two equal near, no hostiles.
  - AC2: no pinned state hash is edited.
  - AC3: `judge_power` is called as often as before (one per hostile within 4 tiles, none without hostiles), by a counting test.
  - AC4: a scan test: nothing else in src builds the term list.
  - No scenario: no behaviour changes. If a hash moves, stop and report.
- **Durable state:** none. **Revert:** revert the PR.

## Pre-core PR (c): a flight leg that arrived wakes the brain
- **Ticket:** `TCK-20261224-A-FLEEING-BODY-DECIDES-AGAIN-ON-THE-TICK-AFTER-ITS-FLIGHT-LEG-ENDS`.
- **Title:** A fleeing body decides again on the tick after its flight leg ends. *Tier* standard, *type* bug, *route* R2.
- **Problem:** a leg that arrives ends as an idle task (`tracked_move_completion_update`). The body then waits for its (tick + id) % 10 turn: 1 to 9 ticks standing in front of its hunter.
- **Files:** `src/engine/candidate_selector.py`, `src/engine/scheduler.py`, `src/engine/domain/cognition.py`, ch04 (scheduling text).
- **Change**
  1. New `MovementCandidateSelector.flight_leg_done(entity, tick) -> bool`: `is_decided_flight`, `arrived_in_area`, and the body moved on the tick just resolved (`navigation.last_moved_tick == tick - 1`). The last part keeps a cornered body, whose target is its own tile, from waking every tick (C18). `is_decided_flight` is also true for `LEASH_RETURN` (it is in `FLIGHT_REASONS`), so a finished leash return wakes the brain too; that is intended. It is finished once the body is inside its home area. Confirm the off-by-one in the unit test: a step in tick T stamps T and is seen in T + 1.
  2. `_critical_item`: `flight_leg_done` joins `woken`, so the item becomes brain work and skips the readiness gate and the throttle.
  3. `execute_brain`: if the held leg is done and the decision sets no task, add the idle task and cleared target of `tracked_move_completion_update`. Otherwise the old move stays held.
- **Do not touch:** other moves; `KEEP_DISTANCE`, which is not in `FLIGHT_REASONS` (PR 2 takes it in); `move_ends_here`; any other wake; no new field.
- **Acceptance criteria and tests**
  - AC1, unit: a finished leg is brain work on the next tick, at readiness 0. The same for a finished `LEASH_RETURN`. A cornered flight, a leg still walking, and a finished move whose reason is not in `FLIGHT_REASONS` are not woken.
  - AC2, unit: a decision that issues no task ends the leg.
  - AC3, unit: the sequential executor and the worker give the same result.
  - AC4, one kernel scenario, default flags: a hunted body flees over several legs with no idle tick between them. Control in the same file: the cornered body keeps today's cadence. The parent commit's pause is quoted once in the PR body.
  - AC5: if a strict xfail in `test_decided_flight_holds_and_resolved_goals_do_not_pull.py` turns green, remove that row and say so. Do not close its ticket.
- **Durable state:** none. Hashes move where bodies flee; rpg-planner rules on each pin. **Revert:** revert the PR.

## Pre-core PR (d): the current project keeps its live score
- **Why its own PR and not PR 2:** it moves the hash of almost every body that holds a goal project. Inside PR 2 nobody could tell those changes from the brain's. It is also correct alone: ch04 already says switching compares live scores.
- **Ticket:** `TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE`.
- **Title:** The score a body keeps on its current goal is this pass's score, not the one from its creation. *Tier* standard, *type* bug, *route* R2.
- **Files:** `src/core/strategic.py`, `src/core/update_models/strategic.py`, `src/engine/patches.py` (`StrategicPatch.apply`), `src/systems/strategic_systems/intelligence.py`, ch04 ("Project Switching Compares Live Scores").
- **Change**
  1. Core `live_current_score(entity, live_scores) -> Optional[tuple[str, float]]`: project id and value, only when the current project is a `GoalKind`, a live score of the same kind exists, and the value differs. `with_live_current_score` calls it, so both use one matching rule. Its docstring ("never refreshed") is corrected.
  2. `StrategicUpdate.project_scores_set: Dict[str, float]`. Add it by hand to `is_noop` and `merge` (later wins per id); both list every field.
  3. `StrategicPatch.apply`: after the project records are merged, set `score` on each named project that still exists and is live (`is_live_project`). Never write a whole record.
  4. `evaluate_strategic_intent`: split at the point where the goals are scored. The outer part adds the score to whatever the inner part returns, so no return after scoring can miss it: route update, no capacity, switch, orphan, bandwidth, memory, boredom only, empty. The returns before scoring keep the last value.
- **Do not touch:** the switch rule, modifiers, `ProjectKind` scores, `process_project_outcome` (no caller in src; it goes to the cuts ticket).
- **Acceptance criteria and tests**
  - AC1: a project ended or removed in the same tick as a refresh stays ended.
  - AC2: every return kind after scoring carries the refresh (one parametrised test); a worker-fast-path return keeps the old value.
  - AC3: a `ProjectKind` project keeps its creation score; an unchanged score writes nothing.
  - AC4: merge in both orders; an objective change from another writer in the same tick survives.
  - AC5, one kernel scenario: a hungry body on a long walk; its stored score rises with its hunger. Control: a body on an adventure project keeps its score.
- **PR body:** capacity trimming ranks by `score`, so another project may be dropped; the recorder's `source_goal_score` becomes the live value; a score can be more than one pass old.
- **Durable state:** no new state field, only a new writer of `ProjectState.score`. **Revert:** revert the PR; the last refreshed values stay in saves and load normally.

---

## PR 1: data, arithmetic, records, no caller
Route R3 (data and `state.py`), as is PR 2. "No caller" means no decision reads it; only the start-up check of the settings runs.

**Step 1.1 Arithmetic**
- *Files:* new `src/core/decision_bids.py`; `tests/unit/core/test_decision_bids.py`.
- *Change:* frozen inputs and outputs that hold plain numbers and ids. No entity, state, catalog or clock. The rules are passed in as `BidRules`; core cannot import content. Contents: the seam list. Behaviour:
  - *Danger* as design v3 section 4: engaged max(180, 200 x harm); closing 200 x harm; near 50 x harm; in view 0. Engaged and closing add up, to 200. Of the near ones only the worst counts, and the total is the larger of the two.
  - *Answers:* flee weight = caution x chance to get away; strike weight = resolve x chance to win. The larger bids the danger, the other its share.
  - *Chance to get away:* 1 minus 0.2 per counted hit, not below 0. The hits lower it only while a strike is possible: with no strike candidate (`strike` is None) they are ignored, so a body that cannot hit back keeps running. Nowhere to go, or a lethal free swing, still sets it to 0.
  - *Reasons to fight* are added to the strike bid: motive x min(1, chance to win) for a chosen fight; grudge as below.
  - *Grudge* (C4): 40 x strength, where strength = min(1, max(0, stored grudge - `taken` / max hp)), with `taken` from this open fight. Subtract first, then cap: the stored value goes up to 5. Only against an engaged or closing threat. It is a plain addition, not multiplied by the chance; that is how the designer's 78 and 86 come out.
  - *Carry on:* min(160, score on the goal scale). The conversion uses the scale rule that moves here from `_score_scale_max`.
  - `choose`: +15 for the held action (one rule for all actions: same action, and at least one subject id in common, or both without a subject) while its bid before the bonus is at least 20. Bids under 20 lose to carry on. A tie keeps the held action, then goes by `HeldAction.rank`, with carry on last, then by id. **Only `choose` adds the head start**; no proposer, `_answers` or goal-layer function adds it.
- *Do not touch:* `tactical*.py`, `judge_power`, `intelligence.py`.
- *Verify:* each row of design v3 section 10's first table; each chase row as arithmetic (no evidence that the fight occurs); plan input v2's bids for 0 to 4 counted hits and the control's 4 and 5; two near-equal bids do not flip; no possible answer means no danger bid; a victim's own bites add no grudge; a grudge against a near threat adds nothing; a stored grudge of 3.0 with 40% of max hp taken this fight has strength 1 and adds 40 (cap first would give 0.6 and 24); five counted hits, no strike candidate, a way out: still flees; a score of 240 bids 160.

**Step 1.2 Settings family**
- *Files:* new `data/content/strategy/decision_settings.yaml`, new `src/content/decision_settings.py`; `src/content/{schema,matrix,repository}.py`; `src/engine/behavior_consumers.py`; `tests/unit/content/test_decision_settings.py`.
- *Change:* one record, built like `danger_settings` (definition class, `ContentFamilySpec`, matrix row, bound once per warmed catalog, no silent default). It returns core's `BidRules`.
- *Values:* floor 20; danger cap 200, struck minimum 180, near 50; harm steps 0.15 / 0.75 / 0.9 / 1.0, hurt share 0.5; engaged distance 4; caution 0.8 + 0.4, dread maximum 0.1; 0.2 per counted hit; resolve 0.6 + 0.8 and 0.7 + 0.3; win chances 2.2 / 0.55 / 0.3 / 0.15; head start 15; grudge maximum 40; carry-on cap 160 (the hunger pull ends at 160, so the cap changes nothing there today; it guards against later modifiers); pressing need 155; line 40 for food the body happens to have at hand (pack, or a carcass beside it); a meal its hunger project has arrived at has no line of its own, the floor of 20 does it; engage motive 40 + 40 x bravery + 20 x stamina share (today literals in `_engage_base`). The 21-tick hold stays in `engagement_settings.yaml` and is not copied.
- *Loader:* calls core `broken_checks(rules)` and refuses any broken one:
  1. Cornered, with an engaged threat and a strike candidate in reach: fights (C5).
  2. Stronger and rested, with a way out: fights.
  3. Equal or weaker, a flight that works, no chosen fight and no grudge: flees.
  4. Being struck beats eating at hunger 100, also when already eating.
  5. A near threat never beats a pressing need, unless the body is already fleeing it.
  6. A grudge alone never makes a body stand against a stronger foe while flight works (needs 86; the maximum is 40).
  7. The carry-on cap is below the struck minimum.
- *Start-up check:* the loader also runs when the catalog is installed, beside `_validate_engagement_hold` in `behavior_consumers.py`, when the record is present. Otherwise a broken value would be found only in the middle of the first tick.
- *Note:* a new family changes the catalog fingerprint, not the state hash. Update a fingerprint pin with that reason only. For one PR some values exist twice, here and in src; PR 2 deletes the src ones.
- *Verify:* loads; each check refuses a broken value; a missing record raises; installing a catalog with a broken value is refused. A test ties 155 and 160 to `hunger_pull` at hunger 95 and 100, because content cannot import the engine.

**Step 1.3 Record one: the held intent**
- *Files:* new `src/core/held_intent.py`; `src/core/state.py` (`TaskComponent`); `src/core/update_models/body.py` (`TaskUpdate`); `src/core/approach_memory.py` (`canonical_task`); `src/engine/patches.py` (`TaskPatch`); `src/engine/danger_reports.py` (`release_held_task`); `src/engine/checkpoint_fields.py`; `src/engine/access_audit/declarations.py`; `src/api/presenters/state_presenter.py`; `src/core/enums.py`.
- *Change:* types as in the seam list. A new slice adds a `HeldAction` member with its two properties, `permits_attack` and `rank`; the router and `choose` read those, never names. Rules: "Durable state" below. `TaskUpdate.is_noop` must count the clear; `merge` drops an empty `{}` payload today and must not drop the clear with it. `release_held_task` builds a new `TaskUpdate`, so it copies both fields over.
- *Also here, unused:* `ReasonCode.ACTION_NOT_THE_HELD_INTENT`. Why in PR 1: a refusal is saved in `navigation.last_failure_reason`, and `checkpoint_schema` does not see enum members, so a save holding a member that a revert of PR 2 removed would fail in `pickle.loads`. The same cost holds for every later `HeldAction` member: land it one PR before its first writer, or say in the PR body that the revert breaks saves.
- *Verify:* round trip with and without; an older save loads; canonical bytes unchanged when None; merge in both orders; a clear with no task change applies; each subject kind keeps its id type; the presenter shows a shaped view; a scan test: nothing in src sets either field (empty list in PR 1).

**Step 1.4 Record two: hits since first fleeing**
- *Files:* `src/core/fight.py` (`FightOpponent`, whose `to_dict` lists its fields and needs the line that leaves out 0), `src/engine/pipeline_phases/fight_record.py`, `src/engine/checkpoint_fields.py`.
- *Change:* `hits_since_fleeing: int = 0`, last, after #1275's `species`; its "must stay the LAST field" comment moves along. `FightRecordPatch.apply` sees the tick-start entity and passes `fled_from: bool` (held FLEE naming this opponent) into `_with_blow`, also in its append branch. A blow taken that took hp adds 1 if that is true or the count is already above 0. #1275's `_projected` passes False and stores no count.
- *Verify:* no held flight, no count; first counted hit; still counts after the flight ends; another opponent's blow does not; an opportunity hit does; round trip; bytes unchanged at 0.

**Step 1.5 Close PR 1**
- *Docs:* `docs/core/state.md` for both fields; a `mechanisms.yaml` entry marked not yet called. No Bible text.
- *Evidence:* CI green with **no pinned state hash edited**; a test that `src/core/decision_bids` is imported only by the settings loader; one review. No scenario: no behaviour changes.
- *Revert:* see "Durable state": saves written after PR 1 stop loading.

---

## PR 2: the switch-over

### The proposers, and what each replaces
| Proposer | Replaces, and deletes |
|---|---|
| **Flee / keep away** (keep away when nothing is engaged or closing) | panic flight with `_panic_holds` and `_panic_yields_to_need`; `safety_retreat_warranted` and `CAUTIOUS_SAFETY_PRESSURE`; `avoid_what_can_eat_me`; the under-15% retreat; the AVOID branches of `notice_unengaged_hostile`; the refusal half of `tactical_flight_guard` (its test, `felt_lethal_attacker` and not evasive, now sets the chance to get away to 0) |
| **Strike** | default target choice and attack on sight; the held target returned early during the project lock; `held_swing_update` as a decision; the blind repeat of ATTACK tasks |
| **Eat here** | `eat_carried_update`, `eat_at_corpse_in_place_update`, `meal_is_held_back`, `EAT_CARRIED_MIN_HUNGER`; under danger also the inn meal and `eat_at_hunger_corpse` |
| **Carry on** | not a new path: objective step, regroup, contract guard, rest in place, as today. Replaces KEEP_WALKING, WATCH_HOSTILE and need-first's place in the order (C7). It never returns ATTACK or SKILL, and never EAT while danger is above 0. While danger is above 0 it is not offered for a retreat project (that project's next step is the flee proposal, not a second bid), nor beside an eat-here bid for the meal the hunger project has arrived at (eating is that project's next step) |

### Every present path that can start, block or redirect one of the four actions
| Path | After PR 2 |
|---|---|
| `_suspend_project_for_threat` | kept; called only when flee wins, or strike wins against a body that is not the project's target; never for a retreat project |
| Cover, bracketing, guarding an ally, intercept, chokepoint, skills, pursuit | ways to carry out a won strike; cover also serves a flight from a ranged attacker. They read the winner and cannot choose |
| Kiting (steps away in RETREAT mode) | a way to carry out a won strike. The held intent stays STRIKE; tested |
| `await_quarry_update` (random wait or press on) | a way to carry out a won strike. Two calls today; the one in the deleted held-target block goes, one stays |
| `target_score` with group trust, duty and ally attackers | tie-break between equal strike weights only |
| Stalemate break | slice 4, only inside a won strike |
| Leash return, regroup, contract guard | slice 4. C8: with danger above 0 the comparison goes first and the leash is part of carry on; at 0 the leash stays ahead of a chosen fight and clears the held intent |
| Collapse at sleep debt 98 | hard law; clears the held intent |
| Legality guard (stunned, frozen) | hard law and no decision: it returns before the comparison and **keeps** the held intent |
| `rest_in_place_update` with `in_danger` | slice 3 (C12) |
| Inn meal: `building_arrival._hunger_arrival` | with danger above 0, eat here covers the served building in reach (subject PLACE), from hunger 20 (`HUNGER_NEED_FLOOR`, as today), and bids the hunger pull; the line of 40 does not apply. At 0 the project's meal stays as today |
| Hunger project at a carcass: `eat_at_hunger_corpse` (has no hunger line) | the same (subject CORPSE). A body arriving at hunger 20 to 39 eats at danger 0, as today; with danger above 0 eat here bids its hunger pull (about 20 to 40 there) and the comparison decides. Under hunger 20: as today at danger 0, no bid with danger above 0 (2.3) |
| `ActionRouter._posture_withholds` | deleted; step 2.4 |
| `ActionIntentAdapter` ATTACK_TARGET (adventure resolver) | carry on may not issue it: the body becomes the project's target for the strike proposer, else no step |
| `combat_engagement/resolver.py` | its intent is discarded today; a test pins that |
| `movement_target`, `move_ends_here`, `FLIGHT_REASONS` | step 2.4 (C6) |
| Opportunity attacks (`_resolve_opportunity_group`) | physical law. They take hp, so they count as "struck me" and as a counted hit if the victim held FLEE at tick start |
| `_held_by_felt_lethal_swing` | physical hold, stays; it reads faction hostiles only (limit) |
| Wakes, incl. `report_wants_brain`; `release_held_task` | choose none of the four |
| `opening_steps` HUNT, committed intentions, `route_live_record`, `resume_project` | may name a target; the swing goes through the strike proposer, and resuming an engagement through the victim test |

**Step 2.1 Read danger once**
- *Files:* `src/engine/decision/threat_reading.py`, `src/engine/observed_acts.py`, `src/ai/goals/present_threat.py`.
- *Change:* `read_danger(entity, state) -> DangerReading`: one list of threats, each with standing, bands (one `judge_power`) and what it did, plus the total. A threat is a perceived living body that is hostile by the catalog, or threatening, wary or predatory by relation, **or that struck me within the hold and is within reach whatever the relation** (C1). Near terms are per body (adjacent, coming for me, stronger and within 4 tiles); my own wound makes every threat in view near. Engaged: 21 ticks, within 4 tiles or its range; or a held flight from it still holds, below.
- *Flight hold* (#1093 8025134361): for a body named in a held FLEE, a recent closing step counts at any distance at which I perceive it (10 tiles); or it is within 4 tiles with a term about it. My own wound is not one. While the flight holds, that body has ENGAGED standing, so its danger is at least 180, at any distance and also after its last blow is older than 21 ticks. Only a held FLEE gives this, never KEEP_AWAY. `closed_the_distance` keeps 4 tiles for every other reader.
- *Verify:* plan input v2's three flight rows; wounded with an idle far enemy holds no flight; held FLEE, hunger 95, an equal pursuer closing, its last blow 22 ticks old, body unhurt: standing ENGAGED, danger 180 (closing alone: 150), the flight goes on against eating at 155; the same with KEEP_AWAY held: standing CLOSING, 150; two idle threats give at most 50; struck by a neutral body; several attackers as C14.

**Step 2.2 Strike candidates and the first strike**
- *Files:* new `src/engine/decision/strike_candidates.py`; `src/engine/legality.py`; `src/engine/hostility.py`.
- *Change:*
  - `may_start_on(me, other)`: false when the other could eat me, has landed no blow on me in this open record, and I cannot overcome it (a tie is "cannot"). Slice 2 adds the defender here; name it in a comment.
  - A candidate also needs the pair's permission: new public `LegalityServiceV2.pair_permitted`, the permission half of `verify_attack_legality`, which calls it. Then a swing, a held swing or a closer step.
  - `recently_fought` reads `engagement_hold_ticks()` (21) instead of 10, both ways (C2). Its other reader, `engagement_candidates.py`, moves with it. Direct callers of `attacked_me_recently` keep 10.
  - A chosen target is always a candidate, prey or not: objective DEFEAT_ENEMY, or a HUNGER project whose active step hunts `target_entity_id` (C15).
- *Verify:* plan input v2's five rows; the "weaker predator" row uses a pair with permission; without it, no candidate; permission at ticks 10, 20, 21 and 22, both ways.

**Step 2.3 One decision in the brain**
- *Files:* new `src/engine/decision/decide.py`, new `src/engine/decision/motive.py`; `tactical.py` (`evaluate_entity_intent`) and `tactical_*`; `tactical_hold.py`; `domain/cognition.py`; `src/world/motivation/pressure_resolver.py`.
- *Order after the change:* legality guard; collapse; with no danger and no chosen fight: leash, eat here if food is at hand and hunger is 40 or more, then carry on as today (a hunger project's meal on arrival included); otherwise the comparison, then the winner's way of doing it.
- *One place for the danger side:* a private `_answers(entity, state)` in `decide.py` works out everything about danger: the reading, escape (`retreat_destination` in `tactical_destinations.py`, which is pure), lethal free swing, caution, dread, hits, grudge, motive. It adds no head start: that is `choose`'s alone (1.1). `decide`, `flee_bid` and `beats_keeping_away` (and so `still_worth_engaging`) all call it, so the goal layer and the brain cannot differ.
- *The other bids come from the caller:* `tactical` hands `decide` a plain list of ready `Proposal`s (eat here, carry on). `decide` adds flee, keep away and strike, then calls `choose`. "Not offered" below means the caller leaves it out of the list.
- *Bids:* carry on = the current project's stored score (fresh through PR (d)), capped. A chosen engagement's motive = `engage_motive(entity)`, read live; it is `_engage_base` moved, and the goal scorer calls the same function. A hunt's motive = the stored hunger score, with the same cap (Q3). Carry on is not offered for a chosen fight. With danger above 0 it is also not offered for a retreat project: its stored score is a flee bid up to one goal pass old, and could reach 160 and beat a fresh strike of 150.
- *Eat here:* bids the hunger pull. The line of 40 is only for food at hand (pack, or a carcass beside it). A meal its hunger project has arrived at, at an inn or a carcass, needs only the floor of 20. The floor is tested on the bid before the bonus, so holding never keeps a meal going below hunger 20.
- *Hunger under 20 at the project's own meal:* at danger 0 nothing changes: a body at its carcass eats as today, and the inn step ends the project as today. With danger above 0, eat here makes no bid. Carry on is withheld only while eat here actually bids; but if carry on's step would be that same meal, it is not offered either (no EAT under danger), and the body does nothing until `intelligence.py` ends the hunger project (hunger < 20) at its next goal pass. That short wait is not the "no bid explains it" stop signal.
- *Counted hits:* `decide` passes the hits of living opponents in the open record only.
- *Who the defence strike answers* (2026-12-25, designer): engaged and closing threats only. A near foe that is the chosen target keeps its bid (danger share plus motive); any other near foe gets no strike.
- *One blow from death* (2026-12-25, designer): when the shares of the last hit from living perceived attackers that are engaged or closing, or from the strike's own target at any standing, are at least the body's hp, that strike's chance to win is that against a foe two bands stronger. No new number, setting or field; no time window.
- *Held swing:* a won strike with an unready body holds the swing whenever the target is in attack reach (`in_attack_reach`), not only when adjacent (Q2). The full legality check with the readiness bypass stays, as in `held_swing_update` today, so permission and line of sight still count; only the adjacency test changes. A target in reach but out of sight means a step, not a hold.
- *Exit:* every decision after the guard leaves through one function that sets or clears the held intent, including no danger and collapse. `since_tick` stays while action and subject stay. If the winner differs from the held task and issues none, the update carries an explicit idle task (sticky task law, `docs/engine/kernel.md`). Delete the two dead early returns in `execute_brain`.
- *Stale intents:* a reader ignores an intent whose subject is not perceived (a place, item or carcass: not there).
- *Caution:* safety becomes the average of need and drive; with only one, that one. Its only reader today is `tactical.py`; `_answers` takes over, through `src.engine.behavior_consumers.get_pressure_resolver()`. That is an engine module, so no contract row is needed; the new package never imports the resolver itself. Regional dread adds at most 0.1. The panic line 0.4 leaves the action path; `evaluate_emotional_state` stays for its other readers.
- *Verify:* no danger clears; a stunned body keeps its intent; an archer at range holds its swing and takes no step; the same archer with its target in reach but out of sight steps and does not hold; a retreat project stored at 160, no held intent, a closing equal foe, strike wins at 150: the body strikes; a dead opponent's counted hits do not lower the chance to get away; kiting keeps STRIKE; an elder at the top of the fatigue scale with an engaged attacker does not carry on; the engage goal and the brain read the same motive for the same body; carry on never returns ATTACK or SKILL, nor EAT under danger (property test over the table's scenes); an inn guest with an attacker beside it; cornered body, adjacent threat, strike possible: the brain strikes **and** the retreat goal scores 0; the five meal rows below, and hunger 19 at the project's own carcass: eats at danger 0, no eat-here bid and no EAT with danger above 0; the brain gives the same result on a `WorkerPacket` as on the state; a count of `judge_power` calls.
- *Meal rows* (paper; hunger project arrived, hunger 30, body unhurt, pull 30):

| Meal | Held intent | Hostile | Danger | Result |
|---|---|---|---|---|
| Carcass | none | weaker, near | 8 | eats |
| Carcass | none | equal, near | 38 | keeps away |
| Inn | none | weaker, near | 8 | eats |
| Inn | none | equal, near | 38 | keeps away |
| Either | EAT_HERE (bid 30 + 15 = 45) | equal, near | 38 | eats on |
| Either, the same body | EAT_HERE (45) | equal, closing | 150 | leaves |

**Step 2.4 Router and movement**
- *Files:* `domain/action_router.py`, `pipeline_phases/actions.py`, `candidate_selector.py`.
- *Change:* delete `_posture_withholds`. Refuse an ATTACK or SKILL only if a held intent exists and it does not permit attack on that target, with reason `ACTION_NOT_THE_HELD_INTENT` (added in PR 1), listed in `_UNRECOVERABLE_ANY_ACTION_REASONS`. No held intent passes: certification scenarios and old saves stage bare ATTACK tasks (C17). The old reason stays in the enum, since saves can name it. `combat_engagement/phase.py` still records posture. A walk that won a comparison carries reason `CARRY_ON_DECIDED`; `movement_target` and `move_ends_here` let it pass an engaged hostile (C6), but only the hostiles weighed in that decision: their ids are in the task payload beside the reason. An engaged hostile that is not among them ends the move, as today. The free swing still happens.
- *Verify:* posture no longer withholds; a stale repeat is refused; no held intent passes; a decided walk leaves an engaged hostile and takes the free swing; beside an engaged hostile it did not weigh, it ends.

**Step 2.5 Goal layer**
- *Files:* `src/ai/goals/{scorers,scorers_support,present_threat,live_record_route}.py`; `entity_target_objective.py`, `project_switch_rules.py`, `intelligence.py`; `work_wake.py`.
- *Layering:* `src/systems` keeps its route through `src.ai.goals.present_threat`. No new engine import there, no ignore row.
- *Engage:* the nearest hostile that passes `beats_keeping_away`, else 0. The project ends when its target stops passing. No engage project starts or resumes against a body with a landed blow on me in the open record; that covers the resume and live-record paths. In `_seen_or_reported`, a reported source now in view must pass the same test, else a guard walks up, backs off and walks up again.
- *Retreat:* the winning flee bid as `choose` returns it (so with the head start, added there once) when flee beats strike, else 0. The goal layer never compares or adds by itself: `flee_bid` and `beats_keeping_away` run `choose`. Unit row: a held flight's bid is the same number in the goal layer and in the brain. `present_threat_to` becomes `danger_to(entity, state) > 0` for the scorer, `retreat_outcome`, `retreat_window_update` and `escalated_need_takes_switch`, so a retreat ends on the test it began on (C9, divergence 2.156).
- *Shifts (C10):* `held_work_is_threatened` means an engaged or closing threat, for all four readers. A carry-on result leaves a held act task untouched.
- *Verify:* engage rows; both ends of the retreat; a victim gains no motive by any of the four routes; shift readers.
- *From the uncalled parts:* the engage goal must drop a chosen target the law forbids (`pair_permitted` false) at its next pass. Until then `carry_on_proposal` withholds the project and no strike is offered, so nothing is bid at danger 0.

- *Two strikes (designer, 2026-12-25):* `flee_bid` and `beats_keeping_away` must run `choose` over the same two strike proposals `decide` builds (the defence strike and the chosen target's own), or the goal layer and the brain differ. See `rpg-designer-scored-brain-two-enemies-answer.md` beside this plan.

- *Amendment 6a (rpg-planner, 2026-12-25, after the step-3 trace):* on a body's ordinary 10-tick turn, if it perceives a living body it may start a fight with (the existing pair and start tests) and has no live fight or flight project, the pass weighs its goals that same tick. Read only on that due tick, for bodies no other tier took. No stored field. Seam: `weighs_now(entity, tick)` in `work_queue.py`, read by `build()` and by `eval_intents`.
- *Ruling 2526 (rpg-planner, 2026-12-25):* (1) a fight does not end because the other side hits back: the victim test covers only a start or a resume and is skipped for the chosen target in both scorer paths; the project ends when its target stops passing `beats_keeping_away`. (2) Replaces 6b and "on the ordinary turn" in 6a: `sights_a_fight` fires on the tick before the body's ordinary brain turn, at the scheduler's cadence, so the pass writes the project and the brain reads it on its own turn. No stored field, no wake.
- *Amendment F3 (same ruling):* with no way out, the strike takes the danger only for an ENGAGED threat in reach; for any other it does not and the body carries on. Rows: an engaged one in reach is fought; an idle one two bands stronger at 3 tiles is not approached.

**Step 2.6 Wakes**
- *Files:* `scheduler.py`, `candidate_selector.py`, `interruption.py`, `interruption_settings.yaml` (header comment only).
- *Change:*
  1. An ATTACK or SKILL whose payload holds an `outcome`, hit or miss, is brain work, **except** outcome FAILURE with reason `INSUFFICIENT_READINESS`, which is a swing still held. Read from the task, so both dispatchers agree.
  2. `KEEP_DISTANCE` legs join `flight_leg_done`.
  3. The hit stimulus (`last_hit_tick == tick - 1`) wakes any body once, whether it acts, moves or idles, except one holding STRIKE on one of `last_hit_attackers`.
  4. A swing whose task the actions phase ended (target dead, out of range, refused by the router) leaves an idle body that waits for its turn, as today, unless it is hit.
  5. A held `CARRY_ON_DECIDED` move is brain work on the body's ordinary turn (`(tick + id) % 10`, a wake on that cadence like the need wake; between turns it keeps walking). Without this a held move runs no brain, while today's carry-on walk (`_walk_to`: a target and no task) decides every 10 ticks.
- *Verify:* a held swing is not woken until it lands; one decision per swing; a ready blow is not delayed by one or two attackers; a shift advances beside an idle hostile; **a carry-on walk with an enemy that starts closing is decided on its ordinary turn** (a decided walk of 15 tiles, a stronger foe starts closing at tick 3: the body flees by its next ordinary turn, and it steps on the ticks between).

- *Amendment 6b (rpg-planner, 2026-12-25):* a decision just made is acted on the next tick: a body with no held work whose pass changed its current project last tick is brain work now. Use an existing tick on the project; if none tells it, ask before adding one. General for all goals.
- *Amendment, item 1 (same ruling):* a body that holds STRIKE, has no work left (empty task), with the subject alive and perceived, is brain work that tick (covers a swing that ended out of range). This narrows item 4: only "target dead" and "refused by the router" still wait. Row: the hunger-85 scene lands a blow, or a trace shows why the prey honestly gets away.

**Step 2.7 Trace**
- *Files:* `tactical_reflex.py`, `core/reflex_id.py`, `docs/observability/goal_choice_trace_contract.md`.
- *Change:* one record per comparison: threats with standing and bands, every proposal with its terms, head start and bid, and the winner. Same flag (`OBS_REFLEX_TRACE`), off by default. Retired reflex ids leave the enum and its maps.

**Step 2.8 Delete, then scan**
- *Change:* delete the constants now in data and the dead helpers. Remove rows from `tuning_literal_allowlist.yaml` and `faction_verdict_sites.yaml` where a site is gone. The literal **baseline is frozen by its sha**: leave it alone. `pair_permitted` moves an existing verdict site; that row's new symbol is rpg-planner's ruling. Never add a row without it.
- *Verify:* a new architecture test lists the only places that may build an ATTACK, SKILL, EAT or flight task on the decision path, and the one that may set the held intent.

### The one kernel scenario and its control
`tests/mechanic_scenarios/test_a_chased_guard_turns_at_bay_through_kernel.py`, default flags, staged like `test_hungry_wolf_meets_a_wounded_person.py`.
- **Scene:** `frontier_guard_base` at 55 of 120 hp; `wolf_predator_base`, hunger 40 to 95; 3 tiles apart, open ground, nothing else. At 4 counted hits the guard holds STRIKE (paper: 156 against 200).
- **Control, one difference, the wolf's strength:** max hp 185 or more (true power at least 32), bite still 6; the guard's kind belief about wolves is "high", so belief and true band agree. At 4 counted hits it still holds FLEE (215 against 142).
- **Asserted:** counted hits from the fight record, held action, no idle tick between legs, both bids in the trace at each decision with an answer. **Not asserted:** who wins.
- **Check first:** compiled bravery 0.55, safety 0.75, atk, def; the wolf still hunts after 4 bites; no wound effect moves the guard's band. If the wolf cannot catch it, narrow the arena; never change the numbers.
- **PR body, once:** the scene on the parent commit.

### Tests to add, change and release
- **Add:** the unit tests under each step, under `tests/unit/engine/decision/`. New src files move the counts in `test_mechanism_registry_completeness_check.py`.
- **Expected to change, because the rule they pin is replaced** (found by name search, not run):
  - flight and safety: `test_safety_retreat_needs_present_threat`, `test_pressure_perception_consumers`, `test_born_body_decides_on_its_first_tick`, `test_held_panic_falls_through`, `test_panic_flight_needs_a_present_threat`, `test_low_hp_retreat_gate`, `test_flight_weighs_free_swing` (unit and kernel), `test_starving_hit_left_behind_does_not_hold_a_panic`, `test_regional_dread_appraisal`;
  - noticing: `test_notice_unengaged_hostile`, `test_notice_suppressed_goal_stands`, `test_held_move_mode_overwrite`, `test_hold_wait_takes_no_step`, `test_hold_mode_reset`, `test_conflict04_movement_layer`, `test_decision32_notice_and_decide`;
  - posture: `test_action_routing_withheld_action`, `test_combat_judgement_withdrawal`, `test_action_pacing_readiness_gate`;
  - need order and meals: `test_surv07_precedence_grid`, `test_surv07_hunt_project_grid`, `test_eat_carried_before_travel`, `test_a_starving_body_eats_with_an_idle_enemy_in_sight`;
  - goals: `test_retreat_escalates_on_the_need_scale`, `test_retreat_ends_with_its_threat`, `test_retreat_clear_window`, `test_threat_resolved_lock_release`, `test_goal_hysteresis`, `test_expanded_goals`;
  - trace: `test_reflex_trace_sites`, `test_reflex_trace`, `test_reflex_trace_kernel`.
- Keep each test's meaning and restate it as bids. A red test outside this list is a finding for rpg-planner, not an edit. rpg-planner rules on each moved hash pin.
- **Watch:** `test_town_answers_an_attack.py`. Its guards may now keep away from a stronger orc. If red, it goes to rpg-designer; do not edit it.
- **Strict xfails to remove:** FLIGHT_HOLDS cases `goblin-43`, `goblin-49`, `small_plant_eater-43`, `-44`, `-45` in `test_decided_flight_holds_and_resolved_goals_do_not_pull.py`, less any PR (c) removed. Expected, not shown. `small_plant_eater-45` also has a gap at tick 42 with no named cause: trace it first. Other reds there belong to other tickets.
- **Slow tests** in the touched domains run too; the PR body lists them.

### Docs, in PR 2
- `docs/mechanics/04_strategic_cognition.md`: "Reflex paths (limits)", the escalation text, section 2, the limits below, and the sentence in section 1 "A decided flight does not yet hold (...)" that #1276 wrote. `02_combat_laws.md` section 7: the router's test, permission for 21 ticks.
- `docs/engine/contracts/tactical_contract.md` sections 2 to 5; `docs/engine/kernel.md`: a swing now ends in a decision.
- `docs/world_rules/knowledge-agency/agency-decision.md`: AGENCY-07 evidence lines only, including "NOT YET SUPPORTED" on the flight-hold amendment, which #1276 now points at this slice; the rule text is the owner's.
- `registries/mechanisms.yaml`; settings-file header comments that name replaced readers; the ticket's flag, baseline and durable-state text; `cognition_milestone_design.md` section 3 with rpg-designer's wording.
- **Not** `intentional_divergences.md` or the parity ledger: milestone.

**Limits to write in ch04**
1. Until slice 2, guards answer reports of equals and weaker foes but keep away from orcs. A guard (bravery 0.55, safety 0.75) fails the engage test one band up; it would need about 0.93.
2. `ProjectKind` projects bid their creation score. Goal scores can be older than one pass when a pass returns before scoring.
3. A first strike on a weaker wild predator that does not hunt me stays illegal, though CONFLICT-03 and AGENCY-07 allow it.
4. A body that chooses to rest in place near a threat stands still without resting (C12).
5. A hunger project's bid still jumps at hunger 95 when a threat acts (C13).
6. With two attackers taking turns, only the last hit's attackers count as having struck (C14).
7. An attacker never seen or heard is known for 10 ticks after its blow, though danger lasts 21. On paper, prey struck every 20 ticks runs for 10 and goes back to its business for 10. Defect ticket: `TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS`.
8. The movement hold before a lethal free swing reads faction hostiles only.

**PR body lines:** limits 1, 2 and 6; permission and `engagement_candidates` go from 10 to 21 ticks; the catalog fingerprint and state hashes move; the parent-commit scene; the slow tests run; deaths by killer and how often fights start may move either way (disclosed, not gated); cost and revert as here.

### Cost and revert
- **Cost, by reading only:** no danger and no chosen fight, no comparison. Else at most 4 proposals and one `judge_power` per threat; no scorer call. The goal pass reads danger once and weighs engage candidates nearest first until one passes. More brain turns come from the wakes: about one per swing and one per struck body per hit. No performance run.
- **Revert:** `git revert` of PR 2 alone. Saves still load, because PR 1's fields and its enum member stay. A held intent then has no reader except the counter (an old FLEE goes on counting that body's blows) and is never cleared, so the **hash stays moved**.

---

## Durable state
| | Held intent | Hits since first fleeing | Project score (PR d) |
|---|---|---|---|
| Where | `TaskComponent.held_intent`, last, after `approach` | `FightOpponent.hits_since_fleeing`, last, after `species` | `ProjectState.score`, exists |
| Owner | the brain, through `TaskUpdate.held_intent_set` | the fight-record patch only | the goal pass, through `project_scores_set` |
| Cleared by | the brain, through `held_intent_clear`: every decision that is not one of the four actions. A set None means unchanged | the record closing (40 quiet ticks, death) | never; ends with the project |
| Merge | later wins; a set cancels an earlier clear and the reverse | none needed; blows are folded in order | later wins per id; applied after records, live projects only |
| Lifecycle | outlives its task; ignored when its subject is not perceived; no expiry; inert on a dead body | one fight | the last scored value stands |
| Hash | left out when None (`canonical_task`) | left out when 0 | always in; moves |
| Checkpoint | `FieldRule` filling None | `FieldRule` filling 0 | no change |
| Other writers of the same record | arrival and move-end updates, router outcome, wakes, lodging: none sets the field, and those that use `replace(task, ...)` keep it; `release_held_task` must copy it | `_projected`: must not store it | every writer of a whole project record; hence the narrow field |

**Reverting PR 1 breaks saves.** `checkpoint_schema` refuses a save whose class has lost a field or is gone, even when every value is None or 0. So every save written after PR 1 is refused once PR 1 is reverted. Revert PR 2 first; revert PR 1 only if those saves may be thrown away. Its PR body says so.

## Seam list
Everything added that is used outside its own module. Contracts: `layers` in `codebase/structure/importlinter.toml` (a higher layer may import a lower one), `c01_core_not_domains`, `c05_systems_not_engine_pinned` with its pin in `test_phase18_import_boundaries.py`. **No ignore row and no new pin.**

| PR | Name and signature | Home | Callers | Allowed by |
|---|---|---|---|---|
| a | rest-here helper (named in its ticket) | `core/strategic.py` | engine, ai, systems | layers: foundation |
| b | `read_threats(entity, hostiles, state) -> ThreatReading` | `engine/decision/threat_reading.py` | `tactical`, `tactical_rest`, `work_wake`; `ai.goals.present_threat` | same layer; ai -> engine |
| c | `MovementCandidateSelector.flight_leg_done(entity, tick) -> bool` | `engine/candidate_selector.py` | `scheduler`, `domain/cognition` | same layer |
| d | `live_current_score(entity, live_scores) -> Optional[tuple[str, float]]` | `core/strategic.py` | `intelligence` | systems -> core |
| d | `StrategicUpdate.project_scores_set: Dict[str, float]` | `core/update_models/strategic.py` | written by `intelligence`, applied by `engine/patches` | -> core |
| 1 | `BidRules`; `broken_checks(rules) -> tuple[str, ...]` | `core/decision_bids.py` | `content.decision_settings` | content -> core |
| 1 | `ThreatStanding`; `ThreatInput(body_id, standing, band_gap)`; `danger(threats, hurt_share, rules) -> float` | same | `engine/decision` | engine -> core |
| 1 | `answer_bids(danger, body: BodyInputs, strike: Optional[StrikeInputs], rules) -> AnswerBids` | same | `engine/decision` | same |
| 1 | `motive_for_engaging(bravery, stamina_share, rules) -> float`; `carry_on_bid(kind, score, rules) -> float` | same | `engine/decision` | same |
| 1 | `score_scale_max(kind) -> float`; PR 2 makes `intelligence` use it and keeps its two constant names (one is pinned at 2.9 by a test) | same | `intelligence` (PR 2) | systems -> core |
| 1 | `Proposal(action, subject, bid, terms)`; `choose(proposals, held, rules) -> Choice` | same | `engine/decision`, `tactical_reflex` (trace) | same |
| 1 | `decision_settings(catalog=None) -> BidRules` | `content/decision_settings.py` | `engine/behavior_consumers` (start-up check); `engine/decision`; tests | engine -> content |
| 1 | `HeldAction` (FLEE, KEEP_AWAY, STRIKE, EAT_HERE; `permits_attack`, `rank`); `SubjectKind` (BODY, PLACE, CORPSE: int ids; ITEM: str ids); `IntentSubject(kind, ids)` with sorted ids; `HeldIntent(action, subject, since_tick)` | `core/held_intent.py` | `core/state`, `core/update_models`, `core/decision_bids`, `engine`, `api` presenter | -> core |
| 1 | `TaskComponent.held_intent`; `TaskUpdate.held_intent_set`, `held_intent_clear: bool` | core | `TaskPatch`, `release_held_task`; from PR 2 `decide`, router | engine -> core |
| 1 | `FightOpponent.hits_since_fleeing: int` | `core/fight.py` | `fight_record` (writer), `decide` | engine -> core |
| 1 | `ReasonCode.ACTION_NOT_THE_HELD_INTENT` (unused in PR 1) | `core/enums.py` | router, actions phase (PR 2) | -> core |
| 1 | data family `decision_settings` | `data/content/strategy/` | its loader | - |
| 2 | `read_danger(entity, state) -> DangerReading` | `engine/decision/threat_reading.py` | `decide`, `tactical`, `work_wake`, `ai.goals.present_threat` | same layer; ai -> engine |
| 2 | `danger_to(entity, state) -> float` (replaces `present_threat_to`) | `ai/goals/present_threat.py` | scorers; `entity_target_objective`, `project_switch_rules` | systems -> ai, same tier, as today |
| 2 | `may_start_on(me, other, state) -> bool`; `chosen_target(entity) -> Optional[int]` | `engine/decision/strike_candidates.py` | `decide`; slice 2 | same layer |
| 2 | `beats_keeping_away(entity, other, state, reading) -> bool`; `flee_bid(entity, state, reading) -> float` (0 when strike wins) | `engine/decision/decide.py` | `ai/goals/scorers`, `live_record_route`, `present_threat` | ai -> engine |
| 2 | `still_worth_engaging(entity, target, state) -> bool` (start or resume: the victim test, skipped for the chosen target, then the test below) | `ai/goals/present_threat.py` | `ai/goals/scorers` | same layer |
| 2 | `still_beats_keeping_away(entity, target, state) -> bool` (the ending test: `beats_keeping_away` on `read_danger(entity, state)`, no victim test) | `ai/goals/present_threat.py` | `entity_target_objective` | systems -> ai |
| 2 | `engage_motive(entity) -> float` | `engine/decision/motive.py` | `decide`, `ai/goals/scorers` | same layer; ai -> engine |
| 2 | `decide(entity, state, reading, others: Sequence[Proposal]) -> Decision` (winner, target, trace terms); `with_held_intent(entity, update, decision, tick) -> EntityUpdate` | `engine/decision/decide.py` | `tactical` only | same layer |
| 2 | `LegalityServiceV2.pair_permitted(attacker, target, state) -> bool` | `engine/legality.py` | `strike_candidates`, `verify_attack_legality` | same layer |
| 2 | payload reason `CARRY_ON_DECIDED`, with the ids of the weighed hostiles | `candidate_selector` | `tactical` (writer), `scheduler` | same layer |

`others` are the caller's ready proposals (eat here, carry on), already left out where 2.3 says "not offered". No meal, project or escape field is in the signature: slice 3 adds a proposer and an enum member, not a field. `_answers` is private to `decide.py`. `decide` returns a choice, never an update; `tactical` carries it out.

## Changes since v1
| Source | Finding or condition | Handled in |
|---|---|---|
| Design-fit | No seam list | Seam list |
| Design-fit 1 | Content may not import the engine | Arithmetic and checks in `core/decision_bids.py` (1.1, 1.2) |
| Design-fit 2 | Systems may not import the engine | `danger_to`, `still_worth_engaging` in `ai.goals.present_threat` (2.5) |
| Design-fit 3 | Skipping the tile still walks to town | Ticket (a), scope 2 to 4 |
| Design-fit 4 | Five missed paths: inn, carcass, quarry wait, opportunity attack, kiting | Path table, 1.4, 2.3 |
| Design-fit 5 | Revert text of PR 1 was wrong | Durable state |
| Design-fit 6 | Carcass subject, id types, no name tests | 1.3; seam list |
| Design-fit 7 | Stale intent after a revert | 2.3 "Stale intents"; Cost and revert |
| Design-fit 8 | Not every exit clears | Guard keeps the intent, listed; the two `execute_brain` returns are deleted (2.3) |
| Design-fit 9 | `is_noop` and `{}` | 1.3 |
| Design-fit, C3 | The port | Dropped. PR (d) persists the score |
| Design-fit, cut | Three pieces are correct alone | (a), (b), (c); the flight hold stays in PR 2 |
| Designer C1 | Struck me = threat | 2.1 |
| Designer C2 | Change `recently_fought` only; limits line | 2.2; ch04 limit 3 |
| Designer C4, four conditions | Source; before this fight; engaged or closing only; loader check | 1.1; check 6 |
| Designer C5, C7, C8, C12, C13, C14 | Accepted | Check 1; proposer table; path table; ch04 limits 4 to 6 |
| Designer C11 | Own PR | (a) |
| Designer, guards | Gap until slice 2 | ch04 limit 1; PR body; the town test under "Watch" |
| C3 v2, 1 | Cap 160 | 1.1, 1.2, check 7 |
| C3 v2, 2 | One shared engage motive, read live | 2.3 (`engage_motive`); also settles C16 |
| C3 v2, 3 | Narrow write, live projects, only on change, every return | (d) |
| C3 v2, tests and PR text | Ended project; elder; same motive | (d) AC1; 2.3; (d) PR body |
| v1 C6, C9, C10, C15, C17, C18 | No objection received | 2.4; 2.5; 2.5; 2.2; 2.4; (c) |
| v1 C19 | HEALTHY-BODY-RUNS ticket asks for runs | Q5 |
| New here | "What the inputs got wrong" 2 to 6 | 2.6; 2.3; 2.2; 2.5; 2.3 |
| Design-fit 2nd round, 1 | Reverting PR 2 could make saves unloadable | 1.3 (enum member in PR 1); Cost and revert |
| 2nd round, 2 | Goal layer and brain could differ | 2.3 (`_answers`); cornered test |
| 2nd round, 3 | The meal was in `decide`'s input | 2.3; seam list |
| 2nd round, 4 | A decided walk would stop thinking | 2.4; 2.6 item 5 |
| 2nd round, 5 to 8 | Start-up check; `choose` by properties; leash return; stale evidence | 1.2; 1.1; (c); Evidence and Overlap |
| Designer, by message | Held meal; hunger under 20 | 2.3; five meal rows |

## Overlap with open work
- **#1276**, merged. What it changed for this plan (inspected on main):
  - `gives_direction` in `core/strategic.py`: a RESOLVED or FAILED objective gives no step in `pursue_objective`, so carry on has no walk for it. A body lodged for its fatigue project still gets its rest step.
  - The fast path's town walk now skips every lodged body and a finished objective; the slow path's skips every lodged body.
  - `lodging.py` is a new writer of whole project records (`_leaving_rest_projects`). (d)'s narrow score field is applied after records, so nothing changes there.
  - The xfail file is on main with the same five FLIGHT_HOLDS cases.
- **#1289**, before (b) and PR 2: `CombatEngageScorer` (real engagement), `faction_relationships.yaml`, ch04, the wolf scenario our staging copies.
- **#1275**, before PR 1: `fight.py`, `fight_record.py`, `checkpoint_fields.py`, `patches.py`, `declarations.py`, `state_presenter.py`, `mechanisms.yaml`.
- **R3c**, before (d) and PR 2: `intelligence.py`, scorers, ch04.
- **Dormant-code cut tickets** stay out; `process_project_outcome` goes there.

## Scope Guards
Not in slice 1: the defender's duty and company terms; exempting guards or raising their numbers; resting beside a threat, night search, light sleepers, one interruption rule; leash, regroup, contract guard and stalemate as proposals; pricing a road past a hunter; `TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES`; any change to `judge_power`, perception, damage or readiness; any flag; full-world runs; hash-moving cuts of dormant code.

## Dependency Map
1.1 -> 1.2 -> 1.5; 1.3 -> 1.4. PR 1 -> 2.1 -> 2.2 -> 2.3; 2.4, 2.5 and 2.6 need 2.3; then 2.7, 2.8. PR 2's steps are commits on one branch and never merge apart.

## Acceptance Criteria Map
| Ticket criterion | Step | Test |
|---|---|---|
| Owner-approved design topic | done (#1093 8026826158) | - |
| No path bypasses the brain | slice 4; here 0 for the four actions | 2.8 scan |
| Hungry in extreme danger flees; starving at low danger eats | 1.1, 2.3 | arithmetic and brain-level rows (Q5: the ticket says kernel scenes) |
| Wounded starving worker eats beside an idle hostile; same with high safety pressure | 2.1, 2.3 | unit rows (Q5) |
| Starving in the dark; two night cases | slice 3 | - |
| One interruption rule for all wakes | slice 3; (c) and 2.6 are a first part | wake tests |
| Two near-equal urgencies do not flip | 1.1 | arithmetic |
| Hunger rows and B7 against the A2 baseline | dropped by #1093 8024911069 (Q5) | - |
| The two "decided flight holds" tickets | 2.1, 2.6; close with PR 2 | the five xfails |
| Plan input v2: first strike, scene, no walk back | 2.2; scenario; (a), 2.1 | as listed there |

## Open questions
| # | Question | Answer (Q5: proposed) | Owner |
|---|---|---|---|
| Q1 | Under danger, does the inn meal become "eat here", with the line of 40 for every meal? | **ANSWERED:** yes to "eat here", no to the line of 40 for every meal. 40 is for food at hand; a meal the hunger project has arrived at keeps the floor of 20, and carry on is not offered beside it (2.3) | rpg-designer |
| Q2 | May an unready body hold its swing anywhere in attack reach, not only when adjacent? | **ANSWERED:** yes, with the full legality check and the readiness bypass; in reach but out of sight means a step (2.3) | rpg-designer |
| Q3 | Does the cap of 160 also apply to a hunt's motive? | **ANSWERED:** yes. The hunger pull ends at 160, so it changes nothing today; it guards against later modifiers | rpg-designer |
| Q4 | Accept that an unseen attacker is forgotten after 10 ticks while danger lasts 21? | **ANSWERED:** accepted as ch04 limit 7, which cites `TCK-20261224-A-BODY-HIT-BY-AN-UNSEEN-ATTACKER-FORGETS-IT-BETWEEN-BLOWS` (slice 3) | rpg-designer |
| Q5 | Two tickets ask for evidence the owner has since dropped: this one (kernel scenes, hunger rows, B7) and `TCK-20261223-A-HEALTHY-BODY-RUNS-...` (three-world counts) | Amend both: unit rows plus the one scenario; the second closes with PR 2 on the row "orc beside the shopkeeper it attacked" | rpg-planner |
| Q6 | Does a finished (RESOLVED or FAILED) objective still count in `chosen_target` or in carry on's bid? | **RULED: no.** #1276's rule holds here too: a finished objective gives no direction. `chosen_target` returns None for it, and carry on makes no bid from it. Unit row in PR 2: a hunt whose objective is finished, an equal foe near: no carry-on bid, no engaged-by-choice standing. The other readers named in the ch04 limit stay as they are | rpg-planner |
| Q7 | `tactical` needs the danger to build its proposals and `_answers` reads it again: twice? | **RULED: once.** The caller calls `read_danger` once and passes that `DangerReading` to `decide`; `_answers(entity, state, reading)` works out everything else from it. `flee_bid` and `beats_keeping_away` take the same argument. The reading always comes from `read_danger(entity, state)` for the same entity and state; no caller builds or filters one. Where this differs from a signature in 2.3 or the seam list, this row wins. Test: one `judge_power` per threat in the reading and the decision; classification may judge an eater/prey pair again | rpg-planner |

No question for the project owner. Q1 to Q7 are answered; nothing blocks (a) to (d) or PR 1.

## Anti-Drift Notes
- One danger reading, one comparison. If a scorer needs a danger number, call them.
- A "way to carry out" that returns another action is a bypass.
- Never tune the numbers to pass the scenario; a number that fails goes back to rpg-designer.
- No branch on role, kind or name.
- Stop and report if a body stands beside an attacker with no bid that explains it, or changes action more than once in 10 ticks under an unchanged threat. The short wait at hunger under 20 (2.3) is not such a case.

## Deviations (PR 2, the uncalled parts)

- `read_danger` is in `engine/decision/danger_reading.py`, not `threat_reading.py`: the two threat lists it reads come from modules that import `threat_reading`, and a deferred import needs a new code-health row.
- `pair_permitted` is in `strike_candidates.py` and reads the reason code of `verify_attack_legality`; `legality.py` is unchanged, so its pinned verdict row stays.
- Caution reads a new `MotivationPressureResolver.caution_safety` (the average); `resolve_pressures` keeps the larger value for `tactical.py`.
- Q7: the reading judges each threat once. For a pair where one body can eat the other, `relation` -> `appraise` still judges inside classification.
- `with_held_intent` writes the held intent only, with no idle task, and staleness is checked for body subjects only.
- `carry_on_proposal` is in `decide.py`, for the caller to build its bid with.
- Hits are counted only from perceived, living opponents (the plan says living).
- The flight hold is in `danger_reading.py`; `closed_the_distance` takes a `within` distance for it. Plan input v2 is not in the repo, so its three flight rows are written from step 2.1's text: a step beyond `THREAT_RANGE`, a term within it, and neither.

## Deviations (PR 2, step 2.3)

- `decide` takes a `tie_break` callable (the pass's `target_score`), read after the strike weight and the held body. `target_score` no longer judges power or favours the previous task target: the strike weight and the held intent do that, so power is still judged once per threat.
- `with_held_intent` is now `with_intent(entity, update, action, subject, tick)`: the pass also sets or clears the intent on exits that have no `Decision`. It is still the one writer.
- One exit helper in `tactical.py` (`_leave`): an update with no task ends a held task of one of the four actions (a swing, a meal, a move at or away from a body, so a group move carrying `target_id` too) with an explicit idle task.
- The arrived meal at a building is read through `building_arrival_update` (kept only when it returns `EAT`), so no second copy of its conditions or new place lookup.
- Flight takes cover only from a ranged attacker and only for `FLEE_THREAT`, with no role condition.
- `evaluate_entity_intent` keeps its `region_trauma` parameter, which it no longer reads.
- `reflex_gate_of_reason`, `ReflexGate` and the unused reflex ids stay for step 2.7.
- Three tuning-literal rows and the `_prey_in_sight` faction row are removed with their sites; one true-map row follows its read to `tactical_rest._carcass_beside`.
- Not done in this step: tests of the deleted notice, panic, need-order and meal paths are not all restated; the five meal rows and several 2.3 verify rows have no test yet (see the ticket's Test Summary).

## Deviations (PR 2, two enemies)

`rpg-designer-scored-brain-two-enemies-answer.md` (beside this file, sha256 1214f90b9b7d) wins over v2.2 where they differ. A strike answers only the danger of the kind of threat it is aimed at.

- The defence strike is one body: highest standing present (engaged, closing), and with neither present a near body only if it is the chosen target (no attack on sight, 2026-12-25), else no defence strike; then in reach now (`in_swing_reach`, the held swing's own test), the chosen target, strike weight, held STRIKE, `tie_break`, distance, id. The strike bid no longer picks the body.
- A chosen target that is another body is a second STRIKE proposal: motive x min(1, chance to win), no share of the danger, no grudge. No new setting and no change in `core/decision_bids.py` (it is answered at danger 0 with grudge 0).
- `Decision.target` is now read off the winning proposal (None unless a strike won). `Decision.answers` is the two answers to danger, so its `strike` is None with no defence strike.
- "Highest standing present" is read over the whole danger reading, candidates or not.
- Divergence 2.149 is kept; its text changes to this form and its 10-tick window becomes the engagement hold (21). `target_score` still reads 10 ticks, as a tie-break only. A group member hit by an equal enemy leaves more often than under v2.2 until companions count (slice 2): disclose it.
- The Mechanics Bible and divergence text go in PR 2's docs step, not in this commit.

## Deviations (PR 2, step 2.4)

- Item 5 of step 2.6 (a held `CARRY_ON_DECIDED` move is brain work on the body's ordinary turn) is done here: without it the new held move would run no brain. The rest of 2.6 is not.
- Only the plain objective walk (a target and no work) becomes `CARRY_ON_DECIDED`. Regroup, the contract guard and the leash keep their own reasons. A lodger, and a body holding an action other than a swing or a meal, keep today's update.
- The weighed ids are every threat of that decision's reading, in the payload as `weighed_ids`.
- `test_conflict04_movement_layer.py`'s step predicate now passes the weighed hostiles (C6).
- Not restated: `test_a_council_town_refuses_an_orc_and_pays_its_own_through_kernel.py` pins that a posture stops a timid worker's blow. It is not in the plan's list.
- Docs that still name `ACTION_WITHHELD_BY_POSTURE` or the posture gate (`docs/engine/kernel.md`, `registries/mechanisms.yaml`) are left to the docs step.

## Deviations (PR 2, step 2.5)

- `weighs_now(entity, tick)` keeps the state-free shape of the other branch (there: a new danger report or a woken sleeper), so amendment 6a, which must perceive, is a second test beside it: `present_threat.sights_a_fight(entity, state)`, asked by `_enqueue_late_urgent` and by `eval_intents`. A live hunt (a chosen target) also counts as a fight project.
- `present_threat_to` keeps its name and is now `danger_to > 0`, so its four readers and the measurement kits need no change.
- `beats_keeping_away` is true only when the winner is the strike on that body. A strike on another body (the defence strike) does not count.
- The ending test is `still_beats_keeping_away`, with no victim test (ruling 2526): a blow from the chosen target does not end the fight, the comparison does.
- `sights_a_fight` fires on the tick before the brain turn and takes the tick's `current_policy_set` for the scheduler's cadence; with no policy set (a direct caller) it uses `NEED_WAKE_CADENCE`. A body holding a move has no ordinary brain turn, so it reads the project on its next wake.
- `intelligence.py` has no resume gate (it is at its line limits): an engagement resumed by the detour path is ended by the next pass's ending test. `live_record_route.py` needs no change: its target comes from the scorer, which already applied the test.
- F3 is applied whenever the chance to get away is 0 (no way out, a lethal free swing, or five counted hits), in `decide._answers`.
- A carry-on result leaves a running shift or a gathering as it is (`tactical._holds_act_task`).
- `retreat_pull`, `_engage_base` and the retreat goal's emotion appraisal are left for step 2.8.

## Deviations (PR 2, step 2.6)

- Item 2 is not done: `MovementCandidateSelector.flight_leg_done` (pre-core PR (c), branch `rpg-flight-leg-redecides`) is not on this branch. `KEEP_DISTANCE` legs still end as an idle task that waits for its turn. It needs PR (c) merged in first.
- Amendment 6b as written is replaced by ruling 2526 (the sighting pass moves one tick earlier). It is not general for all goals: a project written by any other pass is still acted on at the body's next turn.
- Item 1 of the ruling: "refused by the router" is read off `navigation.last_failure_reason == ACTION_NOT_THE_HELD_INTENT`, which stays until the body's next successful step.
- The hit wake leaves sleepers to `is_interrupted`, so the sleep hold still decides for them.
- The wakes are `scheduler._is_fight_woken`; a hit or swing wake skips the readiness gate and the throttle, like the other wakes.
- Ruling on the step 4 trace (X7): an engagement the strategic pass started gets one brain turn on the next tick (`interruption.fight_was_started`, read off the project's `created_tick`; no new field). A resumed or retargeted record keeps its old `created_tick` and waits for the body's turn. Sleepers and held shifts are left out.
- Ruling on the step 4 trace (pocket orc): the idle-STRIKE wake now needs the target in attack reach, or a step on the previous tick (`navigation.last_moved_tick`). This narrows item 1 of the 2.5/2.6 ruling. A move that ends more than one tick after its last step, out of reach, waits for the body's turn.


## Cost steps (2026-12-25, coordinator and rpg-planner)

- The ending test of a running engagement is asked only on the brain turn, the tick before it and the tick after a hit. The close itself still runs only when the strategic pass evaluates the body.
- One danger reading per body per strategic pass, handed to the close and both combat scorers. The work queue's test reads separately.
- The company count tests distance before perception; the threat listing hands its perceived set to the appraisal.

**PR body limits** (rpg-planner, 2026-12-25):

- A comparison with no winner leaves the decided walk going: a body that H had not struck walks on and may take a free swing.
- Only the last hit is remembered, so a later small hit replaces a lethal one (one-blow-from-death rule).
- Designer's probe (1 hp merchant and an idle weaker raider, and a 5 hp variant with the raider adjacent): no fight was chosen in these two scenes. In one, food at 140 outbid everything; in the other the merchant died before a goal pass.
- Known limit: the goal that starts a fight still does not read the body's health.
- Strict xfail marker of `test_real_campaign_episode_makes_deliberate_attacks` removed: the campaign makes these chosen attacks at seed 42 (ten new swings, decisions as made, not all verified as landed hits): t4 30->42 (chosen), t5 42->30 (answer), t8 15->20 (chosen), t20 40->25 (chosen), t39 14->37 (chosen), t39 44->23 (chosen), t40 23->44 (answer), t46 17->18 (chosen), t60 40->25 (chosen), t68 14->37 (chosen).
- Delayed close: a running engagement that should end closes only when the strategic pass next evaluates the body.
- Cost step 0 (the company radius is tested before the perception gate, `power_judgement._company`) speeds up main too, so a head-against-main cost figure holds a gain that main would also get from it.
- The walking guard's cold start: a body that first perceives a hostile on its own turn tick takes it one cadence later than a body with the hostile already in view (`late_same_offset`: 1 tick later than main). Stated as a limit, no code.
- Group members do not join on an idle target until companions count (slice 2): a group's shared target only breaks ties.
- Hunting: "may take prey y" is lost and accepted, the swing follows the chosen target; the next strategic pass does not choose y for being nearer (TCK-20261225-A-HUNTING-BODY-DOES-NOT-SWITCH-TO-A-NEARER-PREY).
- A compiled council worker struck by a lizardfolk flees with a way out and strikes when cornered, whatever its bravery (0.767 and 0.102 answer the same).
- An idle foe does not keep a hurt body from recovering: with a RECOVER project and no inn to use, carrying on (72 at 10 of 100 hp) outbids keeping away (50), and the body stays on its tile beside the foe.
- Cost: after the one-gate-per-body cut the figure is stated as it is (rpg-planner takes it to the lead); the held-work pre-test was dropped.

**PR body lines added** (rpg-planner, 2026-12-25, q505):

- S4: a badly hurt hungry body now strikes the prey it hunts. With the hunger project it hunts the prey (its chosen fight); without one it has no bid until the next goal pass, cornered and unattacked (F3).
- D3: a strategic pass that finds the body mid-leg, traced on the scratch merge with db083b40e: no write in 476 mid-leg passes. No source term was added.
- Known failing: four cases of `test_a4_a_resolved_objective_gives_no_direction`, `[6-False-small_plant_eater-45]`, `[6-True-small_plant_eater-43]`, `[6-True-small_plant_eater-44]` and `[6-True-small_plant_eater-45]` (a defect of TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS; the test is not edited and no marker is added).

## Deviations (q505)
- AC5 and the two "decided flight holds" tickets: their strict xfail markers and both tickets stay; PR 2 does not close them. Recheck on the merge with #1331.

## Deviations (step 2.2, C2 landed late)

- C2 (`recently_fought` reads the engagement hold) was missed in step 2.2 and landed after the docs step, with divergence 2.297. The PR body line stands: permission and `engagement_candidates` go from 10 to 21 ticks.
- `ch02` cannot say that only the tie-break keeps 10 ticks: coming-for-me and pain-locates-the-hitter read the same default window.
