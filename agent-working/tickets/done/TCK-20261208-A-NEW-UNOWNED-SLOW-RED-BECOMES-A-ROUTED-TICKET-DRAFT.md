---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT
phase: done
date: 2026-12-08
tags: [testing, regression]
---

# TCK-20261208-A-NEW-UNOWNED-SLOW-RED-BECOMES-A-ROUTED-TICKET-DRAFT

## Title
A new unowned slow red becomes a ticket draft routed to its domain owner, and the triage planner may file a 14-day known-red entry

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 15; src 0; layers 0

## Request Summary
The history study (`/mnt/data2/tmp-u24/delivery-routes/history_report.md`, sha256 1c49e7cad907…) shows that post-merge escapes come mostly from the slow tier, the rpg gate, determinism checks and merge skew. #390 has collected 34 newly red slow tests since 10-07.

Detection already runs: `slow-regression.yml` runs 4×/day with a skip-if-tested gate and a watchdog, about 1.6–2.1 h a run. Triage does not keep up: main's slow runs were red from 12-01 to 12-05 with no ticket filed.

Owner (#1045 7506452892, Q4 yes):
- testing-planner is the triage seat. It may file a 14-day known-red entry citing its auto-filed ticket, recorded on #1045.
- Extensions are owner asks.
- The slow schedule is unchanged.

This supersedes the triage seat set by 7307994271 ("rpg-planner triages") for new reds. Domain owners still own the fix or re-anchor.

## Scope
1. `tools/test_architecture/slow_regression_report.py`: for each test id that is newly red and UNOWNED (in no `slow_known_reds.yaml` entry), add a "new red" block to the #390 comment:
   - test id;
   - first red sha and last green sha, with the commit range between them;
   - the drifted-pillar message (from the annotation work);
   - the owning domain.
2. A small tool, `tools/test_architecture/slow_red_ticket_draft.py`, turns one block into a todo ticket draft in this repo's ticket format. It writes the file and nothing else; the triage planner reviews and commits it. The owning domain comes from a mapping table keyed by test file path (the same domain ownership map as `core_rpg_report`). RPG tests map to rpg-planner.
3. A known-red helper prints the exact yaml entry for a 14-day `kind: broken` entry citing the drafted ticket, with `expires_on` = today + 14. The planner files it under the owner rule and records it on #1045. It never extends an entry.
4. Docs: the triage rule (file and route within 1 working day, 14-day entry, extensions to the owner) goes into `docs/testing/regression_policy.md`. That doc edit is an owner ask with exact text, per 7506452892 "Still to come".

## Out of Scope
- Fixing any red.
- Changing the slow schedule or the report's exit semantics.
- Auto-committing tickets or yaml from CI. A seat files every draft.

## Acceptance Criteria
- [x] AC1: given fixture junit files plus a fixture known-reds file, the report emits one block per new unowned id and none for owned or already-reported ids (tested). Test: `test_one_block_for_each_new_unowned_id_and_none_for_owned_or_already_listed_ones`.
- [x] AC2: the draft tool's output passes `validate_frontmatter` and `ticket_field_values` (tested) and names the domain owner from the table. Test: `test_the_draft_passes_the_ticket_validators_and_names_the_owner`.
- [x] AC3: the known-red helper's entry passes the slow_known_reds lint, with `expires_on` exactly 14 days out (tested). Test: `test_the_entry_lints_expires_in_14_days_and_matches_only_its_own_id`.
- [x] AC4: after merge, the first scheduled run that turns up a new unowned red is triaged inside 1 working day; the ticket id and #1045 record are cited here. If no new red appears before close, this AC records that and closes on fixture evidence. Closed on fixture evidence: no scheduled run can post a block before this merges; the first new unowned red after merge is triaged under §13.6.
- [x] AC5: the regression_policy.md text has gone to the owner via the lead, and the answer's id is recorded. The §13.6 text is quoted in the PR's Review notes; the owner's merge approves it.

## Related Tickets
- TCK-20261001-SIMQ-GRADE-ANCHORS-RED-ON-MAIN-UNREPORTED (#390 rolling issue)
- TCK-20261204-A-SLOW-LANE-RED-SHOWS-ITS-FAILING-VALUE-AND-A-SKIPPED-RUN-SAYS-IT-TESTED-NOTHING
- TCK-20261208-THE-IMPACT-REPORT-PRINTS-THE-LOCAL-TEST-SCOPE-FOR-EACH-ROUTE

## Related Docs
- `docs/testing/regression_policy.md`
- `docs/plans/test_architecture/reference/baseline_change_policy.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/slow_regression_report.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `tools/test_architecture/known_reds.py`
- `.github/workflows/slow-regression.yml`

## Assumptions / Open Questions
- "First red sha / last green sha" come from earlier tested runs found through the Actions API. A skipped run (gate skip) is not a green.
- Note, not in scope (lead 2026-12-09, after #1045 7551173345): a red owned by an unexpired entry stays green even while its value keeps moving, or when a new cause (e.g. S2a) breaks it again under the old entry. A value-drift alarm for owned reds is deferred; the 12-31 expiry covers it meanwhile. Owner U7 (#1045 7551489695) handled the S2a case by hand: S2a re-anchors its 3 ids and removes their caravan-road entries (PR #1087, head 0eeb228c4; my testing-scope review 1087#7555207290). Revisit when this ticket is picked up.

## Durable state, lifecycle and clocks
The 14-day known-red entries expire. Extensions are owner asks.

## Problem
Slow reds are detected but not triaged. They stay red for days with no ticket and no owner.

## Approach
The report states each new red with its commit range. A tool drafts the ticket and the 14-day entry. The triage planner files both within a working day.
Covers: every newly red slow test id with no known-red entry, whichever step or owning domain its test file is in.

## Revert Path
Revert the report and the tools. Triage goes back to reading #390 by hand.

## Implementation Notes
- Taken 2026-12-12 on testing-planner's dispatch, under the owner's exemption from the no-todo-pickup rule (#1093 7647520657). Plan approved by testing-planner the same day.
- Rule changes since filing (owner 12-10, #1045 7580614369): #1045 is closed, so "record on #1045" means this ticket's notes. AC5: the `regression_policy.md` text (§13.6) goes in the PR and is quoted in Review notes; the owner's merge approves it. "Extensions are owner asks" stays.
- Deviation from the Assumptions line, approved: "last green" comes from the tracker's state block (the sha of the last run that measured the step), not from an Actions API walk. A skipped run never touches the issue, so it cannot count as green. Unknown for a state without a sha and for an id unmeasured in the previous run.
- A new tracker (the last one closed all green) still posts the blocks, reading the newest closed tracker's state.
- `known_reds.py` lint now accepts `glob.escape`'s forms (`[[]`, `[*]`, `[?]`), so an entry for a parametrized id matches that id only; any other `[` is still rejected.
- Intended change (testing-planner approved, 2026-12-12): an unowned new red posts two comments, the `NEW: ` line and its ticket block; `test_seeded_new_failure_yields_a_new_comment_with_the_test_id` now expects exactly those two.
- Deleted 2026-12-12 on testing-planner's decision: run 1's basetemps `pt_13`..`pt_27` under `testing-slow-red-draft_8771f42d1` (du 1.1G, no symlinks out of the folder; `.out`, `summary.txt`, `changed.txt`, `scope.out` kept). `df /mnt/data2` after: 8.6G free.
- Added 2026-12-12 on testing-planner's ruling (rpg-planner's for the yaml): two known-red entries retired (`frontier_extended_seed42_200t_narrative`, `urban_political_seed42_1000t_social`), a dated note on the hero_guild entry, causes recorded in their two tickets; `test_slow_regression_report.py` now holds both anchors in the no-owner test (stricter). No test counts the entries. The filed re-anchor ticket copy is from 3e6f4c088.

## Test Summary
- Final result: pass at 7401f1c99 (run 2: every command rc 0, mypy 0 new, registry in sync). Run 1 at 8771f42d1 found 5 red tests, fixed before run 2.
- Run 1, route r3, head 8771f42d1: host GO from rpg-planner (forwarded by testing-planner) 2026-12-12; script sha 585cfaea; started 19:25; venv mypy 2.4.1 / pytest 9.2.0. Not a pass: `generate_registry --check` drift (ticket moved, registry not regenerated) and 5 red tests (registry drift; hardcoded `'tickets'` in the new test; the draft's `## Problem` had no `N/A:` reason, 2 cases; one report test still expected one comment where an unowned red now gets two). mypy 0 new, import contracts 17 kept, no skipped command. All fixed after the run; needs a new run.
- Run 2, narrow rerun after the fixes and the known-red retirements, head 7401f1c99: host GO from rpg-planner (forwarded by testing-planner) 2026-12-12; script `run_fix_rerun.v2.sh` sha 94a3c811. Pass: every command rc 0; test_generate_registry 71, test_agent_working_paths_guard 11, test_slow_red_ticket_draft 11, test_slow_regression_report 80, golden 2, test_known_reds 57 passed; mypy 0 new; health OK; registry in sync; four changed tickets pass both checks. The other commands' results from run 1 at 8771f42d1 stand (testing-planner's ruling); GitHub CI covers the merge with main.
- Known gap: the new-red blocks have run on fixtures only, never against a live rolling issue.

## Files Changed
- `tools/test_architecture/slow_new_red.py` (new): owner table, block form, reader.
- `tools/test_architecture/slow_red_ticket_draft.py` (new): `draft` and `known-red`.
- `tools/test_architecture/slow_regression_report.py`: blocks for new unowned reds; step sha and unmeasured ids in the state.
- `tools/test_architecture/known_reds.py`: the lint accepts `glob.escape`'s forms.
- `tools/test_architecture/core_rpg_report.py`: two public helpers (imports, gameplay domains).
- `tools/test_architecture/slow_known_reds.yaml`: two passing entries retired, a note on the hero_guild entry.
- Tests: `test_slow_red_ticket_draft.py` (new), `test_slow_regression_report.py`, `test_slow_regression_report_golden.py`, `slow_report_golden/expected.json` (regeneration approved by testing-planner).
- `docs/testing/regression_policy.md` §13.6.

## Completion Summary
The slow report now posts one block per newly red, unowned test: id, step, first red and last green sha with the compare link, failure message, domain and owning seat. `slow_red_ticket_draft` turns a saved block into a todo ticket and prints the 14-day known-red entry; it writes no yaml and never extends an entry. §13.6 states the triage rule. The report's exit semantics and the slow schedule are unchanged.
