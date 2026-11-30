---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261130-A-BODY-AT-ZERO-HP-STAYS-ALIVE-AND-ACTS-WHEN-TWO-NON-LETHAL-HITS-IN-ONE-TICK-TOGETHER-TAKE-ITS-LAST-HP
artifact_type: investigation
tags: [combat, lifecycle]
---

# Investigation

Written before code (rpg-implementer, 2026-11-30). Evidence labels: executed / inspected.

## Executed on main 6d7b8f93c (detached tree, scripts in /mnt/data2/rpg-measure/zero_hp_alive/, outputs beside them)
- Row A (actions-phase hit plus the opportunity group on the body's own step), script 809517ff (out_zero_hp.json): hp 9 to 12 end at hp 0, combat.alive True, active True, no death record, 0 rewards, for 3 generations. hp 5 to 8: DEFEAT, one reward. hp 13+: lives.
- AOE rows (zero_hp_alive_aoe_repro.py 47b459de, out_aoe.json): do not reproduce (the actions pass hands a sliding state). No AOE fix.
- Siblings (zero_hp_alive_siblings_repro.py d40cabf3, out_siblings.json) and E4/E1x (zero_hp_alive_e4_repro.py 14f6ab32, out_e4.json): E1/E3 and E4 reproduce: a hostile dead earlier this tick (E4: earlier in the SAME movement pass) still strikes the mover (E4: M2 hp 96, last_hit_attackers [1]; controls lawful/untouched). E1x: the reward for the M kill lands on the DEAD striker (combat.py:386; its evolution_points 0 -> 10).
- H rows (heals, out_heal.json e078f02d): H1 reproduces a dead body healing back to alive True: NOT in this ticket; own ticket TCK-20261130-A-DEAD-BODY-LEFT-ABOVE-ZERO-HP-HEALS-AND-READS-ALIVE-AGAIN.

## Inspected
- movement phase: pipeline_phases/movement.py:65-77 (_killed_this_tick), :261-266, :303; src/engine/movement.py:375, :393, :516, :536-560; combat.py:322-419 (resolve_multi_attack); legality.py:548-580.
- Death rule: ch02 "A kill is final within the tick", Bible 01 Death Attribution; divergences 2.230, 2.231.
