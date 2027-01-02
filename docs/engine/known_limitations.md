---
status: active
layer: engine
authority: P1
audience: developer
---

# `src` Known Limitations

This document records the current technical limitations, unsupported features, and runtime constraints of the `src` engine.

> **Machine-readable state:** For a queryable capability matrix, see `docs/engine/capability_registry.yaml` and `src/engine/capability.py`. This document keeps only human-readable context and notes.

## 1. Gameplay / Mechanics Limitations

### 1.1 Spatial / Navigation
- **Linear Stepping Only**: Pathfinding through dynamic obstacles (e.g., other entities or newly spawned objects) is best-effort. V2 currently relies on direct linear stepping toward coordinates for supported proofs.
- **Congestion Weakness**: While congestion is handled by yielding, high-density entity overlaps are not yet hardened against all edge cases.
- **Mutual-pursuit diagonal deadlock** (`TCK-20260810-NAVIGATION-SINGLE-AXIS-STEPPING-DIAGONAL-PURSUIT-DEADLOCK`): `NavigationSystem.get_next_step()` (`src/systems/world_systems/navigation.py:99-103`) is a single-axis-priority stepper — it moves exactly one axis per tick, favoring Y on an exact `|dx| == |dy|` tie. When TWO entities are simultaneously, mutually pursuing each other (both live-retargeting to the other's current position every tick, per `TCK-20260809-COMBAT-PURSUIT-PER-TICK-TRACE`) and land on a perfectly diagonal offset, both entities' own tie-break resolves identically (Y-axis), and their moves cancel each other's progress every tick — an infinite, deterministic orbit with the Manhattan distance between them held perfectly constant. Confirmed analytically (a standalone re-implementation of the tie-break rule reproduces the exact real corpus trace) and empirically via a real, non-mocked `Kernel.tick_once()` loop. A single-sided pursuer chasing a static or non-reactive target is NOT affected — it converges normally via a staircase path (verified separately); the deadlock requires BOTH sides to be reactively re-targeting each other. **Real corpus prevalence measured, not assumed**: across 3 seeds (42/123/456) × up to 8 corpus worlds (`dungeon_crawl`, `urban_political`, `wilderness_survival`, `crowded_frontier`, `swamp_border_world`, `hero_guild_routing`), 2000 ticks each, exactly 1 real pursuit pair (out of the full sample) ever entered a genuine, sustained (≥20-tick) deadlock — the specific pair already known from `TCK-20260810-COMBAT-PURSUIT-STALE-TARGET-SNAPSHOT-NEVER-RETARGETS`'s own investigation, seed 42, `dungeon_crawl` only. All other seed/world combinations showed either zero mutual-pursuit interactions on an exact diagonal offset, or trivially short (1-9 tick) coincidental ties that resolved normally on the next tick. **Disposition**: a real, confirmed, deterministic bug, but rare enough in practice (a specific spawn-geometry coincidence, not a systemic pattern) that a stepping-algorithm change was judged disproportionate to the real, measured impact — documented here rather than fixed, per this ticket's own explicit "document-and-defer if rare" scope branch.

### 1.2 Resource loops
- **No Complex Regeneration**: Resource nodes do not currently support complex regeneration logic (e.g., seasonal growth, depletion cooldowns). Nodes are static or reset on scenario reload.
- **Town Buildings**: Building services land with their action in `src/engine/building_services.py` (`SERVICE_KINDS`): Inn (REST and EAT), Home (REST), Shop (SELL) and Blacksmith (REPAIR). Recipe learning and crafting at a Blacksmith (`src/engine/blacksmith.py`) do not run in a compiled world, because `building_tiles` is empty there (`TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD`). Guilds, Class Halls, and other building types are not yet functionally integrated.
- **Guild visits read the true map** (`TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS`): the quest visit still picks the nearest hall in the world, known to the body or not. The guild join goes only to a hall the body remembers.
- What a decayed body leaves on the ground (its coin and its items, ch. 03 section 4) stays there until somebody takes it: nothing clears it, and nobody goes looking for it.
- A tile offers a body the first thing on it that the body can take (`src/engine/tile_offer.py`): the thing it is already channelling on, else the resource node, then the ground items (newest drop first, within one tick the purse before the items, then the higher id), then the corpses. The walk target takes only items and corpses: a resource node is gathered only by held work (ch. 03 section 3). So a newer item landing does not turn a body off what it has started. A body that can take nothing on the tile gets no target there and goes on with its own goals; it is offered the tile again only if it is routed to it again (`TCK-20261224-AN-ITEM-A-BODY-CANNOT-CARRY-HIDES-EVERYTHING-ELSE-ON-ITS-TILE`).
- Wild births (`TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND`): the own-job run measured one cell (frontier_living_world s42, 5000 ticks: 7 spider births). Undead risings were NOT EXERCISED: 0 risings is expected by content (`rise_chance_per_check` 0.002 per 30-tick check, a corpse decays 100 ticks after death, so about 0.2 expected risings on the cell, P(0) about 0.8), so the rising checks R1-R4 need a forced rise (`TCK-20261128-MEASURE-UNDEAD-RISINGS-ON-A-CELL-THAT-HAS-A-RISING-SOURCE`). The combat cost of newborns (check 3) is NOT MEASURED as a cost finding (the kit's DeathWatch had a defect); the recount from the final states is COMBAT deaths head 23 vs control 19, 0.140 vs 0.128 per 1000 live entity-ticks (ratio 1.10), 0 newborn victims, killer kinds NOT MEASURED (kit on `evidence/births-kit @ 2d52926ac`, not in main). Humans do not conceive inside the compressed test windows (mate gate, divergence 2.225).
- **A Newborn in Sight of Hostiles Doesn't Flee at Once** (`TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS`, HARD): a newborn that perceives a hostile stands still for about 10 ticks before it retreats, and a retreat may not get away (it holds one tile or bounces between two under hits). Both are on main too (designer read `drafts/rpg-designer-newborn-deaths-read.md` d697e246; owner #715 7243168993), and the calibrated perception gate (`TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT`) makes it show: the controlled natural-path newborn test now runs in a hostile-free world (SETUP only, every assertion unchanged).
- No parent defends or stays near its young: a parent engages only a hostile already on it, and kin appear in no targeting or hostility code (the only guard path is the PROTECTOR role guarding a wounded group ally, `src/engine/tactical.py` 5.3). `TCK-20261129-PARENTS-DEFEND-AND-STAY-NEAR-THEIR-YOUNG` (post-M1 cognition).
- Six social actions (TRADE, TEAM_UP, TRAIN, PROPOSE_MARRIAGE, JOIN_CLAN, LEAVE_CLAN) are built and unit-tested but have no issuer in play, and no clan exists in play (TCK-20261113-FIVE-SOCIAL-ACTION-KINDS-MAY-HAVE-NO-ISSUER-IN-PLAY). Making any of them reachable is an owner gameplay decision.
- **The levelling pace misses its level 3-4 target** (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL; owner #1045 7407486804 "Land fix, pause pace"): with one fight's pay capped (fight_xp_base 40, kill_xp_bonus 8, fight_xp_max_factor_sum 1.5, fight_quiet_ticks 40; measured on the gate's 15 cells, round I1 (tabulation sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363)), the active fighter reaches level 3-4 in 5 of the 10 crowded and frontier cells (need 7): 4 of the 5 short leaders, with 6-10 fights survived, die between t2168 and t2636 still at level 2. Level 2 by the first day is missed only in urban s42, whose leader dies at t301 at level 1. Fighting survivors at level 2+ are 0.783 / 0.738 / 0.302 (crowded / frontier / urban); rpg-designer found that bar mis-specified (read 09613b52). Pace tuning is paused until the fight-supply work: TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK (it holds the leader-death read and the re-measure); urban fights: TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3. Revert path: `fight_xp_max_factor_sum: null` with fight_xp_base 25 and kill_xp_bonus 50.
- **Resolved: one kill is no longer a level** (TCK-20261204-FIGHT-XP-CARRIES-LEVELLING-AND-THE-KILL-BONUS-BECOMES-SMALL): at levelling step 3's interim values 42 bodies reached level 2 within their first fight (I1 breadth_info 83b7536e); with the cap, 0 in all 15 gate cells (measured on the gate's 15 cells, round I1 (tabulation sha256 06d5cf76de4a54f246681b86d58e3236a97f74c434d60400e4bf3aa70ad00363)).

### 1.3 Strategic AI
- **Material-Only Blockers**: The `StrategicIntelligenceSystem` only recognizes and resolves crafting blockers for "Material" resources. Social, capability, or plot-based blockers are unsupported.
- **Location-Only Leads**: Strategic leads are restricted to coordinate-based locations. Concept or person-based leads are not yet modeled in the supported slice.
- **The Perception Threshold Margin Holds Only At The Default Alertness**: the gate's threshold (0.15) sits 10% above the still-body ceiling (0.135: a baseline observer's still hearing or smell) at the default alertness 0.5; at alertness 1.0 a baseline observer would hear a still body (0.18). No src caller passes `alertness` (a guard test fails if one does); whoever wires it re-checks the margin (PERC 3a, divergence 2.229, TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT). The calibration also makes the gate's reach longer than the 10-tile decision radius for a large body by day (16 Manhattan tiles): a decision reads only what lies within its own radius.
- **The Perception Calibration's Own-Job Run Leaves Three Things Open**: measured on 3 gate worlds x s42 x 1000 ticks, base ac759e0ba to fix bbce8de04 (#715 GO 7238294011; evidence branch `evidence/perception-gate-calibration-kit` @ 9622465db; TCK-20261128-AN-ORDINARY-OBSERVER-CANNOT-SEE-A-STILL-SMALL-BODY-OR-A-MEDIUM-ONE-AT-NIGHT). (1) The hunt path is not exercised: `hunts_started` is 0 in every world on both arms, so the run says nothing about hunts under the calibrated gate. (2) The engagement count moved without attribution: crowded_frontier 144 to 97, frontier_living_world 129 to 222, urban_political 69 to 85; the drop is not explained (follow-up TCK-20261128-ATTRIBUTE-THE-CROWDED-FRONTIER-ENGAGEMENT-DROP-AFTER-THE-PERCEPTION-CALIBRATION). (3) The gate costs wall time: about 12% per tick in frontier_living_world (x1.13) and urban_political (x1.12), x1.02 in crowded_frontier (measured, not optimised: standing rule). `bodies_hit` is not measured (a kit off-by-one).
- **No Body Keeps To A Home Range**: a kind declares `home_range` and a placed body has a home, but nothing bounds or draws a body to it, and the leash code is unused by any spawner (divergence 2.276).

- **Two Production Kinds Have No Species**: `world_boss` (`src/world/boss.py` and `CalamityService._spawn_world_boss` in `src/world/calamity.py`; flag `ENABLE_WORLD_BOSS_SPAWN`) and `magical_demonic_entity` (`src/world/calamity.py`; flag `ENABLE_REPRODUCTION_MAGICAL_DEMONIC_PATH`) are production kinds not in content; both flags are OFF by default. When built they perceive with the baseline senses instead of being refused (PERC-02a, ch. 04, divergence 2.210; `TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK`).

- **A Still Hostile Is Not A Threat Until It Closes Or Strikes**: "coming for me", a TARGETED threat and "acting on me" (need yields) read what the subject can observe: the other's last step closed the distance and was made within `closing_recent_ticks` (10) ticks of the decision, or it hit the subject within the hit window (PERC-02b, divergence 2.211, 2.253, STRAT-353; owner #715 7208765626); a hostile that closed and only misses for more than 10 ticks stops acting. A still adjacent hostile, or an archer that has not hit yet, is not a threat until it closes or strikes; prey may strike back only after that. The "in reach counts" variant was declined. Known limit of TCK-20261117-DECISIONS-SEE-OTHER-BODIES-ONLY-THROUGH-PERCEPTION.
- **PERC-02b Leaves Some Reads Of Other Bodies On The Radius View Or True State**: the combat risk scan and the cooperation radius read the radius view unchanged until TCK-20261127-PASS-PERCEIVED-NEIGHBOURS-INTO-THE-DOMAIN-PHASES (the domain-layer phases get the perceived list from the pipeline); legality's relation context reads the other's task (it arbitrates an act already chosen); the group leader and ally task reads are the group channel (Item 5, communication); combat witnesses are all living bodies in range; the whole-world censuses (adventure anchor, occupation headcount, coming of age) stay true-state (Item 4, TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY); grief for a dead ally is read from a body lying in reach, not from memory of a death (Item 4/5); a hero that loses sight of a held target ends the objective and does not search the last seen place (TCK-20261127-A-HERO-WHO-LOSES-SIGHT-OF-A-HELD-TARGET-SEARCHES-ITS-LAST-SEEN-PLACE).
- **The Campaign Episode's Deliberate-Attack Test Runs Only In The Slow Job**: `test_real_campaign_episode_makes_deliberate_attacks` carries no expected-failure mark since the scored brain decides attacks (TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA). It is a slow test, so the checks on a pull request do not run it; a loss of deliberate attacks there shows only in the slow run on main (`TCK-20261006-CAMPAIGN-EPISODE-COMBAT-TEST-RED-BECAUSE-NO-DELIBERATE-ATTACK-ONLY-OPPORTUNITY-ATTACKS`, still open for its last two criteria).
- **A Dead Body's Quest Project Ends While Its Quest Stays Open**: when a subject dies, every live project it holds ends `ABANDONED` with `ended_by` `ProjectEnd.DEATH` (divergence 2.226, STRAT-357), but a quest project's own `quest_status` is left as it was; the quest domain does not learn of the death through this path. No measured case: three gate worlds, s42, 5000 t, had 0 such quests still open (TCK-20261031-DEATH-CLOSES-NO-PROJECT). A passive HP death is also classified one tick after its `alive=False`, so its project end lags that tick (0 lag rows in the same run).

### 1.4 Commerce Limitations

- **Reputation-based shop discounts** — Previously unsupported. **Now implemented** as of TCK-20260619-E33D-REP-DISCOUNTS. Formula and mechanics: see `docs/mechanics/03_economic_laws.md §4.1`. Faction-scoped discounts remain out of scope (no per-faction reputation dict on `SocialComponent` — DEV-001).

### 1.5 Feature Flag Defaults (Phase 10 Rollout Gates)

Eight of the 11 Phase 10 feature flags in `src/domains/optimization/feature_flags.py` default to
`FeatureMode.OFF`. Three default to `FeatureMode.ON`: `ENABLE_COMBAT_ENGAGEMENT`
(`TCK-20260914-COMBAT-ENGAGEMENT-PERCEIVED-POWER`), `ENABLE_BELIEF_ASSIMILATION` and
`ENABLE_SOCIAL_COOPERATION` (both `TCK-20260824-ROLLOUT-FLAG-DECISIONS`, DEV-003). Each was
flipped deliberately, with its reason in the comment block at the flag's definition, and is
named in the allowlist of intended ON defaults in
`tests/integration/test_scenario_feature_flag_defaults.py`. The flags are:

- `ENABLE_WORLD_CAPABILITY_LAYER`
- `ENABLE_SELF_MODEL_COGNITION`
- `ENABLE_ADVENTURE_ROUTING`
- `ENABLE_COMBAT_ENGAGEMENT` (default ON)
- `ENABLE_BELIEF_ASSIMILATION` (default ON)
- `ENABLE_INFORMATION_INTENT_EXECUTION`
- `ENABLE_PROGRESSION_EVOLUTION`
- `ENABLE_SOCIAL_COOPERATION` (default ON)
- `ENABLE_WORLD_EMERGENCE`
- `ENABLE_LIFE_ARC_CAMPAIGNS`
- `ENABLE_ENHANCED_TRACE_EVENTS`

**Implication for balance and behavioural measurement:** Any scenario or test that needs to
measure behaviour gated behind one of these flags must explicitly enable the flag via the
`overrides` constructor argument or `FeatureFlagManager.set_flag_mode()`. The existing
`_build_kernel(enable_routing=True)` pattern in
`tests/integration/scenarios/test_balance_regression.py` is the canonical example.

**`ENABLE_ADVENTURE_ROUTING` no longer gates anything (as of
`TCK-20260811-DELETE-ADVENTURE-DECISION-PHASE`):** the phase it used to gate,
`adventure_decision` (`AdventureDecisionPhase`), was deleted from `src/engine/pipeline.py`'s
`refine()`. Its replacement, `AdventureGoalScorer` (`src/ai/goals/adventure_scorer.py`), is a
tier-5 `GoalScorer` that runs unconditionally as part of `StrategicIntelligenceSystem`'s
per-entity scoring — it does not read `ENABLE_ADVENTURE_ROUTING` or any other feature flag (see
`docs/parity_ledger/strategic_cognition.yaml` STRAT-252). The flag entry still exists in
`FeatureFlagManager` and remains default-`OFF` for backward compatibility with existing scenario
configs and tests that set it, but flipping it ON or OFF no longer changes any live behavior.
The other 10 flags in this list are unaffected and still gate real pipeline phases via
`run_phase(..., feature_flag=...)`.

**Do not change the default to `ON` without first re-running `tools/balance_measure.py`** on
the affected scenario (e.g. `urban_political`, seed 42, 100 ticks) to establish new baseline
constants, and updating the corresponding constants in `test_balance_regression.py`.

The sentinel test `test_adventure_routing_defaults_off()` in
`tests/integration/scenarios/test_balance_regression.py` guards the `ENABLE_ADVENTURE_ROUTING`
default. If you intentionally change the default to `ON`, that test will fail with an explicit
error message and instructions for updating the baseline.

Decision recorded in `docs/guidelines/intentional_divergences.md` § DEV-002
(TCK-20260627-P0A-ADVENTURE-FLAG).

- **A Refused Heirloom Is Destroyed**: the heirloom grant takes the chest path, which ignores a full bag (unreachable today: no act in the game makes an heirloom) (TCK-20261224-A-BODY-THAT-STARVES-LEAVES-ITS-HEIR-NOTHING-AND-GOODS-LEFT-AFTER-OLD-AGE-ARE-OUT-OF-REACH).
- **A New Home Storage Has Two Sizes**: it is room-checked as 32 slots and weight 200 and created as 16 and 50, so a first deposit over 50 weight would lose the excess; no act in the game deposits today. Ticket: `TCK-20261225-A-NEW-HOME-STORAGE-HAS-TWO-SIZES-SO-A-HEAVY-FIRST-DEPOSIT-LOSES-GOODS`.
- **A Death On The Tick Of Old Age Is Recorded As Old Age**: a body that reaches its maximum age on the same tick as a `DEFEAT`, a hazard or a starvation death is recorded `OLD_AGE`, because only `KILL` overrides it (ch01 wants the first sufficient cause). TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE.
- **A Paid Information Purchase Charges Nobody**: its source is a provider's body, not a building, so the service has no payee and debits nothing (divergence 2.217); the ledger row TOWN-182 still reads `verified`. Post-M1: `TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING`.
- **A Priced Question Destroys Its Coin When `ENABLE_INFORMATION_INTENT_EXECUTION` Is On**: the question debits the asker directly and no payee is credited, so the price leaves the world. The flag is off by default (one simulation-quality profile turns it on), and one shipped source (in `urban_political`) has a price, 5 gold. The per-tick coin check names the tick. Same ticket as above.

### 1.6 Gate worlds: fight supply
- **Urban gate worlds run out of fights by about t600.** In `urban_political`, the 4 `bandit_company` scouts are the only hostile bodies, and nothing replaces them: no creature module, lair, calamity or arrival rule. The world-clock and camp raids are retired (divergence 2.64, owner D70). Most bandits walk into hometown and die there by about t600. A bandit that stays on `bandit_road` after its first skirmish is never met again: in i1 s43 and s45 it sat about 45-70 tiles from every other body for the rest of the run, with no target-seeking goal. Perception, legality and permission never refused a fight (executed: the bandit spy, determinism-guarded against i1; `/mnt/data2/rpg-measure/urbanfights/spy_read.out` sha256 b1fe04a1). The road's only town-side bodies, the caravan guards, are lost to the road hazard by tick 5.
  - Urban is information only in the levelling bands until a fix lands.
  - Ticket: `TCK-20261204-URBAN-GATE-WORLDS-HAVE-TOO-FEW-FIGHTS-FOR-ANY-BODY-TO-REACH-LEVEL-3`.
  - Follow-ups, in the owner's order (#1045 7407915414):
    1. `TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`, then re-measure urban;
    2. `TCK-20261204-BANDITS-ROB-ROAD-TRAFFIC-AND-THE-TOWN-DEFENDS-ITS-ROAD-IF-URBAN-STILL-GOES-QUIET`;
    3. later, `TCK-20261204-BANDITS-RETURN-THROUGH-THEIR-OWN-ORIGINS`.

### 1.7 Gate worlds: escorts spawned on overlapping hazard tiles (fixed)
- **Fixed by `TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD`; kept as the record of the cause.**
  - The caravan escort (`merchant_caravan`, spawn region bandit_road) was drawn from bandit_road's whole rectangle. 9 of 30 escorts in the gate cells started on a tile another region owns by precedence:
    - 5 on hazardous tiles, lost to the hazard at t3-t5 even with bandit_road's hazard at 0 (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`): goblin_camp (hazard 3.0) s45 id 20 and s46 id 21 in crowded_frontier and frontier_living_world; old_mine (2.0) frontier_living_world s43 id 20;
    - 4 on trading_hometown tiles (hazard 0, so no early death): frontier_living_world and urban_political s42 ids 20 and 21.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_guard_trace_v2.log` sha256 7dc98309 and `chain_strip_occupants.log` sha256 94bc73bb.
  - The caravan now spawns in `trade_road_waystation`, a hazard-free 30x2 strip (40,58)-(69,59) inside bandit_road that no other region overlaps (module `bandit_road_trade_pressure`; recipe `merchant_caravan`). A compile-only check over the 7 composing worlds x seeds 42-46 found all 4 caravan bodies per cell in the strip, no other body, resource or building moved, and no escort off its own region.
  - Limit: the strip was chosen and checked against seeds 42-46 only. The other off-region bodies corpus-wide (238 of 1870 in that read, merchants and scouts among them) are not touched: a corpus-wide spawn-only-on-own-region rule needs a per-overlap audit.
  - The caravan bodies' start positions and the world state hashes moved in all 7 worlds; the corpus scores that moved are in 1.8.

### 1.8 Corpus scores moved by the caravan road fix
- **Four corpus grade scores move out of tolerance once bandit_road's hazard is 0** (`TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION`), because the caravan escorts now survive the road.
  - The four, with main 2dcceb49d / branch 71885a45f / anchor:
    - urban_political s42 200t SOCIAL: 38.98 / 29.29 / 37.31;
    - urban_political s123 1000t ECONOMY: 0.478 / 0.360 / 0.497;
    - frontier_living_world s123 200t COMBAT: 0.259 / 0.287 / 0.231;
    - frontier_living_world s123 200t NARRATIVE: 2.051 / 2.250 / 1.865.
  - Executed: `/mnt/data2/rpg-measure/caravanguards/chain_road_moves_read.log` sha256 bd8c96e4 (S9 #1045 7416705302).
  - They are known reds expiring 2026-12-31 (owner #1045 7417469589), re-measured and re-anchored by `TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED`.

### 1.9 Full project places
- **Adventure route, social contract and occupation change are left out at full places** unless the current project is one of theirs: their records are stored under another kind type, so they always need a new place (`TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS`). The stored project does not say which of them made it, so a contract goal can keep an adventure project going.
- **A weak goal can take over from an adventure, contract or occupation project**: the unlocked switch check compares raw scores across two score scales (`TCK-20261226-THE-SWITCH-CHECK-COMPARES-RAW-SCORES-ACROSS-TWO-SCORE-SCALES`).

## 2. Runtime / Performance Constraints

### 2.1 Execution Modes
- **Worker Parity**: While concurrency (Thread/Worker) is implemented, bit-identical parity vs original `src` is only officially ratified for the **Sequential** execution mode.

### 2.2 System Contention
- **Deterministic Resolution**: Contention for limited resources (e.g., two entities looting the same corpse) is resolved by deterministic registration order: the second takes what the first left. Complex social negotiation or "roll-off" logic is not yet implemented.
- **HTTP Admission Control — Single-Process Only**: Per-client HTTP admission control now exists (`src/api/admission_control.py`, `INFRA-378`), resolving the previously-unbounded "no rate limiting on the HTTP API surface" boundary this doc tracked. It is scoped to single-process in-memory state — there is no distributed/multi-worker-process rate-limit coordination. An operator running `src/api/server.py` behind multiple worker processes (e.g. `uvicorn --workers N`) gets independent per-process admission state, not a shared per-client limit across the whole deployment.

### 2.3 Phase Isolation Detection

**Isolation breaches in non-audit phases are only fully caught in `audit_mode=True`.**

The Kernel's `_guard_stability()` method computes the MD5 fingerprint (`AuthoritativeState.fingerprint()`, over selected state domains, not all fields; see §2.4) before read-only phases (Scheduling, Collection) and raises `ProtocolViolationError` on any mutation. This full check is **only active when `Kernel` is initialized with `audit_mode=True`** (used in certification scenarios — see `src/certification/harness.py`).

A **lightweight gross isolation guard** (`_guard_gross_isolation()`) runs unconditionally in standard (non-audit) mode. It checks only `len(state.entities)` and `state.tick` — two O(1) integer reads with negligible overhead on all hardware classes. This detects:
- Entity creation or deletion mid-phase (gross lifecycle violation)
- Tick number advancing outside the authoritative pipeline

It does **not** detect field-level mutations within existing entities (e.g., an HP change during Collection). Those require `audit_mode=True`.

**Summary of detection coverage by run mode:**

| Violation type | Standard mode | `audit_mode=True` |
|---|---|---|
| Entity count change mid-phase | Detected (lightweight guard) | Detected (full hash) |
| Tick advancement mid-phase | Detected (lightweight guard) | Detected (full hash) |
| Field-level mutation within entity | **Not detected** | Detected (full hash) |

Source: D09 Finding 5 (Risk 11/15). Ticket: TCK-20260627-P1G-STABILITY-GUARD.

### 2.4 Canonical State Hash Availability by Runtime Mode

`_phase_persistence()` in `src/engine/kernel.py` records a per-tick digest value under the payload
key `"hash"` of the `TICK_END` replay event. Whether that value is a real SHA-256 (the proof
digest, `flat-sha256-v14`; see `docs/engine/deterministic_execution.md`) or not computed (`null` with a
`digest_status`) depends on the active `GovernorPolicy`, and on `audit_mode`. Replays recorded before
`TCK-20261006-PERF-M1-KERNEL-DIGESTS-VIA-SCHEDULER` carry the string `"SKIPPED"` instead; see the `TICK_END` schema note in `deterministic_execution.md`:

Whether a tick's `TICK_END` carries a hash is the replay hash cadence (PERF-D5 amendment 2026-11-29, `TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE`; the full rule is in `deterministic_execution.md`, "When it is computed"). With the profile switch `replay_digest_every_tick` **off** (the default):

| RuntimeMode | `replay_richness` | `replay_allowed` | live run: TICK_END `hash` | `audit_mode` run: TICK_END `hash` |
|---|---|---|---|---|
| NORMAL, CONSTRAINED | "FULL" | True | `null` (`not_computed_cadence`) | SHA-256 at multiples of 100, else `null` (`not_computed_cadence`) |
| DEGRADED | "MINIMAL" | True | `null` (`not_computed_live_policy`) | as in NORMAL |
| SURVIVAL | "OFF" | False | no TICK_END event emitted | no TICK_END event emitted |

With the switch **on**, every tick in `NORMAL` and `CONSTRAINED` carries the SHA-256; `DEGRADED` carries it only under `audit_mode`.

**Limits of the cadence.**
- A live run has no intermediate hash; a killed live run has no end hash either. An `audit_mode` run first shows a divergence at the next multiple of 100 or at the end. Finding the tick means rerunning with the switch on, which works only if the divergence reproduces.
- A consumer of a `TICK_END` sequence must treat every `null` as "not computed", never as a match.
- The `RUN_START` event lives in the same bounded replay buffer as other events: with a one-item buffer (`max_replay_buffer_kb = 0`) it is evicted before the first chunk is written.
- `RUN_START` is emitted whenever the state is still at tick 0, so a first tick that raises before the tick advances would emit it again if the same kernel were ticked again.

The **final canonical hash** (`CanonicalHashScheduler.compute_digest` at the run-end boundary in `Kernel.shutdown()`)
is always computed regardless of mode — it is not gated on `replay_richness`. A clean shutdown records it (`ShutdownResult.final_hash`, and the run manifest `state_hash` when the run has an artifact repository and a run id).

**Limit (`TCK-20261124-THE-PER-TICK-REPLAY-DIGEST-WALKS-THE-WHOLE-STATE-EVERY-TICK`): the per-tick digest memoizes the strategic and social strata.** With `replay_digest_every_tick` on, the kernel's per-tick replay digest reuses the canonical dict of a strategic or social component it has already built (`CanonicalFragmentMemo`). A component whose container (a dict, list or set inside the frozen record) is mutated in place keeps its old dict for as long as that component object lives, so that change is invisible to the per-tick digest. No such write exists in `src/` today (an AST scan of every write to a field of the two components found none); the rule that components are rebuilt with `replace()` is the first guard. Under `audit_mode` with the switch on the kernel also runs `CanonicalFragmentMemo.audit()` every `CANONICAL_MEMO_AUDIT_PERIOD` ticks (100) and raises `ProtocolViolationError` on a stale entry, so the write is detected within that many ticks; outside `audit_mode` it is not detected, and a component mutated in place and replaced within one period is not seen. The final digest, and the cadence digests of a run with the switch off, are taken without the memo argument.

#### Lightweight fingerprint (`StateFingerprinter`)

In all modes where `replay_allowed = True` (NORMAL, CONSTRAINED, DEGRADED), the
`REFINED_UPDATE` event includes a `"fingerprint"` key populated by
`AuthoritativeState.fingerprint()` → `StateFingerprinter.get_fingerprint()`.

This fingerprint covers the following domains:

- Entity identity, position, HP, gold, readiness, lifecycle, skills, inventory, bonds, reputation
- Full per-entity strategic state (projects, blockers, leads, directives, concerns, contracts, boredom)
- Global resources, resource nodes, regions, local scars, groups, macro world state

The fingerprint uses **MD5** (not SHA-256). It is a broad-coverage dirty signal, not a
cryptographic determinism proof. It is the primary per-tick observability signal wherever the canonical
hash is not computed (every tick outside the cadence, and DEGRADED mode).

**Fields present in `CanonicalStateHasher` but absent from `StateFingerprinter`:**
buildings, corpses, ground\_items, chests, home\_storage, camps, blocked\_tiles, town\_tiles,
building\_tiles, periodic\_due\_ticks, work\_debt, rng\_checkpoint.

Divergences in those domains are not captured by the fingerprint. The canonical SHA-256
remains the authoritative determinism proof for complete state verification.

Source: D09 Finding 6 (Risk 8/15). Ticket: TCK-20260627-P2F-CANON-HASH-DOC.

#### Run-level `verification_level` label

The conditional gates described above (the Tier-2 `audit_mode` fingerprint gate in §2.3
and the DEGRADED/SURVIVAL canonical-hash gate above) remain deliberately conditional —
they are not made unconditionally always-on. Instead, a run's outputs carry an explicit,
truthful `verification_level` label so a consumer of the run's results knows whether the run
stayed throughout in the modes that allow the strongest per-tick evidence (it does not say that a hash was recorded at every tick: that is the cadence above).

`RuntimeStatus.max_mode_reached` (`src/engine/runtime_status.py`) tracks the **worst**
`RuntimeMode` reached at any point during the run — updated unconditionally inside
`RuntimeStatus.reset_dwell()`, so it is independent of the replay stream and correctly
covers SURVIVAL mode (which emits no `TICK_END` events at all) as well as a run that
dipped into DEGRADED and later recovered to NORMAL before shutdown.

At shutdown, `Kernel.shutdown()` derives:

```
verification_level = "REDUCED" if max_mode_reached >= RuntimeMode.DEGRADED else "FULL"
```

This value is cumulative, not instantaneous — a run that recovered to NORMAL by the time
`shutdown()` is called still reports `"REDUCED"` if it ever touched DEGRADED or SURVIVAL.
It surfaces in three places:

- `ShutdownResult.verification_level` (`src/core/lifecycle.py`)
- `RunManifest.verification_level` (`src/observability/reporting/artifact_repository.py`),
  written to `run_manifest.json`
- `run_report.json` / `run_report.md`'s `metadata.verification_level` key
  (`src/observability/reporting/run_report.py`)

Ticket: TCK-20260817-DETERMINISM-VERIFICATION-GAP-EPIC. Parity ledger: INFRA-363.

## 3. Tooling / Observability
- **Metric Granularity**: Some runtime signals (e.g., per-entity strategic bandwidth) are visible in the engine but not yet exported to the external Prometheus/Grafana baseline.
- **The older event extractor still hides a hit behind a heal**: with `ENABLE_PUSH_EVENT_SHAPERS` or `_AGENCY` off, combat and `commitment_abandoned` events come from state differences, so a heal or the land's drain on the tick of a hit changes or drops them. With `ENABLE_PUSH_EVENT_SHAPERS` off, a non-lethal blow on the tick a body dies of old age may also be reported as lethal. The default (ON) path reads the tick's hits. Ticket: `TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM`.
- **Two attackers on one body in one tick: some readers name only the last**: the review record and the cause record read the merged `attacker_id`; `combat_damage` has one row each. Ticket: `TCK-20261225-TWO-ATTACKERS-ON-ONE-BODY-IN-ONE-TICK-ONLY-THE-LAST-IS-NAMED`.

## 4. Combat
- **A body enclosed by its own side counts as walled in**: with every tile beside it taken it has no way out and fights, even where a friend could have stepped aside.
- **A flight does not weigh the land it ends on**: the point may lie in a dangerous region.
- **A fleeing body may leave its home land, and nothing pulls it back**: regions do not contain a flight or a wander, and a body with no home range returns only if its own goals take it there.
- **A body outside its home range can only move to a point inside its range, or hold, when it flees or wanders**: every point outside the range is refused. Nothing live today has a home range radius.
- **The stored target of a held chase can be some ticks old**: while the chaser's readiness bar fills (after each blow), or at a reduced level of detail, the held move is not scheduled and `navigation.target` keeps the tile the quarry stood on. Movement follows the living quarry and an arrived chase wakes the brain, so the chaser is not misled; other readers of the stored field see the old tile (`TCK-20261225-A-HELD-CHASES-STORED-NAVIGATION-TARGET-IS-ONLY-REFRESHED-WHEN-THE-BRAIN-IS-ASKED`).
- **A shop that refuses a purchase is not remembered**: the buyer may go back to it at once (`TCK-20261226-A-REFUSED-PURCHASE-IS-REMEMBERED-AGAINST-THAT-SHOP`).
- **A save made before the retired blockers keeps them**: blockers for a failed node, an empty shop stock or an empty shop purse are no longer filed, and old ones are not cleaned up.
- **A walk that loops can suspend the fight it belongs to**: `oscillation_count >= 3` or `wait_count >= 5` files a congestion blocker, and the `resolve_blocker` goal it raises can outrank `combat_engage` and suspend that project (executed on the scored-brain branch, not on main). Ticket: `TCK-20261225-A-CHASER-THAT-STEPS-ROUND-A-BODY-STEPS-AWAY-FROM-ITS-QUARRY`.
- **A hunter beside its quarry can step out of contact**: when the quarry takes the tile the hunter was stepping to, the sidestep moves the hunter off orthogonal contact, and the brain answers only after the held move ends, when the quarry may be gone. Ticket: `TCK-20261225-A-HUNTER-WHOSE-QUARRY-TAKES-ITS-STEP-MOVES-OUT-OF-CONTACT`.
- **A fight record alone does not mark a body dirty**: an attacker whose only change in a tick is its `CombatComponent.fight_record` (the blow is routed to it through `EntityUpdate.fight_blows`, with no CombatUpdate) is not in the pre-apply dirty set, so the `audit_dirty_set` check (`AuthoritativeState.validate_dirty_set`; off by default) would flag it, as it would a readiness-only change. The checkpoint and the proof digest read no dirty set and hold the record (inspected; TCK-20261203-A-BODY-GAINS-XP-FOR-SURVIVING-A-FIGHT-AND-KILL-XP-READS-PROPERTIES-NOT-ROLES, `tests/unit/engine/test_fight_record.py::test_a_record_on_a_body_in_no_dirty_set_survives_a_checkpoint_round_trip_and_is_in_the_digest`).
- **A gather interrupted loses all its progress**: an interruption loses all gather progress, and a longer gather meets more of them.
- **Ordinary attack wears no defender armour**: the defender's `HEAD`, `TORSO` and `LEGS` durability does not change on a landed ordinary attack (executed, `0.0` per slot), where ch02 section 3 states -0.5. Ticket: `TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS-THE-DEFENDERS-ARMOUR`.
- **A status effect does not end at its `expires_tick`**: nothing reads the field, and only an explicit `effects_remove` takes an effect off a body through an update. The only effects play creates are the body states (`injured`), which their own rule ends by measure and which leave `expires_tick` at -1; an effect from any other writer would stay for ever (by reading; `TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW`).
- **A body loaded hurt from an older checkpoint is not slowed until its health next changes**: body states are settled where health is committed and at world compile, not at load (`TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS`).
- **One blow from a person does not injure a small plant eater**: a blow of a quarter of max HP or more also wounds, and a wound takes `int(severity x 10)` off max HP until it has healed, so the health share after a blow is higher than the HP lost alone suggests. A healthy small plant eater (20 HP) hit once by a person is at 13 of 17 (76 %), not injured; hit once by a wolf it is at 11 of 16 (69 %), injured (`TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS`). A heavy wound lowers the maximum, so the share reads a little better than the hurt was.
- **A guard mends only after earning**: it starts with exactly the 20 coins it keeps back.
- **Wear stays with the slot**: until every thing has its own wear, a new thing in a worn slot is as worn, and mending a cheap thing mends the slot for the next.
- **A smith serves any number at once**: while one body is mending, nobody else is refused there.

---
*Last updated: 2026-08-19.*
