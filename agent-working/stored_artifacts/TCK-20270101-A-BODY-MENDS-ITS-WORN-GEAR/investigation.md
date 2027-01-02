---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
artifact_type: investigation
tags: []
---

# Investigation: a body mends its worn gear

Read for the plan, nothing was run.

## Today
| Question | Answer | Where |
|---|---|---|
| What does a repair do? | In one tick it sets every slot below 100 to 100, also a slot with nothing in it | `engine/domain/core_actions.py:660-676` |
| What does it cost? | Half a coin for each missing point, whatever the thing is worth (50 for a broken rusted sword that costs 10) | `core_actions.py:672-673` |
| Who is paid? | The smith in reach; else a carried kit is used up, no coin moves; else nothing happens | `engine/repair.py:22-30` |
| Where is the bar used? | The router wants it full; the repair empties it; a repair with nothing worn takes 10 | `action_router.py:117`, `:144`; `repair.py:26, 28`; `core_actions.py:675` |
| Who starts it? | Nobody found in `src`. The adapter turns `REPAIR_GEAR` into `REPAIR`, and nothing makes that intent. The progression resolver writes `BLACKSMITH_REPAIR`, which nothing reads | `engine/intent/action_intent.py:175`; `domains/progression/resolver.py:48-53` |
| How does gear wear? | 1 for the weapon a landed blow; 0.5 for each of head, torso, legs of the one struck, but not for an ordinary attack (open ticket) | `engine/combat.py:208-224`; `known_limitations.md:277` |
| Whose is the wear? | The slot's, not the thing's: a new sword in a worn slot is as worn. A broken slot takes nothing new | `engine/patches.py:505-511`; `core/equipment.py:270-278` |

Two facts shape the plan. A body with a broken weapon can neither buy nor put on another one, so mending is its only way back. And at a building the action step knows one act only, the shift (`body_actions.py:86, 261-263`), so the request must say which act it wants.

## Where it meets coming changes
- **Eating and gear leave the bar:** uses step 1, `SELF` and the "no start under blows" question. Whoever builds first makes them. Both change `body_actions.py` and the router: one after the other.
- **Each thing gets its own wear (part G1):** only the list of worn pieces and the delta change. Price, row and goal stay.
- **Wounds in kinds:** no shared field; both change the apply step's stats and the daily count, so the second to merge reruns the other's scene. A hard hit both wounds and stops mending; that is wanted.
- **Crafting for sale:** a row and sort of its own at the same smith, told apart by step 1. It can make kits. A smith's skill later fills `quicker_with` or the price.
- **Coin kept back:** `TCK-20261226-REPAIR-CRAFT-AND-PAID-NEWS-SPEND-COIN-KEPT-FOR-MEALS-AND-A-BED` wants the same for repair; question 1 settles its repair part here.

## Still open
How a guard earns more than the 20 coins it keeps back is checked while step 4 is built.
