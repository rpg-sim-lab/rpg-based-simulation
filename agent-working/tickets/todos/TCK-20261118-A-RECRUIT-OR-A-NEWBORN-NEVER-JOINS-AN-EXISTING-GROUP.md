---
status: active
layer: systems
authority: P1
audience: agent
ticket_id: TCK-20261118-A-RECRUIT-OR-A-NEWBORN-NEVER-JOINS-AN-EXISTING-GROUP
phase: open
date: 2026-11-18
tags: []
---

# TCK-20261118-A-RECRUIT-OR-A-NEWBORN-NEVER-JOINS-AN-EXISTING-GROUP

## Title
An accepted recruit, or a newborn, never joins an existing group: formation of a new group is the only membership write

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
This is backlog, not M1. rpg-designer-ubuntu ruled on 2026-11-18 that it should be filed, during the births natural-path work (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND). The priority is a placeholder until the rule owner reads SOC-05. See Assumptions.

`GroupSystem.update_groups` (src/systems/world_systems/groups.py) writes group membership in two ways:
- For an existing group, it keeps or drops members (alive, active, cohesion radius × 2). It never adds one.
- It forms a new group from ungrouped entities that hold a live contract with each other (`_gather_formation`, `_formation_partner`, :324; the membership write is :306).

Cooperation's accept path, `CooperationDecisionService.find_pending_incoming_offer` / `accept_pending_offer` (src/domains/cooperation/services.py:65-105), takes a RECRUITMENT offer into posture JOIN_PARTY, for an acceptor that is not already in a group. Nothing puts the acceptor into the recruiter's existing group.

Evidence, all on urban_political s42 unless stated:
1. **An accepted recruit lands in no group.** The 1000t head-arm trace runs urban_political_42_1000_{221212_b8ac1205, 236015_0adc1b9f, 274566_38c36b9f} were made on an older births head; the exact sha isn't in run_manifest.json.
   - Entity 28, already in group 10018 with 10 since t918, offers cnt_recruit_28_8_917 at t918.
   - Entity 8 accepts it at t919, and its RECRUITMENT milestones complete at t943/968/993.
   - Entity 8 has no group event in any of the three runs.
   - Every group's joins fall on its formation tick: 46 joins over 19 groups per run.
2. **S9 cell 1** (2000t, s9-d9b0bfdbc-001, head and main): 0 joins into an existing group in either arm. members_at_end ⊆ members_at_first for 54/54 groups per arm.
   - Positive controls: the row-derived sets equal the recorded sets, and a planted join is found by the detector.
3. **S9 cell 2** (5000t, s9-56dd071ea-002): formation works for a newborn, and a join into an existing group is unseen.
   - Human CHILD 31 was in 6 formation-made groups, the last with its mother.
   - Groups' lifetimes are at most 98 ticks on both arms.
4. **The controlled natural-path births test** (crowded_frontier s42, a goblin newborn of a mother in live group 10004): over 400 ticks the newborn never entered its mother's group.

## Scope
1. Rule first. Ask rpg-designer, the world-rules owner, for the reading of SOC-05 (docs/world_rules/social-lineage/social-relations.md: "the helper joins the requester's task"). Does an accepted helper join the requester's group when the requester is in one?
   - If yes, a recruit that lands in no group breaks an accepted world rule. Raise the priority, and the fix is a join path.
   - If no, record why, and whether a family join, a newborn into its mother's group, is wanted as a separate design item.
2. Count, on the gate worlds: accepted RECRUITMENT offers whose recruiter is grouped, and the share whose acceptor enters any group within the contract's life.
3. Then fix or record as ruled. If a join path is added, cover the newborn case and the cohesion rules for a joining member.

## Out of Scope
- Any M1 births item. The births PR discloses this and cites this ticket.
- Acceptance criteria for an offer (trust, need, faction): D-09 in docs/plans/deferred_tuning_decisions_register.md.
- How many ACTIVE recruit contracts a pair holds: TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE.

## Acceptance Criteria
1. rpg-designer's SOC-05 reading is recorded word for word, and the priority is set from it.
2. The counts in Scope 2 are in investigation.md with run, seed and commit.
3. If a join path is ruled in, a test shows an accepted recruit joining a grouped recruiter's group through the engine path. The Mechanics Bible ch07 and the parity ledger match.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261101-A-PAIR-HOLDS-MANY-ACTIVE-RECRUIT-CONTRACTS-AT-ONCE
- TCK-20260912-PARTY-FORMATION-REACHABILITY-INVESTIGATION
- TCK-20261118-BIRTHS-BALANCING-PASS

## Related Docs
- docs/world_rules/social-lineage/social-relations.md (SOC-05)
- docs/plans/deferred_tuning_decisions_register.md (D-09)
- docs/mechanics/07_social_political_dynamics.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND/owner_births_scope_and_rpg_designer_6a_extinction_rulings_2026-11-18.md (sections 17-19: check 1, the 10018 source check, cell 2)
- agent-working/stored_artifacts/TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND/rpg_designer_ubuntu_births_natural_path_scenario_2026-11-18.md

## Related Code Areas
src/systems/world_systems/groups.py, src/domains/cooperation/services.py, src/domains/cooperation/phase.py

## Assumptions / Open Questions
- The priority (P3) is a placeholder, not a judgement. It is set from rpg-designer's SOC-05 reading, per rpg-designer-ubuntu: "Don't presume either way."
- An optional read-only diagnostic of a newborn's contracts and offers is held at /data/vboxuser/births-runs/diag-join/diag_join.py (sha256 3b56df09…). It is informational for this ticket only.
- owner: rpg-planner (u24) after landing (lead-planner-u24, relayed by lead-planner, 2026-11-18). After it lands on main, u24 links it to TCK-20261118-A-SUBJECT-WITH-A-STANDING-HELP-NEED-RE-DECIDES-SOLO-EVERY-TICK. u24 expects the gap on the same cooperation path: phase.py JOIN_PARTY promotes an OFFERED contract, then GroupSystem.update_groups forms a NEW group from it. It is not M1 unless rpg-designer rules it HARD.

## Implementation Notes
None yet.

## Test Summary

## Files Changed

## Completion Summary
