---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20270101-THE-SLOW-DEATH-BY-A-BLOW-TEST-ASKS-FOR-ANY-DEATH-BY-A-BLOW
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan: every death by a blow in a played world is a recorded death

Only `tests/mechanic_scenarios/test_entity_death_authority_boundary.py` and `tools/test_architecture/slow_known_reds.yaml` change.

## What a death by a blow is, without asking the record

A body that lived before a tick and has no health after it, whose last hit is of that tick and took at least the health it had before. This comes from the health and the hit fields of `CombatComponent`, never from `lifecycle`, so the test can find a death that was not recorded.

## Steps

1. A helper that returns, for one body before and after the tick it died on by a blow, what is wrong with its record (empty when nothing is): `death_reason` and `death_record` are set and agree, the cause is a lethal blow, the recorded tick is the tick of the blow, `last_attacker_id` is one of `last_hit_attackers`, and the body is neither alive nor active. If the record is written on a later tick than the blow, read `resolve_lifecycle` and check it on the tick the code promises; say so in the docstring.
2. The played world: `frontier_marches`, the pinned kernel of the file, the seeds in order, each until the first death by a blow or 400 ticks, stop at the first seed that has one. Every death by a blow in that run is checked. At least one must be met; the failure message lists the seeds.
3. As today: no body is left without health, active and without a record.
4. A quick test beside it: a body with a good record passes the helper, and the same body without its reason, with another tick, and with a stranger as attacker fails it. The staged kill of this file gives the body.
5. Rename the slow test to what it now asks, for example `test_every_death_by_a_blow_in_a_played_world_is_recorded`. Its name, docstring, messages and the comment above the seeds no longer speak of a "defeat". Replace the long history of window sizes by what holds now: how the seeds are used and the tick of the first death by a blow per seed tried, with the commit.
6. Remove the row of the old test from `slow_known_reds.yaml`.

## Room for the swing

With TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING a blow lands some ticks after it starts, so the first death comes later. If the first seed's first death by a blow is after tick 250, put a seed with an earlier one first. The window stays 400. If no seed has one, stop and report it.

## Acceptance criteria

| criterion | shown by |
|---|---|
| passes within the normal time limit | step 2, the queued check |
| fails when one death's reason is taken away | step 4 |
| room for a blow that lands later | the tick noted in step 5 |
