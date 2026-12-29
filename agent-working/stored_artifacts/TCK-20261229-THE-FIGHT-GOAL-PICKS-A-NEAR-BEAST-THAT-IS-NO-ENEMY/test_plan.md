---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY
artifact_type: test_plan
---

# Test plan

- Scene, real kernel, default flags, run_scenario (see the own-side scenes in the mechanic scenarios for staging; test bodies need bravery 0.5 and a faction_id): a human villager and one other kind of townsman (dwarf or elf) three tiles from a slime.
  - nothing happened: no fight goal on the slime and no blow in 60 ticks;
  - control: a held report that the slime struck a neighbour (or a hit): the fight goal names it.
  The final state decides, not a call count.
- AC2, unit on the scorer: for a low help value, the utility with a seen attack is never below the utility without one. As built: a kind that hardly helps is at 0 both times; a kind that helps goes from 0 to a wish.
- Unit, the reason function, one row each: faction hostile between peoples still true; prey; side attacker; hit lately either way; hunted by a hungry beast; a near fed beast that did nothing false; the other holds a report against me and nothing else: false.
- Existing: every test that stages a fight goal on a wild creature. A test that only stood on the catalogue verdict is restaged with a real reason; its expectation is never weakened. List each one with the reason.
- Pinned faction-verdict list; tests/architecture; unit engine, strategic, ai, tactical, combat, world.
