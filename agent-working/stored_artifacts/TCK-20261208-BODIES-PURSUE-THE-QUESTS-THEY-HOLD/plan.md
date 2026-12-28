---
status: active
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
phase: open
date: 2026-12-26
tags: []
---

# Plan, PR 1: quests that can be done and are paid

Read on main 82626f450 (inspected only, nothing run). Design: rpg-designer's quest pursuit draft (sha a374c283), rules 1 and 5.

## What the code does today
- `GuildAction.visit` posts every quest at a dummy building id 1000, so `reward_payer` finds no building and no coin is ever paid.
- A generated quest has no objective. Six templates sit in `src/quests/generator.py`; only EXPLORE and HUNT have a progress rule.
- `q_slime_cull` has no target kind and can never complete. The explore target is a random float point, unchecked.
- The world recipes' `quest_definitions` are only counted in the compile report; no body holds them. Out of scope.

## Changes
1. **Templates and numbers in data.** New catalog family (the `guild_settings` shape): per template id, name, quest kind, level band, goal, gold, target kind;
   settings `quest_reward_xp: 33`, explore min and max distance, pressure weight scale, `explore_target_snap_tiles: 3`. Gold and goal keep today's level scaling.
   XP is the one flat number for every quest and level (owner, 12-26).
2. **Offerable means completable and payable.** A pure function: level band; the kind has a progress rule (EXPLORE; HUNT with a real target kind); the posting
   building's holder exists (`reward_payer`) and its treasury balance covers the gold now. `q_slime_cull` leaves the data. GATHER, BOUNTY and LIBERATE stay as
   data rows that are not offered.
3. **A real posting building.** `guild_visit` passes the town hall it arrived at; `visit` posts there. The holder is the faction that owns the ground (towns: the
   town council), and the reward leaves its treasury through the existing transfer. A treasury that is short at payment time already owes the coin (OwedRecord).
4. **An objective per offered quest.** EXPLORE: REACH_LOCATION at a passable tile (`is_statically_open`; the rolled point or the nearest open tile within the snap
   radius, else not offered). HUNT: DEFEAT_ENEMY naming the target kind; the body to hunt is chosen by PR 2, from what the holder perceives.
5. **No empty trips.** `GuildNeedScorer` bids 0 when the hall could give neither a quest (step 2) nor a vein lead the body does not hold. Without this, a body
   of level 13+, or at a hall that cannot pay, keeps a free slot and keeps walking there.

## Levels after this PR
1-5: survey only. 6-8: survey and wolf cull. 9-12: wolf cull. 13+: no quest.

## Answers
**Existing tests that pin the old quests** (expectations change; your ruling):
- `tests/unit/quest/test_quest_generation.py`: tier 1 and tier 3 names, reward scaling on XP, gather favoured under scarcity, hunt under trauma (level 8), target_pos rows.
- `tests/unit/world/test_guild_pipeline.py`: two visit rows build a state with no town hall and no owner, so no quest is offered; `visit` gains the building.
- `tests/unit/ai/test_guild_need_scorer.py`: the positive row needs a hall that can give something.
- `tests/unit/engine/test_leads_without_coordinates.py`, `test_kernel_feature_flags_propagation.py`: call or patch `visit`, signature only.
- `tests/unit/quest/test_guild_quest_record.py`: uses a level 1 quest; re-run.
- Hash pins that include the catalog fingerprint move.
- `tests/architecture/tuning_literal_allowlist.yaml` and `_baseline.yaml` hold three rows for the literals that move to data: testing-planner's files, asked before the kit.

**What an observer sees with PR 1 alone.** No body pursues a quest. A survey completes only if its holder happens to walk within 2 tiles of the point, 15 to 40
tiles from the hall; a wolf cull only by kills the holder makes anyway. I do not know how often (the baseline reports created and current, not completed). So:
fewer kinds of offer, and on a chance completion 33 XP plus coin out of the town treasury. That treasury also tops up maintenance wages.

**Smallest slice of pursuit.** A QUEST goal for EXPLORE only, continuing the same record, at a flat bid. It needs the errand walk of #1424 and is the core of
PR 2, so I recommend keeping it there. One small thing I do recommend here: `quest_hold_max: 1` (data, design rule 3). Today a body can hold three surveys and,
with nothing pursuing them, has no free slot for any other project.

**Durable fields.** None new: objectives and `source_building_id` exist on the record. No new cross-domain seam, so I see no design-fit trigger.
An old save keeps its dummy-id quests (XP only, as today), its quests without objectives and its slime culls until PR 2's expiry.

## Tests
- Unit: each offer filter (kind, target kind, payer, balance, snap or refuse); hold max; scorer bids 0 when nothing can be given; determinism; each offered quest
  has an objective.
- Real kernel: a body visits the hall, takes a survey, is walked over the target and is paid; treasury down R, taker up R, `total_coin` unchanged; XP up 33.
  Two kinds of body. Control: a hall whose holder's treasury cannot pay offers nothing.
- A holder's quest objective in a record that is not current moves nobody (a test row, since nothing should read it).

## Docs
`docs/simulation/quest_contract.md` (tiers, payer, objectives), chapter 04, one divergence entry with its test.

## Revert
Plain commit revert. `ENABLE_GUILD_QUEST_GENERATION` off still turns the visit off.

## Plan v4, PR 2: bodies pursue the quests they hold

Ticket TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD. Stands on PR 1 only (branch `quests-can-be-done-and-paid`, head 4379a2d88). No errand step, no #1424. Design: rpg-designer draft a374c283 rules 4-6, as changed by rpg-planner's rulings of 2026-12-26 (both rounds). Code facts were read on the PR 1 head; nothing was run.

### Record
- A held quest stays a `QuestState`, but its `kind` becomes `GoalKind.QUEST` (value `quest_pursuit`): the record is driven by the quest goal, so it lives on the utility scale like every goal record. `same_kind_record`, `live_current_score`, `orphan_switch_candidate` and `evaluate_project_switch` then work unchanged, with no quest branch in them. Builders changed: `quests/generator.py`, `worldbuilding/compiler.py`.
- Old saves' `ProjectKind.QUEST` records get no pursuit bid and expire.
- Identity: the quest id. Life: taken, current or suspended, then completed, expired, given up, abandoned by the existing rejection backoff (kept; it is every project's "cannot act" rule, no quest counter is added) or ended by death.
- `routine.py` reads `kind == "quest"`; it becomes `isinstance(p, QuestState)`.

### Route
- `project_target_matches`: a record with an identity of its own is matched by it. `ProjectState.identity_target` is None; `QuestState` returns its id. The scorer's candidate has `target_id` = that id. The route looks up the live record of the kind by the candidate's identity first, and only then by kind, so it does not depend on `quest_hold_max` being 1: no second record is built, and a bid for one held quest never supersedes another.
- The scorer bids only for an existing live record, so the capacity gate never sees a new quest.
- The walk is set on the record on all three route paths (current, suspended resume, made current or contested) by `walk_at`, applied to any record with an `identity_target` (no quest branch in the router). A suspended quest resumes through `resume_project` as every record does (no lock or margin check; unchanged behaviour).

### Objective
- One objective kind, `REACH_LOCATION`, with no `target_entity_id`, so the entity-target close and the engagement close never touch a quest.
- Survey: `target_pos`; the end is PR 1's arrival reading.
- Hunt: the position of the nearest perceived body of the species; else the last typed sighting; else no position and no bid (dormant, the clock runs). Never a body the holder does not know of.
- **Limit:** the fight is left to the existing engage goal. If it declines, the quest expires.

### Bid
- **Gate first:** under `need_is_pressing` or an acting threat the scorer and the hall return no bid (utility 0). The formula is not applied.
- `utility = min(40, 25 + 15 x value - 20 x (risk + distance))`.
- `value = max(min(1, xp / xp_needed), coin_wanted x min(1, gold / reserve))`.
- `distance = 0.2 x min(1, tiles / 60)`; `risk` (hunt only) `= 0.6 x believed_danger_level(species) / 3`.
- Base, pull, cap, floor use, reserve and weights are data. Floor 20.
- **At the hall** there is no distance. A hunt the body would not dare (its bid under the floor) is left out of the templates drawn for that body, The offer bid is the best bid among the templates left; none left, no bid.

| Level | XP share | Full purse | Empty purse, wealth none / low / medium / high |
|---|---|---|---|
| 1 | 0.33 | 30.0 | 32.5 / 34.8 / 37.0 / 39.3 |
| 3 | 0.064 | 26.0 | 32.5 / 34.8 / 37.0 / 39.3 |
| 6 | 0.022 | 25.3 | 32.5 / 34.8 / 37.0 / 39.3 |
| 9 (hunt) | 0.012 | 25.2 | 32.5 / 34.8 / 37.0 / 39.3 |

Before distance and risk. Required row: survey, 40 tiles, level 8, full purse, no wealth drive = 22.6, not under the floor. Hunt, full purse: believed danger low or medium goes (25.2, 21.2), high or extreme does not (17.2, 13.2).

- **Known effect:** an idle bid of 25 to 30 outbids mild needs under that.
- **Join before visit:** `visit_utility` goes. `join_utility` moves from 26 to 31; the catalog check becomes `join_utility > quest bid base`. A body with its coin joins before it takes a quest (31 > 30); a poor body (32.5 and more) works first. Row: level 1, full purse, not a member: joins first, then takes the quest.

### Ends and suspension
- Way closed: the existing `DESTINATION_GIVEN_UP`.
- `ProjectEnd.EXPIRED` (neutral name, for any record with a deadline) at `quest_expiry_days` 2, checked in `QuestRewardPhase` for every live quest after arrivals (a same-tick arrival wins). One typed update ends the record through `end_record` and, when it is or was about to become current, clears the current project and objective. It replaces a copy of the record the strategic pass staged this tick.
- `SELF_CLOCKED_PROJECT_KINDS = {GoalKind.QUEST}`: `expire_suspended` skips them.

### Seam list (every function or field added or changed that another module calls)
| Seam | Signature | Caller |
|---|---|---|
| `ProjectState.identity_target` | `-> Optional[str]` | `project_target_matches` |
| `coin_wanted` (new module `src/economy/coin_want.py`) | `(purse: float, reserve: float, wealth_drive: float) -> float` | quest value; later selling and buying, with their own reserve |
| `quest_bid` (new module `src/quests/quest_value.py`) | `(xp: int, xp_needed: int, gold: float, coin_want: float, danger: float, tiles: float, settings) -> float` | quest scorer, hall offer |
| `dared_templates` | `(templates, entity) -> list[QuestTemplateDefinition]` | `quest_offer`, `QuestGenerator` |
| `QuestGoalScorer.score` | `(entity, state) -> GoalScore` | goal registry |
| `walk_at` | `(record: ProjectState, target_pos) -> ProjectState` | `route_live_record` |
| `expire_quests` | `(state, update) -> StateUpdate` | `QuestRewardPhase` |
| `SELF_CLOCKED_PROJECT_KINDS` | set | `expire_suspended` |
| `ProjectEnd.EXPIRED`, `GoalKind.QUEST` | enum values | as above |

The hunt's "last typed sighting" uses an existing memory reader; which one is read first in code. If there is none, the hunt is dormant when unseen, and no new durable field is added.

### Changed existing expectations (ticket: old, new, why)
Quest record kind (`test_guild_quest_record.py`), hunt objective kind (`test_quest_generation.py`), the guild's flat 25 and `visit_utility` rows.

### Tests
Unit: identity match and no second record on all three paths; the table rows and the required row; no bid under a pressing need or acting threat; a hunt not dared is not drawn; hunt seen / remembered / dormant; two held quests, where the bid for one leaves the other as it is; expiry of a current and a non-current quest; a quest expiring on the tick another goal wins, where that goal stays current; arrival on the expiry tick wins; suspension exemption; give-up ends a current quest. Real kernel with control (`run_with_control`): a survey taken at a hall is walked to and paid with nothing staged but the town; control: bid cap 0.

### Docs
`docs/simulation/quest_contract.md` (with the limit: a medium-danger hunt far away, taken at the hall, may stay under the floor and be held until it expires), chapter 04 (quest goal), one divergence entry.

### Watch / wrong if
Quests current, completed, expired, given up; hunger and sleep not worse. Wrong if holders walk to places while starving, if one quest appears as two records, or if nobody ever pursues.

## Design-fit review: TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD (plan v4), at 68e57e13c

Made on 2026-12-26 after the code, by the architecture-reviewer agent for rpg-planner. Read from source; no test was run.
Read: plan v4, design principles, the src and data diff, routing and quest reward code, both errand.py versions, coin_reserve.py, gear_ways.py, the epic scope. Not read: the ticket, investigation.md, the mechanisms registry, the mechanics docs diff.

**Verdict: FITS WITH NOTES.** Record identity (quest id), `identity_target`, `ProjectEnd.EXPIRED` and `coin_wanted` are neutral. No later fix was found that needs a save migration.

### Before merge
1. The coin reserve belongs to quests: `quest_reserve_meals` (guild_settings.yaml:26) is multiplied out inside `body_quest_bid` (src/town/quest_offer.py:41). Gear and lessons need the same number. Rename it `coin_reserve_meals` and expose one `coin_reserve()` that the bid calls.
2. The suspension exemption is wider than the quest clock: `SELF_CLOCKED_PROJECT_KINDS` exempts by kind (src/core/strategic.py:607,618), expiry ends only ACTIVE quests (pipeline_phases/quests.py:45). A suspended REWARD_PENDING quest has no clock and retries only if it gets a quest update, so a refused payment could hold the only quest slot for good. Inspected, not reproduced. Exempt only unfinished quests, or prove by a test that a refused reward ends.

### Later
3. `target_id` carries both record and place: an identity match returns before the entity and `errand_act` checks (strategic.py:558). Duties to a moving body or multi-step plans need a separate record id on `GoalScore` (not saved).
4. The deadline is a guild setting, not on the record (quests.py:53,71). Promises need their own `deadline_tick`, additive. `TIME_SPENT` nearly duplicates `EXPIRED`: define the difference when merging.
5. Two held quests: a suspended sibling resumes with no margin or lock (live_record_route.py:248), so they may flip. Settle before `quest_hold_max` exceeds 1.
6. `quest_gated` vetoes instead of competing (quest_offer.py:32). Do not copy it to duties.
7. `0.5 + 0.5 x drive` is tuning in code (coin_want.py:10).

### Errand act?
Not now. The quest stays the record; its walk can become an errand act later. `LOOK` needs a known place and a survey tile is none, and `errand_closed` would complete the record without the reward. No migration later: old quests expire in 2 days.
