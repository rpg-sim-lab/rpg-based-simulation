---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS
artifact_type: plan
phase: done
date: 2026-12-20
tags: [testing]
---

# plan for TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS

## Files
1. `tools/test_architecture/faction_verdict_scan.py` (new): `CALLEES` (module constant), `FACTION_ID_READERS`, `scan_source(source, rel)`, `scan_tree(root)` and `group`. It reuses `name_switch_scan.SCAN` and `top_level_packages`; scope naming copies name_switch's dotted scope by reusing its visitor scope idiom (own small visitor: the name_switch `_Visitor` is private and switch-specific). Row key: (file, symbol, callee), with `same_faction_compare` as a callee name. An aliased import (`from x import faction_hostile as fh`) is resolved through the module's `ImportFrom` aliases; an attribute call (`svc.faction_hostile(...)`) counts by attribute name.
2. `tests/architecture/faction_verdict_sites.yaml` (new): header (the list only shrinks; done = empty at P5's lead-in), `rows` (file, symbol, callee, count, reason, ticket, `pair`), and `excluded` (file, symbol, callee, reason). Each row's reason cites #1093 7836541049; ticket is TCK-20261109-M1-EACH-MONSTER-KIND-DECLARES-WHY-IT-FIGHTS. The reasons come from rpg's list v1 (cited as "rpg-planner's site list v1 (sha 30ce9d32), measurement disk"; no host path in a tracked file). `serves.serves` carries `pair: false`.
3. `tests/architecture/test_faction_verdict_sites_are_pinned.py` (new): real tree equals the pinned rows exactly ("new faction-verdict decision" for a new site or a higher count; "remove or lower the row in the same change" for a gone or lower row); a stale `excluded` entry fails; every row has a reason and the two tickets; unit cases on a tmp tree.
4. Ride-along: `merge()` in `tests/architecture/state_digest_probe.py`: `constant` wins over `unexercised`; one unit case (cites #1165 7837702152).
5. The disclosure line (`m1_disclosure.md` is rpg territory): drafted in the PR body, and rpg-planner is asked to OK its wording or place it. It names this ticket and #1093 7836541049, and carries one sentence on R2 (are_entities_hostile reads the faction verdict with no perception gate and no wild exemption).

## Decisions
- Scan scope: `name_switch_scan.SCAN` packages (ticket Mechanism), all of which cover rpg's sites.
- Excluded list is data in the yaml, not code (rpg).
- Count is per (file, symbol, callee); a wrapper that calls a callee (hostility.relation -> faction_hostile) is its own row.
- No `src` import; AST only. CI only, no host slot, no local pytest.

## Order
1. Scan + unit cases. 2. Run the scan on the tree through CI to write the rows (no local pytest; the throwaway AST script gives the 30 rows now). 3. yaml. 4. Real-tree test. 5. merge() ride-along. 6. Disclosure draft to rpg. 7. CI, then close.

## Acceptance map
AC1: real-tree test + the "new faction-verdict decision" unit case. AC3: unit cases (positives and negatives) + mypy + code health + tests/architecture on CI. AC2: the disclosure line draft naming this ticket and #1093 7836541049, in the PR body and in rpg's doc.

## Review changes (testing-planner 2026-12-20, rpg-planner agreed)
- The scan also counts a callee read without a call (`filter(perceived_hostile, xs)`, `key=relation`, `check = svc.are_entities_hostile`) as a `ref` row; rows carry a `kind` column (call, ref, compare). One unit case per form.
- On main the scan's `ref` rows are six: a local variable or parameter named `relation` (a NemesisRelation) in src/domains/campaigns. They go in `excluded` with that reason; the matcher is not narrowed. Pinned: 29 rows; excluded: 7 (the R2 root faction.py are_entities_hostile -> is_hostile_compat, whose callers are pinned; and the six).
- Rows come from `python -B -m tools.test_architecture.faction_verdict_scan --rows`; the real-tree test on CI confirms equality. Limits are in the yaml header.
- Second review change (testing-planner): a bare Name counts as a callee call or ref only when the module binds it to the callee (an import, aliases included, or its own module-level def). Locals, parameters and comprehension targets do not. The six `relation` ref rows are gone, so `excluded` is the R2 root alone; the 29 call rows are unchanged.
