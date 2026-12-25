---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM
artifact_type: investigation
date: 2026-12-25
tags: [combat]
---

# investigation: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM

## Readers of `hp_delta` in the event shapers (at 869d0e5b6)
| place | event | today's gate or value | read by |
|---|---|---|---|
| CombatShaper | `combat_damage` | `hp_delta < 0` and a real combat update; damage = `-hp_delta` | SimQ COMBAT (`tactical_variety`, once per new modifier), anomaly `CombatNeverEndsRule`, behavior normalizer (engage, target = attacker) |
| CombatShaper | `combat_initiated`, `combat_engagement_started` | same gate, body was at full health | SimQ COMBAT (`combat_active`), lifecycle weights; `_started` is a record only |
| CombatShaper | `combat_engagement_ended` CAUGHT_FLEEING | same gate, opportunity attack, not a kill | record only |
| CombatShaper | `near_death_survival` | same gate; health = prior + `hp_delta` | SimQ COMBAT and PROGRESSION |
| AgencyShaper | `commitment_abandoned` | health = prior + `hp_delta` | SimQ AGENCY |
| DeferredInstrumentationShaper | `building_sabotaged` | a BUILDING's `hp_delta` | not a body's health; untouched |

The chronicle, the review record and the cause record read none of these events. The review and cause records read `tick_facts.attacks`.

## Hits
`CombatUpdate.fight_blows` holds one `FightBlow` per damaging hit, written at all five resolve sites (the only writers of `attacker_id`), concatenated on merge. The merged `attacker_id` and `trace` keys are the last hit's.

## A second hidden hit (by reading, to be executed in the scenario)
`world_dynamics` sets `outcome_kind="HAZARD"` over a non-terminal combat result when the land also drains that tick, and `real_combat_update` returns None for HAZARD. So a non-lethal hit on hazardous land emits no combat event at all, heal or not.

## The drain
It has its own event, `hazard_drain_applied`, so nothing is lost by taking it out of `combat_damage`.

## The older extractor
`extraction/combat.py` builds the same events from state differences when `ENABLE_PUSH_EVENT_SHAPERS` is not ON (default ON). It has the same defect.
