---
status: authoritative
layer: systems
authority: P1
audience: agent
last_verified: 2026-08-29
tags: [quests, lifecycle, rewards, contract, progression]
---

# Quest System Contract

**Source:** `src/quests/` (3 files: generator.py, service.py, templates.py)  
**Core types:** `src/core/models/quests.py` — `QuestState`, `QuestKind`, `QuestStatus`, `RewardState`  
**Authoritative pipeline:** the Objective Reward stage (`PROG-084`) delivers quest rewards and completion markers.

---

## Authoritative Status

`QuestState` is a frozen dataclass stored on `EntityState` — it participates in the simulation state but is applied through the authoritative pipeline's Objective Reward stage. `QuestService` is stateless and does not directly mutate `AuthoritativeState`.

---

## QuestKind Enum

| Kind | Description |
|---|---|
| `HUNT` | Kill a target count of a specific enemy type |
| `GATHER` | Collect a target quantity of a material |
| `EXPLORE` | Visit a specific location or region |
| `LIBERATE` | Clear and hold an outpost or camp |
| `BOUNTY` | Defeat a named target entity |
| `ESCORT` | Protect/accompany a target to a destination (TCK-20260828-REPUTATION-WITNESSED-EVENT-WIRING) |

---

## Quest Lifecycle

```
[generated] → ACTIVE → COMPLETED → REWARD_PENDING → REWARDED
                     ↘ (if progress blocked) stays ACTIVE
```

| Status | Value | Meaning |
|---|---|---|
| `ACTIVE` | 1 | Quest is in progress; progress updates are accepted |
| `COMPLETED` | 2 | Goal reached (`current_value >= goal_value`); awaiting reward delivery |
| `REWARD_PENDING` | 4 | Reward calculated; waiting for delivery |
| `REWARDED` | 3 | Reward delivered; quest is terminal |

**Auto-completion rule:** When `QuestService.add_progress()` is called and `current_value + delta >= goal_value`, status transitions automatically to `COMPLETED`. No manual completion call required.

**Reward terminal rule:** `REWARDED` is terminal — no further status transitions are permitted. `mark_rewarded()` is a no-op if the quest is already `REWARDED`.

**Project record:** a quest is a `ProjectState`. At `REWARDED` its record ends `COMPLETED` and frees its live-project slot (`QuestService.close_rewarded`, ch04, divergence 2.264). A guild quest's record kind is the goal that pursues it (`GoalKind.QUEST`, below).

**Expiry:** an unfinished or unpaid quest ends `ABANDONED` / `EXPIRED` `quest_expiry_ticks` (4800) after it was taken, current or not, and frees its slot. Progress made on the deadline tick wins. The general suspension expiry does not apply while it is unfinished or unpaid.

---

## QuestState Fields

| Field | Type | Description |
|---|---|---|
| `quest_kind` | `QuestKind` | Type of quest |
| `quest_status` | `QuestStatus` | Current lifecycle status |
| `goal_value` | `float` | Target progress value for completion |
| `current_value` | `float` | Current accumulated progress |
| `reward` | `RewardState` | XP, gold, and item template IDs to grant on completion |
| `source_building_id` | `Optional[int]` | Building that issued the quest (e.g. guild) |
| `source_entity_id` | `Optional[int]` | NPC entity that issued the quest |
| `name` | `str` | Display name |

`QuestState` is **frozen** — `QuestService` methods return new instances via `dataclasses.replace()`.

`progress_ratio` property: `min(1.0, current_value / goal_value)`. Returns `1.0` if `goal_value <= 0`.  
`is_finished` property: `current_value >= goal_value`.

---

## QuestService Contract (service.py)

All methods are `@staticmethod` and return a new `QuestState` — they do not mutate the input.

### `add_progress(quest, delta) → QuestState`
- If `quest_status != ACTIVE`: returns `quest` unchanged (progress is rejected for non-active quests).
- Adds `delta` to `current_value`.
- If `current_value + delta >= goal_value`: transitions to `COMPLETED`.
- Returns new frozen `QuestState`.

### `mark_rewarded(quest) → QuestState`
- If `quest_status not in (COMPLETED, REWARD_PENDING)`: returns `quest` unchanged.
- Transitions to `REWARDED`.
- Returns new frozen `QuestState`.

---

## Quest Generation Contract (generator.py)

`QuestGenerator.generate(seed, level, tick, existing_ids=None, pressure_profile=None, origin_pos=None, max_gold=None, is_open=None) → Optional[QuestState]`

**Determinism:** Uses `DeterministicRNG(seed)` — same `(seed, level, tick)` inputs always produce the same quest (or `None`).

**Template selection:**
1. Take the catalog templates (`strategy.quest_templates`, file order) whose level band holds `level` and that have a progress rule: EXPLORE, and HUNT with a `target_kind`. With `max_gold`, drop those whose reward gold is above it.
2. Exclude templates whose `id` is in `existing_ids` (prevents quest duplicates).
3. If no candidates remain: returns `None`.
4. Select from candidates using `DeterministicRNG.choice(Domain.QUEST, tick, level, candidates)`
   (or `DeterministicRNG.weighted_choice(...)` when `pressure_profile` differentiates the
   candidates' weights).

**Rewards:** gold and goal grow 10% and 5% per level above `min_level`; experience is one number for every quest and level (`guild_settings.quest_reward_xp`, 33).

**Objective:** every offered quest carries one objective, set as its `active_objective_id`: `REACH_LOCATION`, at `target_pos` (EXPLORE) or, for a HUNT, wherever the named species is seen. The fight is the engage goal's; a kill counts wherever it happens.

**Where the target is read:** `metadata["target_pos"]` is the one source of an explore quest's place: the bid and the arrival check read it. The objective's `target_position` is a copy written with it at generation, which the walk follows.

**Explore arrival:** `QuestRewardPhase`, after movement, progresses every live body's active explore quest when the body is within 2 tiles (Manhattan) of the place, whether it walked there this tick or already stands there.

**Metadata population (TCK-20260807-QUEST-EVALUATOR-GATHER-BOUNTY-LIBERATE-GAP,
TCK-20260807-QUEST-HUNT-TARGET-METADATA-GAP):**
`QuestState.metadata` is the contract `QuestResolutionSystem`'s evaluators read to detect
completion (`target_pos` for EXPLORE, `target_archetype_id`/`target_faction_id`/
`target_projected_label`/`target_kind` for HUNT). Prior to these fixes, `generate()` never
populated `metadata` for any kind, making every generated quest permanently uncompletable.

- **EXPLORE**: with `origin_pos` (the body's position), a seeded angle and a distance in `[explore_min_distance, explore_max_distance]` (`guild_settings`, 15 and 40). With `is_open`, a closed tile moves to the nearest open one within `explore_target_snap_tiles` (3); with none, nothing is offered.
- **HUNT**: the template's `target_kind` is the species a kill must be of (`"wolf"` for both `hungry_wolf` and `alpha_wolf`), written to `metadata["target_kind"]`.
- **GATHER, BOUNTY, LIBERATE** are in the catalog and never offered: no `evaluate_*` method advances them. **ESCORT** has no template; `QuestResolutionSystem.enforce()` reacts to an ESCORT quest's completion (`ReputationUpdateService.process_witnessed_event(..., "successful_escort")`), and nothing advances one yet (`docs/simulation/domains/commitment_contract.md`, "Engine Pipeline Phase").

**Built-in templates:**

| Template | Kind | Level range | Offered |
|---|---|---|---|
| `q_wood_survey` | EXPLORE | 1–8 | yes |
| `q_wolf_hunt` | HUNT | 6–12 | yes |
| `q_herb_gather` | GATHER | 4–10 | no |
| `q_bandit_bounty` | BOUNTY | 11–100 | no |
| `q_camp_liberate` | LIBERATE | 15–100 | no |

A body of level 13 or more is offered nothing.

## Who is offered a quest

`src/town/quest_offer.py`. All of these hold, or no quest is offered:

- the body keeps and trades coin (`can_take_quest`, the species trait; never a role);
- it has room for a project (its own live visit to the hall is not counted: the update that adds the quest completes it) and holds fewer than `quest_hold_max` (1) live quests;
- the hall has a holder (`reward_payer`: the owner of the hall's ground) and the holder's treasury covers the reward gold at that moment. No coin is reserved.

The posting hall is the quest's `source_building_id`, so its holder pays. `GuildNeedScorer` bids for a hall visit only when the hall can give a quest or a vein lead the body does not hold; the visit is worth the best quest the hall can give, and `quest_bid_base` for leads alone. A quest the body would not pursue even next to it (bid under the winner floor) is not drawn.

## What a held quest is worth, and who pursues it

`QuestGoalScorer` bids for the best held quest: `min(cap, base + per_value x value - penalty x (risk + distance))`, values in `guild_settings.yaml`. Value is the better of the reward's share of the XP to the next level and the share of the wanted coin reserve the gold covers (`coin_wanted`: short purse, scaled by the wealth drive; the reserve and the drive's share are a body's numbers, in `coin_settings.yaml`, not the guild's). A reward that could not be paid is tried again as soon as the holder's treasury covers it and the bag has room; the quest's deadline ends it unpaid otherwise. Risk is the believed danger of a hunted species. Nothing is bid under a pressing need or while a hostile acts on the body. The winning goal continues the record the body holds; it never builds a second one. A way that stays closed ends it `DESTINATION_GIVEN_UP`.

Limits:

- A treasury that offers quests has less for wages. A treasury short at payment records an owed debt.
- A hunt is pursued only while a body of its species is perceived. No sighting is remembered, so an unseen one waits.
- A medium-danger hunt taken at the hall may stay under the winner floor when its quarry is far off, until it expires.
- A compiled world's quests expire like any other.
- A quest in an old save with no objective, or the removed slime cull, keeps its one slot.
- A survey place is an open tile, not a proven route: an unreachable one holds the slot until a quest deadline ends it.
- The hall can give nothing after `has_quest_to_offer` said yes, when no open tile lies near the drawn place.

---

## Live Entry Point: Guild Visit (TCK-20260807-QUEST-GUILDACTION-DEAD-WIRING)

`QuestGenerator.generate()` is deterministic pure logic — something must actually call it during
live gameplay to produce a real `QuestState` an entity carries. That caller is
`GuildAction.visit()` (`src/town/guild.py`), which computes a `QuestPressureProfile` (trauma/
hazard/scarcity) from the entity's region and calls `QuestGenerator.generate_quests()`.

**Dispatch mechanism:** `GuildVisitPhase` (`src/engine/pipeline_phases/guild_visit.py`) — a
dedicated authoritative-pipeline phase (`run_phase("guild_visit", ...)` in `pipeline.py`), gated
behind `ENABLE_GUILD_QUEST_GENERATION` (default `ON`; see `docs/guides/feature_flags.md`). An
entity's own AI decision layer selects a `GoalKind.GUILD` goal (scored by `GuildNeedScorer`,
`src/ai/goals/scorers.py`, targeting the nearest `town_hall` building, not the `guild_hall`: that hall exists only in
worlds that list the `hero_adventurers` module and is where a person joins a guild)
when it has spare project capacity; once the entity physically arrives (Manhattan distance ≤ 1),
`GuildVisitPhase` detects the arrival independently (mirroring `_resolve_active_objective`'s own
"detour" arrival-check pattern) and calls `GuildAction.visit()` directly with full `state` access.

This is **not** an `ENTITY_ACT`/`ActionRouter` dispatch (unlike `EAT`/`REST`/`INTERACT`) —
`GuildAction.visit()` needs `state.regions`/`state.resource_nodes` for its pressure/lead
computation, which the concurrent-worker `ENTITY_ACT` path's `WorkerPacket` cannot provide by
design ("Law: A worker must receive a compact, bounded, and read-only context",
`src/core/worker_protocol.py`).

---

## Template System (templates.py)

`QUEST_TEMPLATES: Dict[QuestKind, QuestTemplate]` — one entry per `QuestKind`.

`QuestTemplate` fields: `kind`, `base_name` (with `{subject}` placeholder), `base_goal`, `base_xp`, `base_gold`, `subject_options`.

Subject selection from `subject_options` is deterministic (uses generator's RNG). `base_name.format(subject=chosen_subject)` produces the display name.

---

## Objective Reward Integration (Authoritative Pipeline)

The **Objective Reward** stage (`PROG-084`) is the only place quest rewards are applied to `AuthoritativeState`.

**What this stage does:**
1. Iterates entities whose `QuestState.quest_status == COMPLETED`.
2. Delivers `RewardState` (XP → `EntityState.xp`, gold → entity inventory, items → entity inventory).
3. Calls `QuestService.mark_rewarded(quest)` to produce the terminal `REWARDED` state.
4. Applies the new `QuestState` to `AuthoritativeState`.

**What the quest system does NOT do:**
- It does not apply rewards directly — only the Objective Reward stage does.
- It does not call `EntityState` mutators — `QuestService` is read-only logic.

---

## Quest Opportunity Reward Integration (E23C — Pressure-Generated Quests)

`QuestOpportunity` entries in `state.quest_registry` (world-level registry, not entity projects) use a separate reward path implemented in E23C.

**Source:** `src/engine/pipeline_phases/quest_opportunity_rewards.py` — `QuestOpportunityRewardSystem`  
**Intent type:** `QuestOpportunityRewardIntent` (field `quest_opportunity_reward_intents` on `StateUpdate`)  
**Parity entry:** `PROG-109`

**Lifecycle for opportunity quests:**

```
QuestOpportunityStatus.COMPLETED → QuestOpportunityRewardIntent emitted
    → ResourceTransferIntent(source_kind=QUEST, reward_upd=RewardUpdate(xp_gain=...))
    → WorldEvent(category=QUEST_COMPLETED)
    → registry removal deferred until transaction confirmed in processed_transaction_ids
```

**Key distinctions from entity-project quest rewards (PROG-084):**

| | Entity-project quests (PROG-084) | Opportunity quests (E23C) |
|---|---|---|
| Status enum | `QuestStatus` (int) on `QuestState` | `QuestOpportunityStatus` (str) on `QuestOpportunity` |
| Storage | `entity.strategic.projects` | `state.quest_registry` |
| XP field | `RewardState.xp` | `RewardUpdate(xp_gain=...)` via `reward_upd` |
| Registry removal | N/A | Deferred until `transaction_id` confirmed |
| Faction rep | Delivered | Stubbed (Phase 5 future work) |

**Caller contract:** The reward mechanism is wired in `QuestRewardPhase.resolve()`. The caller supplies `entity_id` and `quest_id` via `QuestOpportunityRewardIntent`. Multi-entity targeting (Phase 4 / E23D HERO matching) is out of scope for E23C.

---

## RewardState

| Field | Type | Applied by the Objective Reward stage |
|---|---|---|
| `xp` | `int` | Added to entity XP pool |
| `gold` | `int` | Added to entity gold |
| `items` | `List[str]` | Item template IDs added to entity inventory |
