---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-THE-BEHAVIOUR-KIT-CELL-PROBES-RECORD-HASHES-HUNGER-ROWS-AND-PREDATION-PAIRS-IN-ONE-RUN
artifact_type: investigation
tags: [testing, architecture]
---

# Investigation: what #1204 already delivers, and what the ticket still needs

2026-12-22, origin/main 0b27ceafc. A research subagent read the sources; nothing was run. rpg-implementer-2 re-checked the AC1 reference sha256 and the by-name imports of `relation`. `BP` = `tools/rpg_measure/behaviour_probes`, `BK` = `tools/test_architecture/behaviour_kit`.

## Spy interface (#1204)
- A spy is one self-contained file `BP/spies/<name>.py`: `NAME`, `KIND` (patch|reader), `PATCH_TARGETS`, `MIN_CALLS`, `EXEMPT_WORLDS`, `make_hooks()` (`BP/spies/__init__.py:3-22,90-117`). Hooks `on_tick`, `on_call` (after the original), `on_end` (reader spies only, `BP/cell_probe.py:119-123`), `records()`. No setup hook.
- `<name>_summary.py` gives `summarise(cells) -> List[str]`, stdlib only. Its output goes to `result.notes` only (`BK/cells_stage.py:178-184`): it cannot raise a FINDING or STOP.
- Host checks: blind spy, twin on `state_hash` for the first seed per world, spy pins (`BK/spy_pins.py:52-87`).
- Matrix and `hash_every: 100` in `BK/default.yaml:5-14`; `job` cannot override `hash_every` (`BK/job.py:28`). `cells.timing` is parsed but unused.

## Delivered vs missing
Delivered: `cell_probe.py` with state hashes, twin control, serial matrix, host gate. Superseded: "new probe file" (hunger and predation become two spies).
Missing: the two spies, first-diff tick, base-vs-head tables, FINDINGS/STOP from a summary, timing medians, 9-cell twin (AC2), stale `BK/README.md:5`.

## Sources on disk (`/mnt/data2/rpg-measure`)
- `hungerkit/hunger_spy.py` (sha256 739b23a5...): wraps `ApplyPath.apply_generation`, drives `RunLedger.observe`; bar values 95 / 85 / 2400 / 0.10 in `hungerkit/hunger_kit_config.json`.
- q92: `leash-r1/hunger_rows_v2.sh` with `hunger_rows_kit_v1/` (table script `hunger_rows_table_v2.py`). Reference `leash-r1/hunger_rows_v2/table.out`, 172 lines, sha256 `4b3e11101e266249103c299e71b3919ee2e9a9c726523248773d656a366a2b93` (re-checked).
- q94: `food-taboos-r2/food_taboo_pair_probe_v2.py` `run` mode (`:201-227`), section D of `out_v1/gate_table.out`; base d7d6e824, head 794ec4b3.

## Risks
1. **AC3:** q94 rebinds every module's `relation` name; the host patches the owner only. `tactical.py:30`, `tactical_avoid.py:13` and `opening_steps.py:32` import it by name, so a spy on `src.engine.hostility.relation` would under-count and still pass the blind check.
2. **AC1 run conditions:** q92 ran with `SIM_OBS_MODE=OFF`, `RPG_OBS_MODE=OFF` and an injected no_replay; hunger_spy refuses otherwise (RunLedger counts twice). The cell probe and `clean_env` set none of these.
3. **AC1 bytes:** the `day N <kind>:` rows pool 3 seeds, so format and key order must match; first diff needs `hash_every: 1`, while the default is 100. The leash filter must drop the EntityGenerator and kit-flag lines.
4. Old AC trees may lack a patch target that exists on main (not checked); an unresolved target is a STOP.
