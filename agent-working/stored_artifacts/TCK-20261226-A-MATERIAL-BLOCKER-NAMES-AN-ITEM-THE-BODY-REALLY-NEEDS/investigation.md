---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-MATERIAL-BLOCKER-NAMES-AN-ITEM-THE-BODY-REALLY-NEEDS
phase: open
artifact_type: investigation
date: 2026-12-26
tags: []
---

# Investigation: material blockers (source read on 2963ca08b; nothing run)

## Writers of `material` blockers
| writer | subject | when | live |
|---|---|---|---|
| `blocker_lifecycle.infer_blockers` | `resource` (`blocker_node_<id>`) | every strategic pass of an `ENTITY_ACT` `INTERACT` under a harvesting project, unless capacity failed; a successful harvest too | yes (the fed wolf's `blocker_node_10026`) |
| same | `out_of_stock` | while the body's latest intent results hold a refused `OUT_OF_STOCK` | the refusal exists (`SHOP_BUY`); not measured how often |
| same | `liquidity` | compares the reason to "LIQUIDITY_EXHAUSTED", the enum value is "liquidity_exhausted" | never fires |
| `generate_crafting_blockers` (blacksmith) | item id, `gold` | `identity.craft_target` set and gold or materials short | no writer in `src` sets a non-empty `craft_target` except certification scenarios |

Nothing ends the first three: the resolver needs an item of that name, and `quiet_blockers` covers congestion and service refusals only.

## A resolve_blocker project and its blocker
The generic candidate branch of the fused pass builds the objective with no `blocker_ids`. The live resolver reads an empty list as not resolved, so only the 50-tick timeout (or a preemption) ends the project.

## The two resolvers
Live: inline in `StrategicIntelligenceSystem.fused_strategic_pass`. Unused by the game: `blocker_lifecycle.resolve_blockers` and its delegate (test callers only). Differences:
1. Empty `blocker_ids`: live = not resolved; unused = resolved.
2. Project lookup: live sees projects staged this pass; unused only stored ones.
3. Live types the end (`typed_completion`, `BLOCKER_CLEARED`); unused does not.
4. Unparsable access subject: live catches three types and logs; unused has a bare `except`.
5. Unused walks every entity and writes `metric_counters["strategic_candidates"]`; live runs per served body.
Access, material and inventory resolution tests are the same.

Test callers: tests/unit/strategic/test_strategic_cognition_regression.py, test_blocker_detour_and_resumption.py, tests/unit/resource/test_resource_intelligence_contract.py.
Citations (not edited here, for rpg-planner): docs/parity_ledger/strategic_cognition.yaml (v2_evidence naming `resolve_blockers`). None in registries/mechanisms.yaml or docs/mechanics.

## Already on main?
Congestion free-step rule: no (quiet spell of 2.214 only). Blacksmith replaces the staged strategic update: still. Near-death branch in `HelpNeedEvaluator`: still there.
