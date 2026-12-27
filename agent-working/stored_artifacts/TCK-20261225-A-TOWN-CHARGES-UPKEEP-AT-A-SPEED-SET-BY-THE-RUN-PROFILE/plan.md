---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
date: 2026-12-25
tags: [determinism]
---

# Plan: a town's upkeep runs on its own clock

## Value
`data/content/world/upkeep_settings.yaml`, one record: `period_ticks: 20`. Ticks of game time. A one-record content family like the hazard settings (schema `period_ticks >= 1`, matrix entry, in the catalog fingerprint). A value below 1 or a missing record is refused; no code default. No new state.

## Who reads it
Only the upkeep phase.

## Split
- New phase `town_upkeep`, run right after `town_resolution`, on every tick, not tied to any cadence. It acts when `tick % period_ticks == 0`: debts, shift-count reset, top-ups and closures, moved unchanged, with the same early exit (no town tiles and no regions: nothing).
- `town_resolution` keeps the heal and the suppression penalty exactly as they are, including the expression `tick % (cadence.town_resolution * 2) == 0` that picks the heal's candidates (renamed to say that). The heal does not move in any profile.
- A profile whose town pass does not land on 20, 40, ...: upkeep still happens on 20, 40, ...; the heal stays on that profile's passes.
- Under PROD_SMALL the two lists of ticks coincide and the write order is the same, so the state hash is equal.

## Seam list
- `engine/town_upkeep.py` (new): `class TownUpkeepSystem`, `resolve(state: AuthoritativeState, update: StateUpdate, period_ticks: Optional[int] = None) -> StateUpdate` (None reads the data).
- `engine/upkeep_settings.py` (new): `def upkeep_period_ticks(catalog: Optional[Any] = None) -> int`.
- `content`: `UpkeepSettingsDefinition(period_ticks: int)`.
- `pipeline.py`, `phase_graph.py` (one phase entry), `access_audit/declarations.py` (one declaration).

## Other changes
Tests that drive upkeep through `resolve` move to the new system; the same expectations, with the period read from data. Bible ch03 gets the upkeep period and the known limit (a shift lasts 200 ticks, the count resets every 20). No parity or divergence edit; rows named in the PR body. Suppression and the heal are not changed.

## Additions from the design-fit reply (FIT)
- `town_upkeep` is declared `must_run_every_tick=True`.
- `docs/engine/authoritative_pipeline.md` lists the phase.
- The upkeep-only reads and writes (`owed`, `global_resources`) move to the new access declaration.

## Changed while coding
- The new step is one more step per tick, so the live-signal golden is re-recorded (rpg-planner-ubuntu, 2026-12-26): only `phase_runs` +1 and `run_town_upkeep=1` moved, no pressure signal and no mode.
