---
status: historical
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION
artifact_type: investigation
tags: [combat, lifecycle]
---

# Investigation: TCK-20261130-A-SEEKER-KILLED-THIS-TICK-MAY-STILL-PAY-FOR-INFORMATION

Written at close (2026-11-30): this ticket was a repro-only investigation, so the artifact records what was done and found; it was not written before the work.

Question: paid_information (src/engine/pipeline_phases/paid_information.py:99) reads alive and active from the tick-start state, so a seeker killed this tick may still be sold information.

Evidence label: executed (rpg-implementer, main 6d7b8f93c, detached real worktree). Evidence: /mnt/data2/rpg-measure/kill_final_repro/ (scripts _common.py 784436d0, kill_final_interaction_repro.py 24895c5c, kill_final_paid_information_repro.py 23cd5f44; outputs out_interaction.json 38b609b8, out_paid_information.json b633a3514).

Result: the coin claim does not reproduce: the purchase is emitted (paid_information.py:172) but debits 0 for the living control and the dead seeker alike, because it has no payee (src/core/conservation.py `_service_result`, `is_no_payee`; divergence 2.217). The dead seeker's 100 goes to its corpse by the death transfer; total 150 to 150. The lead and the project removal on a dead body are class (B), post-M1. The free purchase is its own ticket, TCK-20261130-A-PAID-INFORMATION-PURCHASE-CHARGES-NOBODY-BECAUSE-ITS-SOURCE-IS-A-BODY-NOT-A-BUILDING.
