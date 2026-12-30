---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-REGION-STORES-ITS-REAL-FACTION-AS-ITS-OWNER
phase: open
date: 2026-12-25
tags: [faction]
---

# TCK-20261225-A-REGION-STORES-ITS-REAL-FACTION-AS-ITS-OWNER

## Title
A region stores its real faction as its owner
## Status
OPEN
## Tier
standard
## Type
refactor
## Priority
P2
## Route
R3
## Estimate
files 20; src large; layers 4
## Request Summary
A region stores its owner as one of four legacy groups. The swamp tribe, the orc clan, the goblin warband and the wild beasts are all the same one, the monster horde. So nothing can tell the tribe's own swamp from a town that any of the others has conquered. The owner decided that a people may attack strangers standing on its land (#1093 8067514804, answer 1); that needs a true owner. Asked for by rpg-designer on 2026-12-25, read in source, nothing run. The Bible (regional sovereignty chapter) names this as a storage limit that ends with a typed owner.
## Scope
1. A region stores the id of the faction that holds it. The declared holder (`controlling_faction` in the content) starts as the owner for the swamp regions too, not for towns only.
2. One home for the fact. The faction's own territory list starts empty and is a second record of the same thing: remove it, or derive it from the regions.
3. State in the plan what else ownership changes, reader by reader: whom a building there serves, who pays its upkeep and takes tax, suppression, conquest and liberation at -50 / +50 influence.
   One more reader (2026-12-29): the starting knowledge of a camp's members (TCK-20261220-ORCS-HAVE-NO-NON-PEOPLE-FOOD-THEY-KNOW-OF-OR-CAN-REACH) asks whom the content declares as the holder. Then it asks the stored owner, so camps too must start with their declared owner, and towns can ask for the side instead of coin.
4. The build stops refusing a town declared for a faction of the monster horde.
5. The people's half of the intruder rule, here or right after: a people's ground is a region it holds.
## Out of Scope
The intruder rule for own land. New wars. Who wins a region.
## Acceptance Criteria
1. Real kernel, two factions of the old horde group: the tribe's region is not the orcs' region, and after a conquest the new holder is named, not a group.
2. An old save loads, and its owners become a defined value (say which).
3. Every reader named in Scope 3 has a row: same result as before, or a stated change.
4. With Scope 5: a townsperson on the tribe's swamp, seen by a tribesman, counts as an enemy; on a town that the horde has conquered it does not.
## Related Tickets
- TCK-20261224-A-TRESPASSER-IS-NEVER-TREATED-AS-ONE-BECAUSE-NOTHING-DETECTS-TRESPASS
- TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL
- TCK-20261222-UNPOPULATED-FACTIONS-COIN-GOES-TO-A-BUCKET-GUESSED-FROM-THE-NAME
## Related Docs
docs/mechanics/regional_sovereignty.md; docs/plans/systemic_world/own_land_goal_design.md ("Intruders")
## Related Stored Artifacts
None yet. The plan needs a design-fit review (saved state) and goes to rpg-designer before code.
## Related Code Areas
The readers and writers of `owner_faction_id` (about 20 files under src, most in the engine, the world build and the state presenter)
## Assumptions / Open Questions
Normal priority, not ahead of the cognition slices (rpg-designer).
The unused penalty on strangers in a suppressed region is taken out before this (rpg-designer, 2026-12-25). Once the owner is real it may return as a held state with its factor in data, for strangers on held ground.
## Durable state, lifecycle and clocks
The region's owner changes its type in saved state; the checkpoint needs a migration rule. No clock.
## Problem
Four groups cannot say who holds a region.
## Approach
Plan first: type, one writer, the readers' table, then the swamp regions.
## Revert Path
Revert the commit; saves written after it need the inverse map.
## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
