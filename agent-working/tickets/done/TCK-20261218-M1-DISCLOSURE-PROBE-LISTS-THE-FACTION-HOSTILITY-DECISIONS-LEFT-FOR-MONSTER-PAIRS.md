---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
phase: done
date: 2026-12-18
tags: []
---

# TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Title
A probe lists every faction-hostility decision left for monster pairs, so a new name-reading decision shows red

## Status
DONE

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
- `tools/test_architecture/faction_verdict_scan.py` (new): AST scan over the gating packages of `name_switch_scan.SCAN` (reused, not copied). Rows are (file, symbol, callee, kind): kind is `call`, `ref` (a callee read without a call, as `filter(perceived_hostile, xs)`, `key=relation`, `check = svc.are_entities_hostile`) or `compare` (a `==`, `!=`, `is`, `is not` of two faction-id reads). Callee set (testing-planner's Mechanism, rpg-planner's list): faction_hostile, relation, perceived_hostile, is_feeding_kill, attack_allowed, are_entities_hostile, is_hostile_compat. Scope is dotted through nested functions as name_switch reports it (so `has_hostile_at` is `LegalityServiceV2.check_flanking.has_hostile_at`, and the nested helper at intelligence.py:342 is its outer method `fused_strategic_pass`).
- Review changes (testing-planner, rpg-planner agreed): (1) non-call references are counted as `ref` rows; (2) a bare name counts only where the module imports the callee (aliases included) or defines it at module level, so a local, parameter or comprehension target named `relation` is not a row. The first version matched bare names anywhere and produced six false `ref` rows (a NemesisRelation variable in src/domains/campaigns); that was a matcher defect, fixed in the scan and not by an `excluded` entry.
- `tests/architecture/faction_verdict_sites.yaml` (new): 29 call rows, each with a reason from rpg-planner's site list v1 (sha256 30ce9d32564a43a58cc07cfa9f8fe5fefe199c77037e943d635c3f64b4e2d717, measurement disk) citing #1093 7836541049 and TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS. `serves.serves` is `pair: false`. `excluded` is the R2 root alone (content_semantics/faction.py are_entities_hostile -> is_hostile_compat; its callers are pinned). rpg-planner's second internal (relation.py:259) gives no row and has no entry. The header states the limits (dynamic dispatch, getattr, rebinding by assignment and packages outside SCAN are not seen), the generic-name rule, and that lane A's item 2 PR2 changes rows in its own diff.
- Coverage: every site in rpg's list lies in ai, domains, engine or systems, all in SCAN, so the scan was not widened.
- `tests/architecture/test_faction_verdict_sites_are_pinned.py` (new): real tree equals the pinned rows; a new site, a higher count, a gone site, a lower count and a stale excluded entry each fail; unit cases for each callee, an alias, an attribute call, four `ref` forms, same-faction compares (4 operators), nested scope, module scope, count of two, and negatives.
- Ride-along: `merge()` in `tests/architecture/state_digest_probe.py`: `constant` wins over `unexercised`, with one unit case (#1165 7837702152).
- Rows come from `python -B -m tools.test_architecture.faction_verdict_scan --rows` (AST only).
- AC2, the disclosure line: placement is rpg-planner's. `m1_disclosure.md` does not exist yet (it is the record ticket's file). rpg-planner put its verbatim line in TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE Scope item 4, commit 5158b04a1ab880c9658a474f5c8c44d618096d0c on its local branch rpg-planner-filings-after-1164 (unpushed; it rides rpg's next filings PR). No record-ticket edit here. This ticket and #1093 7836541049 are named in that line.
- Evidence labels: the 29 rows and reasons are "inspected" by rpg-planner (its words: rows and reasons inspected, not run); the test cases ran on GitHub CI only. No local pytest, no host slot.

## Test Summary
CI by workflow_dispatch on 7d3da05b72aaa6bd7c3ae039f673d444af843c9e (run 50576419612): every lane success, Code health SARIF (advisory) and Scenario lane skipped by their path filters (Architecture / docs / static, Tools a-e and f-z, Type check, Code health, Unit lanes, Integration all green). A direct AST check of the real tree against the yaml gave zero problems before each push.

## Files Changed
tools/test_architecture/faction_verdict_scan.py (new); tests/architecture/faction_verdict_sites.yaml (new); tests/architecture/test_faction_verdict_sites_are_pinned.py (new); tests/architecture/state_digest_probe.py; tests/architecture/test_state_digest_probe_perturb.py; this ticket and its staging artifacts.

## Completion Summary
AC1 met: the real-tree test and the new-site unit case pass on CI. AC3 met: the scan's positives and negatives pass, mypy and code health are clean, tests/architecture passes. AC2: rpg-planner's line is in the record ticket's Scope item 4 (commit 5158b04a1ab880c9658a474f5c8c44d618096d0c, its local branch, unpushed). Known limits are in the yaml header. Not verified: dynamic dispatch and getattr callers. The six false `ref` rows of the first matcher were fixed in the matcher, not excluded.
