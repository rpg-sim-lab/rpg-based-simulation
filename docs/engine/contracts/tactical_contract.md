---
status: active
layer: engine
authority: P1
audience: developer
---

# Bounded Tactical Engagement Contract

This document defines the authoritative logic for local tactical decisions in the `src` engine.

## 1. Tactical Evaluation Boundary
Tactical decisions are triggered when an entity is `active` and `alive`. **`readiness >= 100` is NOT a
precondition for tactical evaluation** — cognition (the `ENTITY_BRAIN` work item, which runs
`TacticalDecisionSystem.evaluate_entity_intent()`) is explicitly readiness-exempt by design ("Action
Readiness Law, COMB-266", `src/engine/scheduler.py`); it consumes 0 readiness and is instead gated by
the `strategic_intelligence` cadence (default: every tick). The `readiness >= 100` gate applies only to
committing the *result* of a tactical decision — `ENTITY_ACT` / `ENTITY_MOVE` — not to evaluating one.
AI logic is bounded to **Local Visibility** (Default radius: 10.0 tiles) and must not consult long-horizon strategic data.

## 2. One Comparison and Target Selection (GAP-T01)
A tactical turn is one comparison: flight or keeping away, the strikes, eating here and carrying on the current project each bid once, and the highest wins, the held action getting a head start. The law is Mechanics Bible chapter 04, "One comparison"; the numbers are in `decision_settings`.

A body may be struck only if the pair is permitted to fight, and a body that could eat the subject only once the subject has lost health to it in the open fight or can overcome it. The defence strike is aimed at one body: the highest standing present (engaged, then closing; a near body only if it is the chosen target); then in reach now, the chosen target, the larger strike weight, the body a held strike names; then, between equals, `target_score()`, and last distance and id. `target_score()` orders:

1. **Adjacent** before not adjacent.
2. **Hit the subject** within 10 ticks, before not.
3. **Known attacker of an ally** the subject holds a danger report on.
4. **Group Focus-Fire Bias**: the group's `shared_target_id`, by the entity's trust in the group leader (`VANGUARD` roles bias further).
5. **Lowest visible HP fraction** (`hp / max_hp`).
6. **Closest Distance** (pressure-scaled by territory and duty pressure).
7. **Lowest Entity ID**.

The perceived band of a threat (`judge_power`, Logic ID COMB-316; the rule text lives in the conflict-combat world rules, "the one appraisal", and Bible chapter 04 section 13) enters through the strike weight and the danger reading, not through this key.

The former helper `select_best_target()` (a literal port of the legacy `SelectTarget`, called by no production path) is deleted (`TCK-20261122-EVERY-CAN-I-WIN-JUDGEMENT-GOES-THROUGH-ONE-POWER-SEAM`).

## 3. Engagement & Pursuit Rules (GAP-T02/T04)
- **Holding a choice**: there is no stickiness radius and no current-target bonus in the target order. The held action gets a head start in the comparison, and counts as held only while a body it names is perceived.
- **Back to the brain**: a resolved attack or skill, hit or miss, returns the body to its brain (a swing still waiting on readiness does not).
- **Pursuit**: If a target is outside combat range but within visibility, the entity sets its navigation target to the target's current position. Tactical re-evaluation itself is cadence-gated (`SystemCadence.strategic_intelligence`, default every ~10 ticks); movement execution runs every tick and, while a real `target_id` is active in the entity's own task payload, re-derives the live target position each tick rather than walking to a stale snapshot from the last tactical decision (`TCK-20260809-COMBAT-PURSUIT-PER-TICK-TRACE`). This live-retargeting logic is centralized in `MovementCandidateSelector.resolve_live_tracking_target()` (`src/engine/candidate_selector.py`) and is applied at **all four** real places a stale `navigation.target`/`payload["target_position"]` snapshot can otherwise leak through unrefreshed: `MovementPhase.route_movement_intent()`'s own per-entity movement step, `MovementCandidateSelector.select()`'s own, separate movement-candidacy gate (which has its own independent "already at target" check and, pre-fix, silently excluded a pursuer that had "arrived" at a stale snapshot from candidacy before `route_movement_intent`'s live-retarget logic ever got a chance to run for it), and both real `ENTITY_MOVE` work-item dispatchers (`src/engine/executor.py`, `src/engine/worker_logic.py`'s `default_simulation_worker`) — both of which re-emit `NavigationUpdate(target_set=...)` from the same static `task.payload["target_position"]` snapshot every tick a pursuit task is scheduled, which `route_movement_intent`'s own `has_fresh_decision` check (`target_set is not None`) misreads as a genuine new tactical decision, silently defeating its own live-retarget fallback (`TCK-20260810-COMBAT-PURSUIT-STALE-TARGET-SNAPSHOT-NEVER-RETARGETS`). Confirmed via live corpus trace: two mutually-pursuing entities were frozen at a fixed Manhattan distance for 990+ consecutive ticks despite `TCK-20260809-COMBAT-PURSUIT-PER-TICK-TRACE`'s own fix already being merged, because that fix's own retargeting logic never actually engaged for them. With that gap closed, the same specific pair still does not converge — it enters a real, deterministic diagonal-orbit deadlock instead, a known, disclosed, low-prevalence limitation of `NavigationSystem.get_next_step()`'s own single-axis stepping — see `docs/engine/known_limitations.md` §1.1 (`TCK-20260810-NAVIGATION-SINGLE-AXIS-STEPPING-DIAGONAL-PURSUIT-DEADLOCK`) for the full mechanism and real, measured corpus prevalence.

**Pursuit completion (`TCK-20261005-ENTITIES-ARRIVE-ADJACENT-TO-A-LIVE-TARGET-AND-STILL-NEVER-ATTACK`).** A pursuit
`ENTITY_MOVE` (movement mode `PURSUE`, `payload["target_id"]` set) **ends when the live target is within the entity's attack
reach** (Manhattan; a melee entity needs distance 1; no weather multiplier, legality still arbitrates the attack itself).
Both `ENTITY_MOVE` dispatchers (`executor.py`, `worker_logic.py`, via
`MovementCandidateSelector.tracked_move_complete`) then emit `tracked_move_completion_update`: the task returns to the idle
encoding (`ENTITY_ACT` with an empty payload, which the scheduler reclassifies as a brain tick) **and the navigation target is
cleared**, because movement is driven by `navigation.target`. Before this nothing ended a pursuit move, so under the Sticky-Task
Law (`docs/engine/kernel.md`) the decision pass was never re-run and an entity adjacent to a live target at full readiness never
chose `ATTACK`. The same condition covers every entity-tracking combat move, keyed on (movement mode, payload `reason`): `PURSUE`, `INTERCEPT`,
`REPOSITION` with reason `BRACKETING`, and `RETREAT` with reason `KITING`. **A dead, inactive or missing target ends all four**
(`TCK-20261005-BRACKETING-REPOSITION-MOVES-ARE-EXCLUDED-FROM-THE-PURSUIT-COMPLETION-CONDITION`; measured: one `PURSUE` held 986 ticks
by a live entity after its target died at tick 4); the in-reach end applies to all but kiting, which intends to hold range. A group guard
move ends under the same dead-target rule (`TCK-20261006-GROUP-GUARD-OBLIGATION-MOVE-OUTLIVES-ITS-LEADER`): `GUARD` with reason
`CONTRACT_OBLIGATION_GUARD` (a hireling guarding its leader) also ends when the mover no longer shares the leader's group, and `GUARD`
with reason `GUARDING_ALLY` ends only when the ally is dead, inactive or gone; neither ends on reach, and a leader merely pausing between
interactions does not end the obligation (INTERACT runs have gaps of up to 11 ticks). **`BRACKETING` is de-facto pursuit** (`TCK-20261006-LIVE-TRACKING-TARGET-HELPER-IGNORES-MOVEMENT-MODE`, planner ruling 2026-10-06): the
flank tile `bracket_pos` gates whether the move is issued (walkable, not the current tile) and is the destination on the issuing tick only; from
the next tick `MovementCandidateSelector.resolve_live_tracking_target` replaces it with the live position of `payload["target_id"]`, and
a comment at `pipeline_phases/movement.py:242-243` names `BRACKETING` among the entity-tracking modes. It is left that way on purpose: a flank tile is one step past
the target, so a diagonal flank is Manhattan distance 2, outside a melee entity's reach of 1, and since arriving never ends a move a
fixed-point `BRACKETING` move would hold at the tile. Cover-seeking moves also carry a `target_id` and keep
their own lifecycle while that entity lives. **Any held move that names an entity, tracked or not, ends when that entity is dead,
inactive or gone** (divergence 2.273). By the same helper a `SEEK_COVER` move would head toward its threat, which is latent (0 corpus moves) and parked as
`TCK-20261006-SEEK-COVER-LIVE-TRACKED-TOWARD-ITS-THREAT-LATENT-TRIGGER`. The idle
entity is then decided at its next brain cadence (`strategic_intelligence`, 10 ticks); that wait is not changed here.
**The completion also stops the walk in the same tick** (`TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED`):
`MovementPhase.route_movement_intent` skips an entity whose update carries `navigation.target_clear` with no new target, because it
reads the tick-start target and would otherwise step the entity once more, off the adjacency it had just reached. Melee adjacency is
orthogonal (Manhattan <= 1, world rule MOV-07), so a diagonal pair is out of reach and closes by one orthogonal step; a held blow
that returns `OUT_OF_RANGE` ends its task so the brain re-decides (the tactical pass pursues whenever an attack is not legal). The first strike of a
diagonal pair lands within two brain cadences (20 ticks): one to decide the pursuit, one to decide the attack. Strategy does
not write a navigation point for an entity-typed objective (`ObjectiveState.target_entity_id`): the redirection writers in
`intelligence.py` and `redirection.py` leave the point unset and tactics resolve the live position.

## 4. Retreat & Disengage Rules (GAP-T03)
- **No threshold and no separate retreat branch**: fleeing (`FLEE_THREAT`) or keeping away (`KEEP_DISTANCE`) happens when its bid wins the comparison (§2; divergence 2.295). The low-health, panic and safety-disposition retreats are deleted.
- **Destination**: away from the threats, clamped into the world's extent, not into the current region (the retreat destination law, one perception radius of 10 beyond itself; a blocked point gives the nearest open tile within 3; then half the step). If there is no such point, it heads for the centre of its own `strategic.home_region_id` region when set; otherwise there is no way out, and the comparison counts that. Every candidate must lie inside the body's home range when it has one (refused, not clamped) and must not start toward a nearest threat, because threats on several sides can sum to a direction past the closest one. A body off the world, or a world with no declared region, has no open-ground point. The destination is never a sentinel coordinate (World Rules `MOV-01`, `LOC-01`, `LOC-03`, `MOV-03`; divergence 2.66).
- **A held flight ends on arriving (divergence 2.113, 2.254)**: a held `ENTITY_MOVE` runs no brain, so `MovementCandidateSelector.arrived_in_area` ends a step away (`KEEP_DISTANCE`, `FLEE_THREAT`) within one whole tile of its stored point (a point that is the subject's own tile ends at once); the body is then idle and decides on its brain cadence. A flight still short of its point is held, unless a hit wakes it (§5).
- **The retreat goal bids the same flight**: the strategic COMBAT_RETREAT goal scores what flight wins the comparison at, and nothing when a strike wins or nothing is worth starting. A retreat project takes no step of its own while there is danger.

## 5. Anti-Stalemate Rules (GAP-T05)
- **Deadlock Detection** (divergence 2.361): a chase (pursuit, intercept, bracketing) counts the decisions since it was last nearer to its quarry than ever before, in `TaskComponent.approach` (`nearest`, `no_gain`). A new nearest distance sets the count to 0; a decision taken in reach, or nearer than the last one, counts nothing; any other closing decision adds 1, plus `stalemate_back_and_forth_weight` when the body has stepped since its last decision and stands on a tile of its last four (a body that has not stepped is not going back and forth; only a pursuit remembers those tiles). The count is of decisions, not ticks: every extra wake spends it faster.
- **Trigger**: If the count exceeds `stalemate_no_gain_limit` (`data/content/movement/pursuit_settings.yaml`), the entity forces a `STALEMATE_BREAK`. The count is keyed by the quarry and ends with the memory: a new quarry starts at 0, and a blow, a wait, a kiting move or another task drops it. The breaker runs only after a strike has won the comparison, and never fires while the target is adjacent (CONFLICT-04: a pair trading blows is not a stalemate).
- **End**: the breaking step is a held `ENTITY_MOVE` with no `target_id` and no arrival rule of its own, so it ends within one tile of its `target_position` and the brain decides again (divergence 2.274).
- **Hold between blows (CONFLICT-04)**: in swing reach of the target with only readiness missing, the decision is a held blow (`ATTACK`, or `SKILL` when the choice of Mechanics ch02 §5.5 picks one; payload reason `HOLD_BETWEEN_BLOWS`), never a `PURSUE` step. While held the entity is a non-brain item (scheduler readiness gate) until the swing resolves, a hit wakes it, or the task is released (`OUT_OF_RANGE`, `TARGET_INCAPACITATED`).
- **Held pursuit re-decided, approach that does not close (divergence 2.270)**: a holder of an entity-tracking move is woken every `redecide_cadence_ticks` (`data/content/movement/pursuit_settings.yaml`). When the recorded approach (`TaskComponent.approach`) has not closed and the perceived quarry is in motion and not moving away, a seeded draw weighted by bravery chooses between the next step and a one-decision `HOLD` (`AWAIT_QUARRY`). Mechanics ch04.
- **Notice and decide (owner decision 32)**: `DeterministicScheduler` wakes the brain of an entity that holds no action and has a perceived hostile it is not engaged with within its attack reach (orthogonally adjacent for melee; divergence 2.270), on every `ADJACENCY_WAKE_COOLDOWN` (2) ticks, staggered by id. The woken brain runs the comparison of §2; there is no separate answer by posture.
- **Wakes of a fight**: a hit that took health wakes the body on the next tick (not a sleeper, nor one already holding a strike on an attacker); an engagement the strategic pass started wakes it on the next tick (not a sleeper, nor a held shift); a held strike left with no task wakes it where it is in reach of its subject, where the subject stepped on the previous tick from a tile in reach (so a hunter which reaches its quarry strikes or goes on, also when the quarry walks off as the pursuit ends), or where it stepped on the previous tick itself, unless the router last refused a swing; a held chase (pursuit, intercept, bracketing) wakes on the tick after a step, its own or the quarry's, has brought the living, perceived quarry into attack reach and line of sight (2.362; the change only, so reach that lasts costs no further brain turn). A body with a running action is woken by none of these but by its own list (`busy_wakes`, `src.engine.action_wake`; `kernel.md`); woken, going on is weighed as carry on with the action's head start.
- **A decided walk**: a walk that won the comparison is held as `CARRY_ON_DECIDED` with the ids of the hostiles weighed. It gets a brain turn on the need-wake cadence.
- **Chokepoint hold (COMB-015)**: a VANGUARD standing on an identified chokepoint (a one-tile wall gap) whose target is within 5 tiles but beyond its reach holds: movement mode `HOLD` (speed multiplier 0) plus an `ENTITY_ACT` `HOLD` with reason `HOLD_CHOKEPOINT`. The router treats the action as a typed no-op success and the actions phase ends its task like a survival action, so the brain re-decides on its next cadence. Keeping the payload would keep the holder off the brain for good. The tile is held by the CLEARED TARGET, not by the speed multiplier (the legality price clamps a factor of 0 to 0.1, so HOLD alone only prices a step at ten times): every typed wait (this hold, `AWAIT_QUARRY`) carries `target_clear` in the same update that sets HOLD, and the movement layer takes no step from a target that update clears (next item). The HOLD mode itself stays until the subject's next decision that SETS A WALK; that decision resets it to `WANDER` (the `NavigationComponent` default) at every writer of a mode-less navigation target, through one helper (`hold_mode.hold_reset_kwargs`), and a collapse's HOLD ends when its sleep ends. A killing blow ends its own task in the kill tick, so a kill's HOLD ends like a wait's, at the next walk decision. A reset never ends a HOLD while an action task is live; stated limit: the predicate is "an action task is live", not "THE task that entered the HOLD is live": the state does not store which task entered the HOLD. It errs toward keeping HOLD: a typed-wait HOLD that persists while the subject has since started an unrelated live action (e.g. an ATTACK) is not reset by a walk decision until that action ends. That is the safe direction (it never makes a walk cheaper than today), and it costs at most the time until that action ends. (`TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP`, divergence 2.206).
- **Movement layer (CONFLICT-04)**: `MovementCandidateSelector.movement_target` (shared by `select` and the movement phase) returns no target for an entity with an engaged, perceived, hostile entity orthogonally adjacent unless this tick's update sets a target together with an `ENTITY_MOVE` task update (a decision: flight, keeping away, a declared ability). The exception is a held `CARRY_ON_DECIDED` walk, which steps past the hostiles that decision weighed. A stored target (a held move, an idle walk the strategic pass seeded) and the executor's bare per-tick reaffirm take no step. The hostility test is `hostility.perceived_hostile`, the one the tactical pass builds its hostiles with, and engaged means either names the other as its target (`hostility.is_engaged`). Adjacency to a hostile that is not engaged is unchanged. The same returns no target for an entity whose pending update clears the stored target and sets none (`navigation.target_clear`: a typed wait, an ATTACK or SKILL emission, a kill, a collapse): the movement phase reads the tick-start entity, which still carries the target the update is removing, so without this the decision's own tick walked it (`TCK-20261111-A-HOLD-MODE-MOVE-STILL-TAKES-A-STEP`).
- **Behavior**: A different semantic from Retreat: a `WANDER` to a seeded (`DeterministicRNG`, `Domain.TACTICAL`, scoped by tick and entity id), nearby (half-width 5) point clamped into the world and inside the home range (`wander_destination`). A body off the world holds position.

## 6. Known Exclusions
- **Group Coordination**: Entities currently act as individuals (group coordination not yet implemented).
- **Cover Seeking**: Static obstacle awareness is currently unsupported.
- **Kiting**: Ranged entities do not yet attempt to maintain maximum distance.

## 7. Objective Target Resolution (TCK-20260807-TOWN-RETURN-TARGET-RESOLUTION-BUG)

`TacticalDecisionSystem._resolve_target_position(state, obj)` turns a `reach_location`
objective's `target` field into a concrete world position for the Pillar 5.1 arrival-dispatch
branch (`evaluate_entity_intent`). Resolution order:

1. **Int-castable `target`**: looked up first against `state.resource_nodes`, then
   `state.buildings`. A match also yields `node_id`/`building_id`, which drive the
   INTERACT/EAT/REST arrival-dispatch branches once the entity reaches the position.
2. **Stringified coordinate `target`** (e.g. `"(3.0, 4.0)"`): parsed via `ast.literal_eval`.
3. **`target_position` fallback**: if neither above yields a position, falls back to the
   objective's own `target_position` field (set at objective-creation time from the winning
   `GoalScore.target_pos` — see `evaluate_strategic_intent()`'s `ObjectiveState(...)`
   construction). This exists because some scorers (`TownScorer`, `RecoverScorer`'s rest-where-you-stand
   case, `ResolveBlockerScorer`'s blocker-id case) set `target_id` to a value
   that never parses under (1) or (2) — e.g. `TownScorer`'s literal `"town_center"` — even though
   the real target position was already known and carried on `target_position` all along.
   Mirrors `StrategicIntelligenceSystem._resolve_active_objective()`'s own "detour" case, which
   already prefers `target_position` this same way.

**A finished objective gives no direction (`TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT`).**
A `RESOLVED` or `FAILED` objective resolves to no position, so steps 1-3 and the typed entity target do not apply to it
(law and limits: `docs/mechanics/04_strategic_cognition.md` §1).

**Typed entity target (`TCK-20261002-COMBAT-OBJECTIVE-TARGETS-ENTITY-VIA-FIXED-POINT-AND-NEVER-TERMINATES`).**
When `obj.target_entity_id` is set, resolution **precedes** steps 1-3 and replaces them: the position is the
live entity's `navigation.position` from `state.entities`; a dead or missing entity yields
`(None, None, None)` with **no** `target_position` fallback (the snapshot is exactly the stale value the
typed field exists to avoid, and the int-cast in step 1 could resolve an entity id equal to a node or
building id to the wrong place). The strategic pass ends such an objective
(`StrategicIntelligenceSystem._entity_target_outcome`): target dead -> objective `RESOLVED`, project
`COMPLETED`; target gone from state or beyond `ENTITY_TARGET_PERCEPTION_RADIUS` (10, Manhattan) -> objective
`FAILED`, project `ABANDONED`. Every objective without the field takes steps 1-3 unchanged. In the live
tree a combat objective is `defeat_enemy`, which neither pursuit branch handles (engagement is the hostile
branch), so the typed resolve is exercised by `reach_location` objectives that carry the field, such as a
resumed `COMBAT_ENGAGE` committed intention.

**Node 3 never yields `node_id`/`building_id`** — an objective resolved only via the
`target_position` fallback still navigates to the position, but arrival dispatches to a bare
idle `EntityUpdate` rather than INTERACT/EAT/REST (no ID to act on). This is accepted, disclosed
scope for this ticket: it fixes "does the entity ever navigate there," not "what happens once it
arrives" — extending arrival-dispatch for `TOWN_RETURN`/`RECOVER`/`RESOLVE_BLOCKER` project kinds
(mirroring the `GUILD` kind's own dedicated `GuildVisitPhase`,
`TCK-20260807-QUEST-GUILDACTION-DEAD-WIRING`) is a separate, not-yet-filed follow-up.

**Note (`TCK-20260824-TOWN-CENTER-POINTER-FIX`):** As of this ticket, `WorldCompiler.compile()`
sets `state.town_center` to a real compiled value (the centroid of the first `type=="town"`
region in declaration order — see `docs/world/compiler_contract.md` step 2a and
`docs/mechanics/06_worldbuilding_foundation.md` § Town Center Derivation) rather than always
leaving it at the `(0.0, 0.0)` dataclass default. Nothing above this note asserted anything
factually false under the old behavior, but the examples and resolution logic in this section
should now be read as describing a real-value world, not a `(0,0)`-only one.

## 8. Wound/Scar Tactical Signals (TCK-20260824-TACTICAL-WOUND-SCAR-WIRING)

`evaluate_entity_intent` reads the structured wound/scar penalty aggregates already exposed by
`WoundService` (never re-deriving them) as additional, strictly additive OR-conditions layered on
top of the existing `hp_percent`/`hp_ratio` checks in this contract's §4 and §6:

- **Cover-seeking/retreat gate** (`tactical.py:483-494`): fires independently of `hp_percent` when
  summed active-wound penalties (`WoundService.get_wound_stat_penalties(...)`) reach `>= 9.0`
  (equivalent to a single wound at `severity >= 0.6`). Separately, the gate's own `hp_percent`
  threshold is raised by `0.01` per aggregate scar-penalty point
  (`WoundService.get_scar_stat_penalties(...)` summed), capped at `+0.10`.
- **Guarding logic, PROTECTOR role** (`tactical.py:542-582`): an ally (or the group leader)
  qualifies as guard-priority when combined wound+scar distress reaches `>= 5.0` (equivalent to a
  single wound at `severity >= 0.4`), alongside the existing `hp_ratio < 0.8` (leader) /
  `< 0.7` (other allies) checks.

Both are pure read-only decision signals over already-committed authoritative wound/scar state —
they do not create, heal, or otherwise mutate any `WoundState`/`ScarState`. For zero-wound/
zero-scar entities both reduce to exactly the pre-ticket `hp_percent`/`hp_ratio`-only behavior.
See `docs/mechanics/02_combat_laws.md` § 5 for the full formula derivation and
`docs/parity_ledger/combat_movement.yaml` for parity status.
