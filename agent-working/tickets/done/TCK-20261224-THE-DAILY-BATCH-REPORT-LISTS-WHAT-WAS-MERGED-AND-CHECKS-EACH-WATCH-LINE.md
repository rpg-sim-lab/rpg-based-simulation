---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-DAILY-BATCH-REPORT-LISTS-WHAT-WAS-MERGED-AND-CHECKS-EACH-WATCH-LINE

## Title
The daily batch report lists the game changes merged since the last batch, and says for each watch line whether it was seen

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 11; src 0; layers 1

## Request Summary
Source: owner decision #1093 8039611449 (an exception to the process-ticket freeze). Status: ready.

Several game changes merge between two daily batches. The reader of the report must know which ones, what each should show in a full world, and what would be wrong.

## Scope
1. **List.** The report lists every first-parent merge between the reference batch and this one that touches src/, data/ or config/: short sha, PR number and title. The merge walk of the SimQ nightly report is shared, not copied; its own scope stays as it is.
2. **Watch line.** Optional lines in the PR body (hand-written Review notes; a PR may have several), read through the GitHub API with `pull-requests: read` on the report job only:
   `Watch: <what a full world should show>. Wrong if: <what would be wrong> [count=<event>; wrong=<event>]`
   The part in brackets is optional. A line counts when it starts with `Watch:`, after an optional list marker, once HTML comments are stripped; so the hint of an unfilled template is not a line. A listed merge without a line reads "no watch line"; a body that could not be read reads "PR body not read". PR text is untrusted: it is shown escaped and shortened, and never executed or put into a shell command.
3. **Counts.** Each cell records how often each event type and each cause-record row kind occurred, for all of them, not only the watched ones. The report then says per world:
   - `wrong` occurred: seen and wrong, with the count;
   - `count` occurred, and `wrong` is named and did not occur: seen and fine;
   - `count` occurred and no `wrong` is named: seen, read by hand;
   - `count` did not occur: never happened;
   - no bracket part: read by hand;
   - a name that the code does not know as an event: "unknown event", never "never happened".

   Decided at plan review (testing-planner, 2026-12-24): `wrong` without `count` is allowed ("seen and wrong", or "wrong not seen" when every
   cell was read); "seen and fine" for the batch needs every cell read; a plain name is an event, a cause-record row is `record:<kind>`; the
   name is printed beside "never happened"; carried lines are read from the newest earlier batch, the merge range starts at the last good one.
4. **Carry over.** A line that no world has shown is carried into the next batch's report, with its age, for at most 7 batches. It is then listed once as "never seen" and dropped. A line seen in any world is dropped after that report.
5. **Hint for authors** (agreed with agent-working-planner-u24, who reviews these files; its own commit, built by agent-working-implementer-u24-2): the text of `_REVIEW_NOTES_PLACEHOLDER` in `tools/delivery/pr_render.py` (keeps "UNFILLED"), the Review notes comment of `.github/pull_request_template.md`, and two or three lines beside the SimQ coverage paragraph of `docs/guides/delivery_process.md`: the form, "optional, blocks nothing", the owner id. A test: a body with a Watch line and one without it both pass the lint.
6. The runbook gets the format, the meaning of the results and one example.

## Out of Scope
- `tools/delivery/templates/pr_body.md` and `pr_body_lint.py`; any check that asks for the line.
- Any check that turns the batch red or blocks a merge. A watch line never changes the verdict.
- A new event in src/.
- New hard rules or SimQ checks from an important line: decided at the milestone.

## Acceptance Criteria
1. On the real range bfb9d6e15..98e397773 the list has exactly the merges that touch the three folders; the ticket names them.
2. Planted lines give each of the six results of scope 3. A wrong result leaves the verdict and the exit code unchanged.
3. A malformed line is listed as malformed, with its PR. A failed GitHub read is listed and changes nothing else. The report does not fail.
4. A cell with no data gives "not read" for its world, never "never happened".
5. Carry over: planted sequences of batches show a line seen, a line dropped after 7, and a summary from before this change without the new fields.
6. The added time and the size of summary.json per cell are measured on one real cell and stated.

## Related Tickets
- TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
- TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES

## Related Docs
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/nightly_batch_metrics.py`
- `tools/test_architecture/nightly_batch_runs.py`
- `tools/test_architecture/nightly_batch_compare.py`
- `tools/rpg_measure/simq_nightly.py` (`merge_range`)

## Assumptions / Open Questions
- The replay's event list is complete at the end of a run; to be checked in the plan, a channel that drops events is named in the report.
- The report job checks out the whole history, or is changed to do so.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The report gives one compare link; nobody can see from it which change should have shown what.

## Approach
List the merges from git, read the watch lines from the PR bodies of those merges, and look its names up in generic event counts that every cell records.

## Revert Path
Revert the one commit; the report shows the compare link again.

## Implementation Notes
- `nightly_batch_watch` (standard library): lines, parsing, results per world, carry over. State in `summary.json` under `watch`.
- Counts come from the recorder's `event_count_by_type` (every offered event, before shedding or queue drops), handed to the metric module as
  `RunArtifacts.event_stats`. The event file can lose events; a cell that lost any is named. `events_lost` is not compared between runs.
- `merge_range` of the SimQ nightly takes a `scope`; its default is unchanged.
- Without a reference batch the merges are not listed; carried lines are still judged. Any failure in the section is printed, never raised.
- A known event name is one a cell counted or a string literal in `src/` (there is no registry).

## AC1: the real range
bfb9d6e15..98e397773 gives 20 merges: #1326 and the other test or tool merges are left out; listed are #1325, #1322, #1312, #1323, #1314,
#1316, #1320, #1313, #1275, #1310, #1311, #1308, #1305, #1304, #1303, #1289, #1295, #1296, #1294, #1278.

Review changes (testing-planner): an unreadable earlier summary or a failed listing no longer loses carried lines; a body never read is dropped
after 7 batches; runbook examples use real names, with a test. `repeat_differences` keeps comparing `events` and `rows`: a name search found no event type that depends on wall time (not measured), so a
difference from one seed is worth seeing.

Slip on record: two smoke runs of the new tests imported `src` on the host without a slot (through `merge_range`'s module, `simq_nightly` ->
`simq_pillar_compare`; a few seconds each, no simulation). The runner now imports that module only when it walks the merges.

## Test Summary
Host job q464 (shared branch head ad6c63f4a) was red on `test_rpg_gate_non_eating`: its fake kernel had no event recorder, which `run()` now reads; I had
not run the test files that name `rpg_gate_run`. Fixed in that test only; a real kernel without a recorder still fails.
The cases of `test_nightly_batch_watch.py` passed on this host called directly, without pytest and without `src`; CI has not run. Ruff reports only
docstring, parameter-count and naming rules on the changed tool modules.

## AC6: one real cell (host job q461, `crowded_frontier` seed 42, head f92df882a)
summary.json grows by 1,893 bytes per cell (the cell is 8,700 bytes; 65 event types, 9 row kinds, no events lost). Added time: counting the
996 cause-record rows took 0.2 ms of the cell's 5.5 s metric time (the cell's wall time was 448 s). Twelve worlds on two seeds add about 45 KB.

## Files Changed
- `tools/test_architecture/nightly_batch_watch.py` (new)
- `tools/test_architecture/nightly_batch_runs.py`, `nightly_batch_metrics.py`, `nightly_batch_compare.py`, `rpg_gate_run.py`
- `tools/rpg_measure/simq_nightly.py`
- `.github/workflows/nightly-batch.yml`
- `docs/testing/nightly_batch_runbook.md`
- `tests/unit/tools/test_nightly_batch_watch.py` (new)

## Completion Summary
