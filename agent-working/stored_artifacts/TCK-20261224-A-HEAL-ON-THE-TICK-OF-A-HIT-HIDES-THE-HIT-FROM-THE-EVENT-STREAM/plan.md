---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM
artifact_type: plan
date: 2026-12-25
tags: [combat]
---

# plan: TCK-20261224-A-HEAL-ON-THE-TICK-OF-A-HIT-HIDES-THE-HIT-FROM-THE-EVENT-STREAM

## Changes
1. `CombatShaper`: a body was hit when its update holds a blow with it as defender and an attacker. That replaces `hp_delta < 0` and, for hits, the `outcome_kind` label.
2. `combat_damage`: one row per attacker (that attacker's blows summed), `damage` from the blows. Every named reader takes one row per attacker. `tactical_modifier` goes only on the row of `combat.attacker_id`, whose trace keys win the merge, so SimQ's modifier rule sees what it saw.
3. `combat_initiated`, `_started`, CAUGHT_FLEEING, `near_death_survival`: stay one per body (each states something about the body).
4. Health for `is_lethal`, `near_death_survival` and the full-health test: `health_rule.settle_health(prior.hp, combat, prior.max_hp)`.
5. `AgencyShaper`: the same function for `commitment_abandoned`.
6. Blow fields are read by name; no record is copied.

## Not changed
Who dies, `entity_killed`, `hazard_drain_applied`, `tick_facts`, SimQ weights and pins.

## Questions for the planner
1. `is_lethal` on a body hit by two attackers: every row true (it says the body died this tick), or only the merged attacker's? Proposed: every row.
2. CAUGHT_FLEEING names the merged `attacker_id`, which can be the wrong one of two (a blow carries no opportunity flag). Proposed: file it.
3. The review and cause records also see one merged attacker per body (`tick_facts.attacks`). Proposed: file it with 2.
4. The older extractor path: proposed to leave it and name it in the ticket.

## Behaviour change to state in the PR
Combat event counts rise from this date: hits hidden by a heal or by the land's drain now show, and two attackers give two damage rows.
