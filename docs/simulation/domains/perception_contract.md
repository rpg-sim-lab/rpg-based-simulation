---
status: active
layer: simulation
authority: P2
audience: agent
last_verified: 2026-09-01
---

# Perception Contract: the sense gate

**Source:** `src/world/perception/gate.py`

## Purpose

The sense gate answers one question: can this body detect that one? Distance and sense profiles govern perception. A richer, budgeted "what the body notices" model is left to a future perception-foundation epic.

## Callers

The gate is called per neighbour, as a detectability check, from `src/engine/body_verdicts.py::perceives` and `src/engine/tactical.py::_target_still_perceived`, both through the singleton in `src/engine/behavior_consumers.py`. It is registered as the mechanism `sense_gated_detection` in `registries/mechanisms.yaml`; its reach is measured there and its effect is not.

## World-side backing: PerceptionGate

| Property | Detail |
|---|---|
| Entry point | `PerceptionGate.can_perceive(source_entity, target_signals, context)` |
| Profile resolution | Reads `entity.identity.properties["sense_profile_id"]` from catalog; falls back to `baseline_humanoid` defaults |
| Sense channels | 7: `vision`, `hearing`, `smell`, `magic_sense`, `life_sense`, `vibration`, `social_reading` |
| Signal keys | `visibility`, `noise`, `scent`, `magic_signal`, `life_signal`, `vibration`, `social_signal` |
| Detection threshold | Score ≥ 0.2 on any channel → `perceived: True` |
| Score formula | `sense_strength × signal_strength × distance_factor × terrain_mod × (0.5 + alertness × 0.5)` |
| Reach of the body | The distance is divided by 1 + what the body's perception adds (at most a quarter; nothing at 5 or below) before the fall-off; touch is left out (divergence 2.350) |
| Output | `PerceptionResult(perceived, confidence, signals_used, profile_source)` |
| Mutation | None — read-only, deterministic |

The gate is a binary check: a caller asks `can_perceive` about one neighbour and treats a `False` as "not perceived". Both callers catch `(AttributeError, KeyError, TypeError, ValueError, RuntimeError)` and treat a gate failure as perceived (permissive fallback).

## Must not mutate

The gate is read-only with respect to the world, every body and its own catalog.

## Test protection

`tests/unit/world/test_sense_perception_gate.py`: sense channel scoring, profile fallback, threshold gating.

## Extension rules

- **New sense channel:** add the channel to the gate catalog and the `_SENSE_TO_SIGNAL` mapping in `gate.py`; add a matching `sense_profile` schema field; update the baseline defaults in `_BASELINE_SENSE`.
- **Determinism:** all scoring is deterministic. Do not introduce randomness into it.
