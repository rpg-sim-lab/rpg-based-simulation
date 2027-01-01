---
status: authoritative
layer: core
authority: P0
audience: developer
last_verified: 2026-06-06
---

# Authoritative State Architecture

> [!IMPORTANT]
> **Immutability Law**: All state components and the `AuthoritativeState` container are `frozen=True` dataclasses. State transitions must produce a *new* state object. Mutation of existing objects is strictly forbidden and enforced via `ReadOnlyDict`.

## The State Container (`AuthoritativeState`)

The `AuthoritativeState` is the singular, immutable source of truth for the entire simulation. It is composed of highly-granular components, enabling efficient "shallow-copy" transitions.

### Key Components

| Component | Responsibility | Key Fields |
| :--- | :--- | :--- |
| **Identity** | Core identification and factional ties. | `entity_id`, `faction`, `role`, `learned_skills`. |
| **Combat** | Tactical status and health. | `hp`, `readiness`, `alive`, `wounds`, `scars`, `status_effects`. |
| **Navigation** | Spatial position and movement intent. | `position`, `target`, `path`, `movement_mode`. |
| **Action** | What the body is doing (gathering, picking up, loot, paid work); null when idle. | `action`, `target`, `what`, `since_tick`, `until_tick`. |
| **Strategic** | Long-term mental state and objectives. | `projects`, `blockers`, `leads`, `concerns`. |
| **Inventory** | Item and resource ownership. | `gold`, `items`, `max_slots`. |
| **Biological** | Resource pressures and survival needs. | `sleep_debt`, `hunger`, `rest_pressure`. |
| **Lifecycle** | Aging, death, and heredity. | `age_ticks`, `generation`, `heirlooms`. |

World-level records sit beside the components on `AuthoritativeState`. `guilds: Dict[str, GuildState]` (item 8 stage 8b, `ORG-05`) holds one guild per guild-hall kind: the hall's building ids and every membership record the guild ever held (`entity_id`, `joined_tick`, `left_tick`, `closed_by` LEFT, DEATH or the reserved DISSOLVED). A record is opened by a join at the hall, closed by a leave or by death, and never deleted, so a return is a new record. Only `ApplyPath` writes it, from typed `GuildUpdate`s; an older checkpoint without the field loads it as `{}`; lookups return every membership of a person, sorted by guild id (`guild_memberships_of`). The shaped read is `GuildPresenter`.

---

## The "Frozen Lifecycle" Law

1. **Snapshotting**: Systems read a frozen `AuthoritativeState`.
2. **Deliberation**: Workers (Concurrent) generate `StateUpdate` proposals.
3. **Refinement**: The `AuthoritativeApplyPipeline` resolves proposals into a single `StateUpdate`.
4. **Transition**: `AuthoritativeState.apply(update)` produces the state for the *next* tick.

## Component Composition Pattern

Instead of a monolithic entity class, entities are composed of discrete, typed components.
- **Benefits**: Improved memory locality, deterministic serialization, and isolated logic domains.
- **Dependency Map**:
    - `Combat` depends on `Attributes` for max HP.
    - `Navigation` depends on `Combat` for move speed.
    - `Strategic` depends on `Navigation` for reaching leads.

### 🧩 Component Anatomy
Each component is a `@dataclass(frozen=True, slots=True)`. This ensures:
1. **No-Mutation**: Values cannot be changed after creation.
2. **Memory Efficiency**: `__slots__` significantly reduces the memory footprint of millions of components.
3. **Thread Safety**: Frozen objects are inherently safe to share across concurrent workers.

---

## Serialization & Canonical Truth

To ensure that state snapshots can be shared across machines or saved to disk, every component implements the `to_canonical_dict()` protocol.

### 📜 The Canonical Protocol
- **Determinism**: Dictionaries are always sorted by key during serialization.
- **Efficiency**: A hidden `_canonical_cache` stores the serialized result to avoid redundant work.
- **Combat base terms**: `CombatComponent.base_hp/base_atk/base_def/base_evasion` and `permanent_max_hp_bonus` are canonical fields; `base_range` (the body's own reach, `01_entity_anatomy.md` § 2) is canonical only when it is not 1. `EntityState.to_readonly()` rebuilds `CombatComponent` field by field, so any new component field must be carried there (guarded by `test_every_combat_component_field_survives_to_readonly`).
- **Comparison**: Two `EntityState` objects are considered bit-identical if their canonical dictionaries are identical.

## Held intent and hits since fleeing

Two saved fields for the scored brain. **Nothing decides on either yet.**

- **`TaskComponent.held_intent`** (`src/core/held_intent.py`): the action a body chose at its last decision (`FLEE`, `KEEP_AWAY`, `STRIKE`, `EAT_HERE`), what it is about (body, place or corpse ids, or item ids) and the tick since which it has been held. Written and cleared only through `TaskUpdate.held_intent_set` / `held_intent_clear` (`None` means unchanged; of a set and a clear in one tick the later wins). It outlives its task, has no expiry and is inert on a dead body. No code writes it yet.
- **`FightOpponent.hits_since_fleeing`**: blows from this opponent that took hp since the body first held a flight from it, counted by `FightRecordPatch` against the intent held at the start of the tick. It keeps counting after the flight ends and goes away with the fight record. No decision reads it: the chance to get away is reckoned from health left and the blows expected (Bible 04, "One comparison"). It stays 0 while nothing writes a held intent.

Both are left out of the canonical form when absent or 0, so no state hash moves, and both have a `FIELD_RULES` fill for older checkpoints. The reverse does not hold: a checkpoint written with these fields is refused by a build that lacks them. A `HeldAction` member must land one change before its first writer, because a save that holds a member the build does not know fails to load.

## The action record

**`EntityState.action`** (`src/core/action_record.py`): what a body is doing. It holds `action` (a row of `data/content/actions/action_rows.yaml`), `target` (a sort and a number), `what` (a content name, may be empty), `since_tick` and `until_tick` (the last working tick, fixed at the start). `None` means it does nothing. It is changed only by `action_apply.apply_action_update` (the apply step) from an `EntityUpdate.action` (`ActionUpdate`: set, clear, clear with a reason). When one tick brings both, the clear is done first and the set stands. Raw worker updates are stripped of it. It is always part of the state hash (null when idle), is saved with the state, and a restored action name that the data no longer has loads as idle with a warning. The answer to "is this body busy, and until when" is the record itself (`entity.action`); sleep and rest have no record and keep their own questions. The action step (`src/engine/pipeline_phases/body_actions.py`) starts, ends and stops actions.

## Regional State & Trauma
The world is divided into **Regions**, each with its own:
- **Hazard Level**: Affects resource drain.
- **Trauma Score**: Persistent 'scars' on the world from battles or raids.
- **Influence**: A floating-point value tracking the balance of power between Factions.
- **Suppression**: Regional laws that block specific worker actions (e.g., "No Sabotage").

---

## Performance & Optimization
- **Shallow Copying**: State transitions use `replace()` to only copy the components that actually changed.
- **Zero-Allocation ReadOnly Caching**: To prevent massive allocation overhead when workers access state collections (`entities`, `buildings`, `quests`, `items`, `factions`), `AuthoritativeState` maintains immutable cached `ReadOnlyDict` proxy views. These cached wrappers are reused across all property reads and are only invalidated when an authoritative state transition replaces the underlying collection reference. This reduces view generation overhead from O(N) to O(1) (sub-microsecond access).
- **Fingerprinting**: The `AuthoritativeState.fingerprint()` method provides a high-speed SHA-256 hash of the entire world for stability verification.
