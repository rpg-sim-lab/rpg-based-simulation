---
status: active
layer: engine
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
date: 2026-12-25
tags: [determinism]
---

# Design-fit review

DESIGN-FIT TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE

- Identity: content family upkeep_settings, one record, field period_ticks (>= 1)
- Lifecycle: loaded with the catalog; static; no run state, nothing to clear; a missing record is refused
- Consumers: one-day upkeep period ticket unchanged yes (value only); second: none found
- Coupling: none (a rule's own setting, not a shared mechanism; debts share the clock by rpg-designer's ruling of 2026-12-25)
- Accepted coupling: none
- Seams: none (TownUpkeepSystem.resolve and upkeep_period_ticks name the rule they run; no other domain calls them)
- Principles: P7 met; P6 not triggered by identity or lifecycle; P1-P5 untouched
- Verdict: FIT
- Reason: a world value in data and a phase split add no identity or lifecycle that a later use would have to migrate.

## Plan claims checked in code
- True: town_resolution.py gates both upkeep and the heal's candidate set on tick % (cadence.town_resolution * 2).
- True: PROD_SMALL's town cadence is 10, so upkeep already falls on multiples of 20; upkeep writes follow the heal loop, so a phase right after keeps the order.
- The kernel passes the profile's cadence; the governor's degraded cadences in policy.py were not seen passed to the pipeline.
- Not run: state-hash equality.

## Required changes to plan.md
1. State that the town_upkeep PhaseMetadata sets must_run_every_tick=True. Without it the phase goes through dirty-set skipping and can miss an upkeep tick.
2. Add the new phase to the table in docs/engine/authoritative_pipeline.md (town_resolution is row 20).
3. Move the upkeep-only reads and writes (owed, global_resources) from the town_resolution access declaration to the new one.

## Limits
- The milestone epic named by delivery_process.md is already in done/, with no unstarted consumer of this value.
- The one-day-period ticket the ticket cites was not found on this branch.
- registries/mechanisms.yaml returned no entry for the plan's paths.
- Source was read to check plan claims, at the caller's request.
