---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
phase: open
date: 2026-12-18
tags: []
---

# TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Title
A probe lists every faction-hostility decision left for monster pairs, so a new name-reading decision shows red

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 5; src 0; layers 1

## Request Summary
Owner #1093 7836541049 item 1: item 7 (why each monster kind fights) is deferred to P5's lead-in, so milestone 1 closes with monster-pair faction hostility disclosed, not met, against §12.3 ("no decision reads a role, kind or faction name"). The ruling comes "with a disclosure line and a probe that lists the faction-hostility decisions, so any new name-reading decision shows as a red". Filed by rpg-planner under TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH.

## Scope
1. Find the probe's home first: the item 11 name-check probe (tests/architecture name_switch_allowlist) may already cover faction-name reads; if faction_hostile's id comparisons are not literal name switches, it does not, and a new pinned list is needed. Route the tests/architecture part to testing-planner.
2. The probe enumerates each decision path that reads a faction verdict for a monster pair (faction_hostile before the appraisal, and any other), pins the list, and fails on any entry not in it.
3. A disclosure line for m1_disclosure.md citing the pinned list and the owner ruling.

### Step 1 resolved (testing-planner 2026-12-18, inspected at main 0fa906562; rpg-planner agreed)
The name-switch probe does NOT cover this. Its scanner flags literal names (strings, `EntityRole`/`Faction` members, ints) compared, matched or looked up on a role, kind or faction subject. It passes id-against-id compares and content relation lookups by design: see the negative cases in `tests/architecture/test_no_name_switches_in_decision_paths.py` (`a.identity.faction_id == b.identity.faction_id`, `content.relations[...]`). `faction_hostile` -> `is_hostile_compat(source_faction, target_faction)` and the `get_faction_id_str(a) == get_faction_id_str(b)` compare in `src/engine/hostility.py` have exactly those shapes. So this needs a new pinned list.

### Mechanism (testing-planner's; implementer: testing-implementer, after kit ticket 1)
- `tools/test_architecture/faction_verdict_scan.py`: an AST scan of every `src/` module in a package `name_switch_scan` classifies as gating. It reuses that module's package classification and does not copy it. It records each call to a callee in a named set of faction-verdict functions, and each `==`/`!=`/`is`/`is not` compare whose both sides are calls to a faction-id reader (same-faction compares). The output is one row per (file, enclosing symbol, callee or `same_faction_compare`) with its count. The callee set is a module constant that rpg-planner supplies (below), never inferred.
- `tests/architecture/faction_verdict_sites.yaml`: the pinned rows `file, symbol, callee, count, reason, ticket`. Every row's reason cites the disclosure (#1093 7836541049), and its ticket is TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS. The header says the list can only shrink: "done" means it is empty at P5's lead-in.
- `tests/architecture/test_faction_verdict_sites_are_pinned.py`: the real scan equals the pinned list exactly, the way the name-switch allowlist test works. A new site or a higher count fails with "new faction-verdict decision". A site that is gone or lower fails with "remove or lower the row in the same change". Unit cases on a tmp tree: a direct call, an aliased import, an attribute call, a same-faction compare, and negatives (a call outside a gating package, a faction-id read that is not compared).
- CI only: the scan reads source and imports no `src` (AST), so the CI-instead-of-host ruling applies and no host slot is needed. Static checks run locally.

### Contents (rpg-planner's, with lane B)
The callee set and each row's reason. Take them on main AFTER item 6 R2 merges: R2 deletes the same-faction PREDATION veto and the `species_of==` branch in `hostility.relation()`, so rows pinned before then would hold a removed site. Starting set: `faction_hostile`, `is_hostile_compat`, same-faction compares via `get_faction_id_str`, and any reader of `FactionDefinition` hostility/relations data in a decision path. rpg-planner reviews the rows. testing-planner reviews the mechanism.

## Out of Scope
Removing the faction verdicts (that is item 7, at P5's lead-in).

## Acceptance Criteria
1. The pinned list matches the code on the record commit; adding a new faction-name read anywhere in a decision path makes the probe red. Shown by: the real-tree test passing on the branch, plus a unit case that adds one call in a tmp gating module and gets the "new faction-verdict decision" failure.
3. The scan's unit cases (positives and negatives under Mechanism) pass on CI; mypy and code health are clean; tests/architecture passes.
2. The disclosure line exists and names this ticket and #1093 7836541049.

## Related Tickets
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE (needs this before the record)
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES
- TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS (item 7, deferred; it retires what this probe pins)
- overlap scan: 2 hits, none duplicate (the grown-monster newborn default is unrelated)

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.5 (amendment 2026-12-18)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/hostility.py (faction_hostile, read only); tools/test_architecture/name_switch_scan.py (package classification, reused); tools/test_architecture/faction_verdict_scan.py, tests/architecture/faction_verdict_sites.yaml, tests/architecture/test_faction_verdict_sites_are_pinned.py (new)

## Assumptions / Open Questions
Resolved 2026-12-18: it does not; new pinned list (see Scope, Step 1 resolved). Rows wait for item 6 R2's merge.

## Durable state, lifecycle and clocks
N/A: a test-time probe.

## Problem
Without a pinned list, the disclosed monster-pair faction hostility could grow silently after milestone 1.

## Approach
Pinned list of the remaining faction-hostility decision sites, checked by a test.

## Revert Path
Revert the test commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
