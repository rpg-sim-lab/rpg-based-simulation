---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-HAS-ITS-OWN-ATTACK-AND-DEFENCE
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read from the code on 2026-12-29 (inspected, not run).

- One attack number exists. A magical skill today: attack + 0.9 x intelligence x power, so strength, weapon, class and wounds all count for a fireball. "Elemental" and the fallback for mixed skills have no row that uses them.
- The skill sum is called in two places: when a body lists the blows it knows, and when the skill lands. Both hand in the stored attack and the attributes.
- The defence is read in two places: the choice of a blow takes the target's stored defence, the damage sum reads it from the defender. High ground, flank, cover, hunger and exhaustion are factors around both and need no change.
- One function gives the wear of weapon and armour. The skill blow uses it through the one resolution of a blow; the plain blow at several bodies and the group blow call it themselves and stay physical.
- The gifts of a breakthrough and of a class are added to the attributes only inside the derivation of the stats. Nothing in the simulation grants either yet, so the shared helper changes no number today.
- The second sum in the genetics file is used by tests only. It is not part of this change.
- The content file of elements knows the names; fire is one of them.
