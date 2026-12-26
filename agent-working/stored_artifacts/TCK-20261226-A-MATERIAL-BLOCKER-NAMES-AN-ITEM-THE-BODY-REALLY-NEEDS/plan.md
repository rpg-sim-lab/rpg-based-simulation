---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS
phase: open
artifact_type: plan
date: 2026-12-26
tags: []
---

# Plan: a material blocker names an item the body needs

No new durable field and no new shared mechanism.

## Commits
1. **No stray records.** `infer_blockers` stops filing `blocker_node_<id>`, `out_of_stock` and `liquidity`. The inventory blocker stays. No replacement memory in this PR (see b).
2. **Old saves.** The strategic pass removes a stored `material` blocker whose subject is one of the three retired subjects (`resource`, `out_of_stock`, `liquidity`), in `quiet_spell_update`, with a new `BlockerRemoval` value `RETIRED_SUBJECT` (an event string only). A live project naming one ends at its 50-tick timeout.
3. **A cleared blocker ends its project.** The generic candidate branch fills `blocker_ids=[<blocker id>]` when the goal is `RESOLVE_BLOCKER`, as the detour branch does. The resolver is unchanged. A project in an old save has no `blocker_ids` and keeps its 50-tick end. Check before coding: the detour completion block marks `blocker_ids` resolved only for detour projects, so it does not touch these.
4. **One resolver.** Delete `blocker_lifecycle.resolve_blockers` and the delegate. Move to the live path any case of its three test files that the live tests lack.
5. **The smith keeps the staged update.** `BlacksmithSystem.enforce` merges its crafting blockers into the staged strategic update. Latent today (no live `craft_target` writer).
6. **Test.** Every subject a writer can produce has a way to end.

## The planner's questions
**a. A failing node after `blocker_node_<id>` is gone.** Nothing reads that record to avoid a node, so removing it removes no protection. The reader is the body's own node sign: `seen_state.open`, written by perception and arrival; `HarvestScorer` skips a closed node, `_held_harvest_score` and the harvesting project's end rule drop it, and a node that is gone leaves the known places. A held `INTERACT` already ends on depleted, missing, out of range and bag full. Not covered and not measured: a bag full by weight with free slots (the scorer checks slots only). No new record; a ticket if a scene shows it.
**b. out_of_stock and liquidity as failed errands.** Of the two, `service_refusals` (keyed by action and building, so a failed buy does not bar selling or work at that shop; `KnownPlace.refusals` `TRADE_OR_WORK` would). Today its reasons are a data list, its only writers are the inn's eat and rest, and nothing that chooses a shop for buying reads it. So wiring it is a mechanism of its own: proposed as a separate ticket, not in this PR. `liquidity` has never been filed.
**c. "The current task needs it".** The only typed field is `identity.craft_target` (the recipe's materials and gold). `ObjectiveKind` has no live `craft` or `collect` writer. The crafting writer already meets the rule (item known, needed, one per item id), so there is nothing to add.
**d. Old saves.** Commit 2. Without it they would stay for good.
**e. Congestion, blacksmith, near-death.** None is on main. Blacksmith: in (commit 5). Congestion free-step rule and the near-death clean-up: not needed for this behaviour, left out; each needs a ticket (rpg-planner to say).

## Behaviour that changes
- A harvester holds no blocker from harvesting. So the worker fast path (`not entity.strategic.blockers`) applies to it again: a harvesting body with a walk target and low needs skips the strategic pass.
- Material readers (lead search, redirection, the guide's ask-information offer, the material walk) no longer act on the three retired subjects.
- A resolve_blocker project ends the pass its blocker is resolved or gone.

## Divergence rows (numbers at the milestone)
No blocker for a harvest, stock or purse outcome; a resolve_blocker project ends with its blocker.

## Out of scope
A failed-harvest give-up record (its own design); a failed-buy memory; why crafting has no live starter.
