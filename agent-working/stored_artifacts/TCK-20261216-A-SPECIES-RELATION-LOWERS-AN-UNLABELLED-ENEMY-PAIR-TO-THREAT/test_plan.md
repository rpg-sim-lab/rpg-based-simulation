---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261216-A-SPECIES-RELATION-LOWERS-AN-UNLABELLED-ENEMY-PAIR-TO-THREAT
artifact_type: test_plan
tags: []
---

# Test plan

Unit (`tests/unit/content_semantics/test_relation_species_projection.py`): an enemy by fallback stays enemy with a contextual entry; a neutral fallback is raised to threat only; both with confidence and records asserted. The existing ally-label and same-faction guards stay.

Real kernel (`tests/mechanic_scenarios/test_a_species_feud_does_not_hold_back_an_enemy_of_alignment.py`): a swamp lizardfolk against a cult human, and a merchant human against a cult dragonkin, 7 tiles apart: the subject chooses the fight from beyond 5 tiles. Control: the same body in the spirit court; nobody fights it from that far.
