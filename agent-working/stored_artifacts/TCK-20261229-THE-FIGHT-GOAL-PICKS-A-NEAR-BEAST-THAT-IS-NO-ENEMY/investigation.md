---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-FIGHT-GOAL-PICKS-A-NEAR-BEAST-THAT-IS-NO-ENEMY
artifact_type: investigation
---

# Investigation (planner, read in the code, nothing run)

- The fight goal lists a perceived body when the catalogue calls the pair hostile, with the pair's real distance and engagement. A contextual threat is hostile within 5 tiles, which is the goal's whole view, so any near beast of a "threat" faction is listed.
- The tactical layer (`perceived_hostile`) and the attack law (`attack_allowed`) set the faction verdict to "no" as soon as one of the two is a wild creature (decision 47). So the goal can name a body that the body may not strike, and the strike comes as soon as something else makes it legal.
- `relation` already gives faction hostile, prey, attacker of the own side. The law adds two facts about the pair: a recent hit either way, and "the other hunts me".
- A villager with a low help value who saw the wolf bite a neighbour has a weighed reason; one who saw nothing has the unweighed catalogue reason. That is why the first is less willing today.
- `faction_hostile` asks the perception gate again; the neighbours handed in are already perceived, so the answer is the same and the cost is one gate call per neighbour. Mention it if a cheaper existing form fits.

**Correction (2026-12-29, after the fresh review):** a body the attack law refuses gave no goal before either (the goal checks the pair's permission), so the old verdict showed mostly where the beast alone had a reason.
