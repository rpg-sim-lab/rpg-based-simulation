---
status: active
layer: combat
authority: P1
audience: developer
---

# Combat and Movement Overhaul: Authoritative Specification

This document serves as the final, consolidated rulebook for the Combat and Movement system overhaul. It aggregates all rules, mechanics, and implementation standards established across Milestones 1 through 7.

---

## 1. Spatial and Timing Model

### Distance Metric
- **Manhattan Distance**: All distance checks (weapon range, vision, movement) use $L_1$ distance ($|x_1 - x_2| + |y_1 - y_2|$).
- **Orthogonal Adjacency**: Adjacency is strictly defined as cardinal neighbors (Up, Down, Left, Right). Diagonal movement and adjacency are not supported.

### Timing and Readiness
- **World-Time vs. Internal Readiness**: The simulation clock progresses in discrete "Ticks". Each entity has a `readiness` (derived from their speed `spd`) that determines when they are allowed to propose an action.
- **Speed as Tempo**: Higher speed translates to shorter intervals between moves, effectively giving fast entities "double turns" relative to slower ones.

---

## 2. Combat Interaction

### Engagement State
- **Orthogonal Engagement**: An entity is considered "engaged" if it is orthogonally adjacent to one or more hostiles.
- **Engagement Stickiness**: AI evaluators apply a utility bonus (`STICKINESS_UTILITY_BONUS`) to prioritize the current target, preventing unnecessary target jitter.

### Opportunity Attacks (OA)
- **Trigger**: Any movement from an engaged tile to a position NOT adjacent to the same hostile triggers an Opportunity Attack.
- **Constraint**: OAs are free attacks executed by the engine, not requiring readiness from the attacker.

### Anti-Stalemate Logic
- **Oscillation Detection**: The system tracks the recent position history. If a two-tile oscillation (A -> B -> A -> B) is detected, the AI is forced to break the loop or the engine intervenes.

---

## 3. Movement and Congestion

### Intention-Driven Movement
- **MovementIntention**: Every move must carry an intention (e.g., `RETREAT`, `PURSUIT`, `GUARD`).
- **Claiming an empty tile**: the mover that started towards it first claims the tile (earlier by the ticks it has waited, at most 5; between equals the lower `entity_id`; Mechanics Bible, Combat Laws, "Who gets a contested tile"), and a later one of equal priority is refused it for that tick at no cost. The movement intention gives no priority.
- **Priority Yielding**: a blocked body never pushes an occupant of equal priority aside; it sidesteps, waits or reroutes. Only a body under 30% hp displaces a healthier one (owner, #1093 7891135926).

### Congestion Responses
- **WAIT**: Stay in place for 1 tick.
- **SIDESTEP**: Attempt to move to a cardinal neighbor that maintains proximity to the path. The neighbor with fewer hostiles beside it comes first, then the one nearer the destination; in a move that closes on a body, that body is not counted, unless it stands on the refused step.
- **CLOSING BODIES**: in the two cases of Combat Laws, "Two Closing Bodies Meet" (the target has come within reach; a same-tick claim on a tile beside it, below wait count 2), a body closing on another does not sidestep or step past it. Otherwise it may sidestep, as above.
- **YIELD**: Higher priority allies are given right-of-way.
- **ARRIVE** (`TCK-20261007-WALK-TO-A-BUILDING-NEVER-ARRIVES-SO-REST-AND-EAT-ARE-NEVER-DISPATCHED`): when the walk's own destination tile cannot be entered (a building or a blocked tile: the step is rejected as `path_not_found` or `building_obstruction`) and the entity stands orthogonally beside it (MOV-07), the walk is over: `MovementSystem.resolve_move` ends it (`navigation.target_clear`) instead of sidestepping, so the entity stays within reach and the tactical pass dispatches the building's service. An obstacle elsewhere on the route, a diagonal neighbour and another entity on the destination are not an arrival (`docs/guidelines/intentional_divergences.md` 2.78).

---

## 4. Tactical AI Heuristics

### Tactical Roles
- **Melee Striker**: Prioritizes closing to adjacency.
- **RANGED_SKIRMISHER**: Prioritizes maintaining maximum weapon range ("Kiting").
- **SUPPORT_HEALER**: Prioritizes staying near allies but away from direct engagement.

### Safe-Shot Logic
- **Condition**: Ranged entities prefer to attack only when no enemies are orthogonally adjacent, ensuring situational awareness before committing to a shot.

### Group Spacing
- **Ally Preservation**: Ranged/Support entities avoid stacking adjacent to each other to minimize AOE risk and maintain tactical depth.

---

## 5. Fatigue and Consequences

### Stamina Pressure
- **Exhaustion State**: Entities with < 15% stamina are marked as `EXHAUSTED`, suffering severe movement and attack penalties (e.g., -50% Speed).
- **Global Costs**: Every active move (Attack, Move) consumes stamina. Resting/Sleeping recovers it.

### Combat Consequences
- **Injury/Scarring**: Severe damage can inflict persistent consequences that outlast the combat encounter, affecting long-term stats.

---

## 6. Arena and Regression

### Automation Harness
- **Snapshot Support**: The `ArenaRunner` can execute scenarios from a deterministic starting state.
- **Metric Service**: Captures win-rates, kill-counts, and TPS for every scenario run.

### Regression Testing
- **Scenario Matrix**: A core set of balanced scenarios (e.g., 1v1 Melee, 1v1 Ranged, 2v2 Mixed) is used as the oracle for behavioral regressions.

---

## 7. Observability and Rollout

### Structured Observability
- **ActionReason Model**: Every action or intent update includes a structured `ActionReason` object.
- **ReasonCode Enum**: Canonical identifiers (e.g., `OCCUPANCY_VIOLATION`, `OUT_OF_RANGE`) for automated analysis.
- **Reason-Text Property**: Human-readable summaries derived from the code and metadata for logs and entity inspection.

### Feature Flags (Rollout Hardening)
- **Granular Control**: Major system families can be toggled via `overhaul_features` in `SimulationConfig`:
    - `use_legality_v2`: Enforces refined spatial/timing legality.
    - `use_combat_interaction_v2`: Enforces engagement and opportunity attack rules.
    - `use_movement_model_v2`: Enforces intention-driven movement and congestion logic.
    - `use_tactical_evaluator_v2`: Enforces heuristic tactical roles and safe-shot logic.

---

## 8. Authoritative Services

- **LegalityService**: Rulebook implementation for spatial/timing bounds.
- **CombatInteractionService**: Authority for engagement and OA state.
- **MovementModel**: Coordinator for congestion and planning.
- **TacticalEvaluator**: Canonical AI heuristic host.
- **MetricService**: Orchestrator for behavioral and performance metrics.
