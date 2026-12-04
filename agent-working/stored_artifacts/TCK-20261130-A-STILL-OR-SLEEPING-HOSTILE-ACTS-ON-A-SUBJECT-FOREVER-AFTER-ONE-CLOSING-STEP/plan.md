---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP
artifact_type: plan
---

Status at close (2026-11-30): this plan was written BEFORE the build and the build followed it. Changes: divergence 2.252 became 2.253 (#1032 took 2.252); the fixture table and the ruling f8a5b984 refined the fixture work; the pinned characterization rows were repinned with owner #715 7274626361; the own job (S9 #715 7275336663) ran on 42aafc81c. The result is in the ticket's Test Summary.

# Plan: closing is an act only while recent

Written before code, for the designer's read of the caller list (investigation.md). Nothing is built.

## Rule
`closed_the_distance(other, subject, tick)`: True only when today's geometry test holds AND `other.navigation.last_moved_tick is not None` AND `0 <= tick - last_moved_tick <= W`, `W = closing_recent_ticks()` (data). A tick of None means closing is not read.

## Change set
1. **Data**: `closing_recent_ticks: 10` in data/content/strategy/engagement_settings.yaml beside `engagement_hold_ticks`, with a comment saying it equals the brain cadence (NEED_WAKE_CADENCE) and the hit window.
2. **Schema**: content/schema.py next to line 486: `closing_recent_ticks: int = Field(..., ge=1, strict=True, ...)`.
3. **Accessor and load check**: src/engine/engagement_hold.py `closing_recent_ticks(catalog=None)` modelled on `engagement_hold_ticks`; registered in `configure_behavior_consumers` (behavior_consumers.py) so a bad value refuses at load. Matrix entry (content/matrix.py:552 region) gets a sibling row naming the runtime consumer.
4. **The function**: `closed_the_distance` gains `tick: Optional[int]`; `hostile_acts_on` passes its tick, `coming_for` passes its Optional tick through. No other file changes behaviour: `need_yields`, `is_engaged`, the TARGETED term and appraisal THREATENING all read it through these two.
5. **Out of scope, unchanged**: `_is_closing` (CLOSING flight term).
6. **Fixtures**: the 12 test files that stamp only `last_position` get `last_moved_tick = tick - 1` (one shared helper if the existing helpers allow). A fixture edit that restores the reading the test was written for, not a gate edit; the tests whose expectation is the CHANGED behaviour are the new ones in test_plan.md.
7. **Docs**: ch04 (the closing line in the acting-hostile section), divergence 2.211 (closing is bounded; amends its known-limit line), 2.89 (engaged reads closing within W), a new divergence entry for the bound, the parity row at parity_ledger/strategic_cognition.yaml:4816-4820 and any row citing `coming_for` or acting, `registries/mechanisms.yaml` entries citing the three functions (the changed-code advisory will name them), world_rules/knowledge-agency/perception.md if it states closing unbounded, and a limits line for the yield displacement (SKIPPABLE).
8. **Revert path**: set `closing_recent_ticks` very high (a data change) or revert the single commit; the function change is the one source change.

## Gates (before an S10)
unit, integration, architecture, mechanic_scenarios, the checkpoint/digest tests by name, mypy, the code-health gate, import contracts, `tests/architecture`, the registry no-drift check. A moved gate pin goes to the designer first; a repin is an owner ask. The catalog fingerprint changes (a new data value): name every test that pins it.

## Own job (its own S9, designer's new definition only if W != 10)
The kit's FC-1 counter unchanged (af253219b or an approved successor), crowded_frontier and frontier_living_world s42 x 5000 t: rows 0, H1 and the other bars as before, `need_yields` True > 0. Expected effects (not bars): holds lift beside a resting still hostile; the 2-tick wake returns beside a still hostile. Either can move a world's trajectory, so the run is FIX-only against the stage 1 BASE and FIX hashes, with the final hashes expected to differ.
