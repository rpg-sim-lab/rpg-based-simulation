---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
artifact_type: plan
tags: []
date: 2026-12-25
phase: open
---

# Plan: a badly hurt body moves slower until it heals

Source facts read on main at 62c5c1511. Code starts after scored brain PR 2; line numbers are re-read then.

## Shape

A data row declares a body state. One function enters and leaves it where health is committed. The step-time function asks for the slowest pace among the states a body holds.

## Seams (called from outside their module)

| seam | home | called by |
|---|---|---|
| `body_state_rows(catalog: Optional[Any] = None) -> Tuple[BodyStateRow, ...]` | `src/content/body_states.py` | `src/engine/body_states.py` |
| `settle_body_states(entity: EntityState, changes: Dict[str, Any]) -> None` (reads the changed or current parts, writes `changes["combat"]`) | `src/engine/body_states.py` | `ApplyPath._compute_entity_changes` |
| `with_body_states(entity: EntityState) -> EntityState` (the same rule on a built body) | `src/engine/body_states.py` | the world compiler |
| `step_cost(entity: EntityState, tile_cost: float) -> float` | `src/engine/body_states.py` | `MovementSystem._step_ready_tick` |
| `body_state_events(ctx: ExtractContext, eid: int, entity: Any, prior_ent: Any) -> List[SimulationEvent]` | `src/observability/extraction/body_states.py` | `extraction/bodies.py` `body_events` |

`BodyStateRow(id: str, measure: str, worse_when: str, enter: float, leave: float, pace: float)`, frozen.

## 1. The record: StatusEffectState, unused today

`StatusEffectState(kind, source, magnitude, expires_tick)` sits in `CombatComponent.status_effects`. Nothing in src builds one, or a `StatusEffectUpdate` (only tests do), and no phase expires effects. The update path exists: `EntityUpdate.status_effect_update` -> `StatusEffectPatch.apply` (removes all of the listed kinds, then appends; no de-duplication).

The state is `StatusEffectState(kind=row.id, source=row.measure)`, `expires_tick` left at -1. No new field on any dataclass.

A kind that has a row belongs to `settle_body_states` alone: `StatusEffectPatch` could still add or remove it without the rule seeing it. A test asserts that no src module but `engine/body_states.py` builds a `StatusEffectState` or `StatusEffectUpdate` (today none does).

## 2. One place that enters and leaves it

`CombatPatch.apply` is not enough: the passive heal and starving drain, and the max-health recompute and level refill, write health without passing it.

- All four do pass `ApplyPath._compute_entity_changes` (passive step first, then the entity update with its recompute and refill).
- At its end, call `settle_body_states(entity, changes)` once. It does nothing unless an input of a declared measure differs from the body's (for `health_share`: `hp`, `max_hp`, `alive`). Then, per row:
  - dead: every rule-held state removed;
  - held and the measure is at or better than `leave`: removed;
  - not held and the measure is worse than `enter`: added.
- It writes `status_effects` as a tuple, as `StatusEffectPatch` does (the read-only view must keep it).
- It writes the component directly, as the derived-stat recompute does; it emits no `StatusEffectUpdate`. A phase that emitted one would act a tick late and could not see the passive step.

Health writers that do not pass this point:

| writer | handling |
|---|---|
| world compile, builders, spawner, archetype factory (risen), contract builder, generator | one call of the same function over every body at the end of world compile ("a body that starts the world hurt enters it at the start"); bodies created at run time are built at full health |
| campaign survivor rebuild | full health; the implementer checks it does not carry old effects over |
| checkpoint load (pickle of the whole state) | nothing; an old save's hurt body enters at its next health change (limit, written in the ticket) |
| `killed_this_tick` mid-tick view | judgement only, not committed; no change |
| certification, perf, testing, observability harness builders | test fixtures; no change |

## 3. Data

`data/content/combat/body_states.yaml`, one row per state:

```
- id: injured
  measure: health_share      # hp / max_hp
  worse_when: below          # a later hunger or sleep-debt row says above
  enter: 0.70                # held once strictly worse than this
  leave: 0.80                # left once this good or better
  pace: 1.4
```

Schema beside `PursuitSettingsDefinition` in `src/content/schema.py` with a validator: known `measure` and `worse_when`, `enter <= leave` for below and `leave <= enter` for above, both inside the measure's own range (`health_share`: 0 to 1), `pace >= 1`, and no two rows with one `id` (the state is held by kind, so one row's leave rule would remove what another still holds). Loaded through `src/content/repository.py` and the content matrix like the movement settings families. Reader in `src/content/body_states.py`; a missing row raises. The values join the catalog fingerprint.

## 4. Step time

`MovementSystem._step_ready_tick` is already the one function for the ordinary step, the yield (which passes the occupant) and both halves of a swap (`pipeline_phases/movement.py` `_swap_updates`). The only movement change:

```
return base + step_cost(entity, TerrainCostService.get_tile_cost(tile, state))
```

`step_cost` returns the tile cost itself when no held effect has a row, so an unslowed body keeps today's path exactly, the half tick a road saves up included. With a slowing state it returns `max(tile_cost, 1.0) * pace`, the largest `pace` among the held states (not multiplied together): the pace multiplies the time a healthy body really needs, never under one tick, so a road and plain ground both cost 1.4 (rpg-designer's ruling). Movement names no state and no health.

Overlap: the reroute rung ticket has no open branch and its hunks are elsewhere in `movement.py`; scored brain PR 2 (at 94f3409cb) does not change `movement.py`, the movement phase or `apply.py`; the region-edge fix touches no movement file.

The step takes the pace of the body as last committed: a blow slows the next step, not the one being taken (accepted by rpg-designer).

## 5. Checkpoint

A body without the state keeps today's canonical form (`status_effects: []` is already emitted) and hash. No dataclass changes, so old saves load. Runs where someone is badly hurt will hash differently from before; those pins are re-taken and said in the PR.

## 6. Readers

Every existing reader names a kind (`frozen`, `stunned`): legality, actor validity, shatter, strategic intelligence, work queue. None asks "has any effect". A new kind changes none of them.

Two things do not exist and are part of this work:
- **Shown:** nothing displays status effects. `state_presenter` gets a `conditions` list (kind names) beside hp; API schema and its test with it.
- **Typed events:** `body_state_entered` and `body_state_left`, from the extractor's all-bodies pass (`body_events`), not the per-entity one: that visits only ids in `update.entity_updates`, and a passive heal or starving drain has none. The push shapers see only the update record.

## Tests

- Unit: the rule's table (enter below 70, hold at 75, leave at 80, death, once only, hysteresis both ways), `step_cost` (none, one, two states), schema refusals.
- Real kernel, open ground far from any edge: the ticket's chase rows (wolf and human on a small plant eater, one blow, caught; control with `pace: 1.0` escapes); an injured hunter falls behind; a never-injured body takes exactly as many ticks as before.
- Apply path: each health route enters and leaves (blow, passive heal, starving drain, max-health change, level refill), and the events fire once. The passive-heal exit is tested on a tick where other bodies do have updates.
- No other module builds a status effect (above).
- Checkpoint: an old save loads; an unhurt world's hash is unchanged.

## Docs

Movement text of the Mechanics Bible and the engine contract; a limits line for the old-save case. Ledger at the milestone.

## Files (about 12)

`data/content/combat/body_states.yaml`; `src/content/{schema,repository,matrix,body_states}.py`; `src/engine/{body_states,apply,movement}.py`; the world compiler; `src/observability/extraction/{body_states,bodies}.py`; `src/api/presenters/state_presenter.py` and its schema.

## Could "weak" from hunger be added as data plus a start rule?

Movement: nothing to change. It takes one row (`measure: hunger`, `worse_when: above`, its thresholds and pace) and one reader for that measure, which also names `biological` as its input so the trigger sees passive accrual. The row shape, the seam signatures and the event pass stay. The starvation "weakened" recovery rule and the sleep-debt stage would then be second notions of weak; reconciling them is that ticket's job.

## Catalog fingerprint

A new family changes `catalog_fingerprint` (all raw content is hashed). Read from the tests: none pins its literal value. Each family's own test compares two loads and a changed value; `test_registry_bridge` compares against its mock; the assembly tests check non-empty or equality between two resolves. The committed `data/worlds/*/resolved/provenance_manifest.json` carry a literal value that was not re-written when the last movement family was added, and no test names it. So nothing is re-pinned; the family needs its matrix row, its `content_usage_matrix.md` line and its own fingerprint test.

## Known gap, for the PR body

A slowed body still weighs flight at full chance, because the scored brain's chance to get away counts only hits taken (TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN). Not built here.

## Against PR 2 (read at 94f3409cb, not run)

The design and every seam hold. To take into account when coding:

- Two new readers of step timing, no code change: the scheduler's idle-strike wake (the body stepped on the previous tick or is in reach) and `observed_acts.closed_the_distance`, by which a flight holds while the pursuer closed within 10 ticks. A 1.4 pace stays inside that window.
- Test row 10: the flight is now a scored comparison, and the eater may also hold a strike candidate after a blow. Assert the held flee as well as the catch.
- Test row 11: an injured body weighs its hurt in danger, and below 0.7 every threat in view reads near. The quarry must be no threat to the hunter.
- **One threshold.** The three readers of "wounded" (the threat term and the near rule of the brain, both from `WOUNDED_HP_RATIO`, and `power._APPARENT_POWER_WOUNDED_HP_RATIO` for how strong a body looks) read the row's `enter` value, and both constants go. Behaviour is unchanged at 0.70. They judge what shows at this moment, so they take no `leave`; the state alone holds until `leave`, so between 0.70 and 0.80 a healing body is still slow while no longer judged wounded (wanted: the leg mends after the fear does). This is a commit of its own before the state.

## Deviations (written at implementation)

- The pure rule and `with_body_states` are in `src/content/body_states.py`; `src/engine/body_states.py` keeps `settle_body_states` and `step_cost`. The world compiler may not import a new engine module without a new import-linter exception.
- A second content reader, `wounded_health_share()`, gives the two "wounded" judgements the injured row's `enter`. The brain's near rule of PR #1394 is not on main.
- No API schema file changed: the entity detail has no typed field list. `conditions` is in the detail, summary and slim views.
- Rows 10, 11, 14, 16 and 18 were written after the pace and healing walk, none run yet. Rows 11 and 16 stage the chase already under way (held pursuit and held flight). Row 18 compares an unhurt world's hash with and without the state rows rather than with the old build's hash; row 14 covers eating, not a separate standing case.
