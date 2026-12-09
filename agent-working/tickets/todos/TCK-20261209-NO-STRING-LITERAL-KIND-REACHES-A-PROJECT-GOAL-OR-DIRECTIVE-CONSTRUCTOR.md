---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261209-NO-STRING-LITERAL-KIND-REACHES-A-PROJECT-GOAL-OR-DIRECTIVE-CONSTRUCTOR
phase: open
date: 2026-12-09
tags: [cognition]
---

# TCK-20261209-NO-STRING-LITERAL-KIND-REACHES-A-PROJECT-GOAL-OR-DIRECTIVE-CONSTRUCTOR

## Title
Typed kind boundaries: no string-literal kind reaches a ProjectState, goal or directive constructor

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Request Summary
Owner direction 2026-12-09 (#1045 7539452891, point 3).

The guild-quest bug class: a record was built with a plain string kind that no goal could match, so it never became current (TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT). Related older finds:
- TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS
- TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND
- TCK-20261207-PERSONALITY-BIAS-KEYS-NAME-GOAL-KINDS-THAT-DO-NOT-EXIST

The cause is shared: ProjectState.kind is typed ProjectKind (src/core/strategic.py:435), but the frozen dataclass does not check it at runtime. Constructors still pass literals, e.g. kind="quest" and the objective kinds "investigate", "clear_threat", "gather" in src/systems/world_systems/quests.py:66-152 (inspected, rpg-planner worktree 2026-12-09).

Filed by rpg-planner on 2026-12-09 at the owner's direction, relayed by lead-planner-u24. Sized for the owner's R1/R2 route. Not dispatched until rpg-planner places it.

## Scope
1. Inventory every construction of ProjectState, ObjectiveState, goal records and directives in src/ whose kind argument is a str literal or a str-typed value. Each row gives file:line and the matching enum member, or "no member" (a defect).
2. Weigh the two options in plan.md and pick one:
   - (A) In src: a typed boundary. __post_init__ coerces a str to its enum and raises a named error on an unknown value, or a typed constructor or factory is the only allowed path. Cost: a runtime check on construction. Behaviour: a bad kind fails at load or construction instead of silently never matching.
   - (B) In codebase/: an ast-grep rule under codebase/rules/ that bans a str literal as the kind= argument of these constructors, with rule-tests. Cost: static only. It misses a str that arrives through a variable. codebase/ is codebase-planner's path: if (B) is chosen, rpg-planner flags it to codebase-planner, who owns the rule.
   - Both together are allowed: (A) for correctness, (B) as an early signal.
3. Fix each inventoried literal to its enum member. A literal with no member is a defect: list it, and fix it in its own commit with a test.
4. A test per constructor: an unknown kind fails with the named error (A), or the rule-test catches a literal (B).

## Out of Scope
- Kinds of bodies (species/entity kind) and content ids: these are data-driven strings by design (kinds by properties).
- Renaming enum values.

## Acceptance Criteria
- No str literal reaches a ProjectState, ObjectiveState, goal or directive kind in src/ (the inventory is re-run at close and shows 0).
- The chosen guard (A and/or B) is in place with tests. An unknown kind fails loudly.
- No gate world's proof digest moves, unless that is named and approved by the owner (canonical kind values must not change).

## Related Tickets
- TCK-20261207-GUILD-QUESTS-ARE-STORED-WITH-A-KIND-NO-GOAL-CAN-MATCH-AND-NEVER-BECOME-CURRENT
- TCK-20261028-MAPPED-GOAL-KINDS-NEVER-MATCH-THEIR-OWN-PROJECT-RECORDS
- TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND
- TCK-20261207-PERSONALITY-BIAS-KEYS-NAME-GOAL-KINDS-THAT-DO-NOT-EXIST
- TCK-20261209-COGNITION-FIRST-A-VERDICT-PASS-ON-DORMANT-FLAGS-AND-DEAD-PATHS (sibling)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/core/state.md
- codebase/README.md (if option B)

## Related Stored Artifacts
- none

## Related Code Areas
- src/core/strategic.py, src/systems/world_systems/quests.py, src/ai/goals/, src/systems/strategic_systems/, codebase/rules/ (option B, codebase-planner)

## Assumptions / Open Questions
- Coercing in __post_init__ must keep canonical serialisation byte-identical (the enum value equals today's string). Check this with a digest equality run under an S9.
- Line numbers are from 2026-12-09; re-check them at plan time.

## Durable state, lifecycle and clocks
No new durable state. Kinds already serialise as their string values; the guard must not change that.

## Problem
Typed kind fields accept plain strings at runtime, so a wrong or unmatched kind fails silently, as in the guild quests.

## Approach
Inventory, then pick a guard (src validator and/or ast-grep rule), then fix the literals and add tests.

## Revert Path
Revert the guard commit. The literal-to-enum fixes are behaviour-neutral where the values are equal.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
