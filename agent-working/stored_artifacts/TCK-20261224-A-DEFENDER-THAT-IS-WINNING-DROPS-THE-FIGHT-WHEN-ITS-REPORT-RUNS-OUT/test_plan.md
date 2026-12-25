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

Unit (`tests/unit/engine/test_danger_reports.py`): own hit and felt hit renew, awake and asleep, other fields unchanged; a refused blow and a no-hit update renew nothing; a hit with another body renews nothing; a sourceless report is not renewed; a hit on the would-be forget tick keeps the report.

Real kernel (`tests/mechanic_scenarios/test_a_defender_that_keeps_hitting_keeps_its_report.py`): two kinds (guard against wolf, wolf against spider); felt hit only; a guard under half health flees though its report was kept.

Existing: every test file naming `danger_reports`, `tests/mechanic_scenarios`, `tests/architecture`, code health.

## Proof Plan
| Claim | Proof | Control |
|---|---|---|
| Own hits keep the report | hits in ticks 200-249 and 450-499, report present at 700, two kinds | no hits after 250: present at 500, gone at 560 |
| A felt hit keeps it | holder never strikes, is bitten in 200-249, present at 400 | never bitten: gone |
| Renewal does not stop flight | hits kept the report, then under half health and bitten: flees | whole: does not flee |

The hit windows are made by moving the attacker between ticks, and hp and needs are restored each tick. The bite in the flight row is written into the hit record, not dealt by the wolf.
