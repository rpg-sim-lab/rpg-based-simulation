---
status: historical
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261201-THE-SKILL-LEGALITY-CHECK-HAS-NO-CALLER-AND-READS-A-COOLDOWN-WRONG
phase: done
date: 2026-12-01
tags: [combat]
---

# TCK-20261201-THE-SKILL-LEGALITY-CHECK-HAS-NO-CALLER-AND-READS-A-COOLDOWN-WRONG

## Title
The skill legality check has no caller and reads a cooldown wrong

## Status
DONE

## Disposition
REPLACED

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
Settled 2026-12-27: remove it; done in TCK-20261227-SKILLS-BY-NATURE-AND-NEED, scope 6. Close this ticket with that one.

Filed by rpg-planner on 2026-12-01, post-M1, on rpg-designer's word. INSPECTED on main b7ae07560.

- `LegalityServiceV2.verify_skill_legality` (src/engine/legality.py:351) refuses a skill when `cooldowns.get(skill_id, 0) > 0`. The stored value is an absolute ready tick (src/engine/domain/skill_actions.py:104-113; the real refusal is `current_tick < ready`, :48), so the check would refuse a skill for good after its first use.
- It has no caller in src or tests (text search by name), so nothing in play is affected today. Its docstring cites PROG-077 and PROG-084.

## Scope
1. Either wire it right (tick-aware) where the routing judges a SKILL, or remove it. The designer rules which; then tests, docs and the parity rows that cite it.

## Out of Scope
- The act-proposal strip.

## Acceptance Criteria
- No uncalled, wrong cooldown rule remains, and PROG-077/PROG-084 cite code that runs.

## Related Tickets
- TCK-20261201-AN-ATTACKS-PROPOSAL-KEEPS-ITS-WEAPON-WEAR-AND-QUEST-PROGRESS-SO-BOTH-COUNT-TWICE
- overlap scan: search_docs and a text search of todos for verify_skill_legality. Nothing open covers it.

## Related Docs
- docs/parity_ledger/progression.yaml (PROG-077, PROG-084)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/legality.py, src/engine/domain/skill_actions.py

## Assumptions / Open Questions
- Wire or remove: the designer.

## Durable state, lifecycle and clocks
- None new.

## Problem
A dead legality check holds a wrong cooldown rule.

## Approach
Per the designer's ruling.

## Revert Path
Revert the change; nothing calls it today.

## Completion Note
Closed on 2027-01-01 with no work of its own: TCK-20261227-SKILLS-BY-NATURE-AND-NEED (#1529) removed the check. No code or test names it any more, and the parity rows PROG-077 and PROG-084 cite the skill action that refuses a skill that is not learned or not ready.
