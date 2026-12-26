---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
artifact_type: test_plan
tags: [cognition, combat]
---

# Test Plan

Unit (`tests/unit/engine/test_danger_reports.py`): own hit and felt hit renew, awake and asleep, other fields unchanged; the memory counts from the last hit (held at +300, gone at +301; with no hit, from the report's own tick); a refused blow and a no-hit update renew nothing; a hit with another body renews nothing; a sourceless report is not renewed; a hit on the would-be forget tick keeps the report.

Real kernel (`tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py`): the attacker is struck, is placed out of reach at tick 250 and back at tick 351, having struck nobody (wolf against slime, spider against slime: no predation either way); an unbroken fight from tick 1 to 480 (guard against wolf, wolf against spider), no control; a guard under half health flees though its report was kept.

Existing: every test file naming `danger_reports`, `tests/mechanic_scenarios`, `tests/architecture`, code health.

## Proof Plan
| Claim | Proof | Control |
|---|---|---|
| A defender takes the fight up again when the attacker comes back | a blow within the engagement hold of tick 351, two kinds | renewal switched off (`_hit_between` returns False): no blow after the attacker left |
| An unbroken fight lasts past the report's first life | a blow after tick 351, no gap over the engagement hold | none: it goes on without renewal too |
| The memory counts from the last hit | unit: hit at 250, held at 550, gone at 551 | no hit: held at 301, gone at 302 |
| Renewal does not stop flight | hits kept the report, then under half health and one bite: flees | whole: does not flee |

The attacker is placed by hand once away and once back. In every row its readiness is put back before each tick. The flight row also puts the wolf's hp back, and its bite is written into the hit record once, not dealt by the wolf.
