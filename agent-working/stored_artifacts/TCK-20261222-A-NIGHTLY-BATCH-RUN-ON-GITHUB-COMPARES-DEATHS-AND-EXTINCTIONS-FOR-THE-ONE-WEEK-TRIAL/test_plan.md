---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL
artifact_type: test_plan
tags: [testing]
---

# Test plan

Nothing run yet.

## Proof Plan
**Expected effect:** one nightly batch of 24 cells with people's deaths, person-days, extinctions and hard-law breaks per cell, compared with the last good batch and the baseline; a missing cell is red. No simulation behaviour changes.

**Level:** unit (rules, lookup, metrics on made-up records) and one short real kernel run.

**Proof kind:** tests in CI; a run of the workflow itself and a repeat on the same commit.

**Oracle source:** the trial text (#634 comment 7952322902, sections 3 and 4), `is_person`, and `cause_record_reader deaths`.

**Selected commands:** CI for `tests/tools/test_nightly_batch_*.py`, static checks and `tests/architecture`; the three GitHub runs of plan section 2.

## Tests (made-up records and counts unless said)
- Rules, both sides of each threshold: deaths up, person-days down, 8 v 8 and 8 v 16, zero spread, lost in 4 against 5 more seeds; t critical values at df 14 and 22.
- Not measured: no record, no footer, lost rows, a missing cell, a missing reference: red, never 0.
- Person species equals `is_person` for every species in the content.
- Tally equals `cause_record_reader deaths`, `REMOVED` apart; body-days with a start body, a birth, a death and a removal.
- One real short kernel run: record read, planted hard-law violation counted.
- Reference choice: an alarmed night is skipped, a cleared one is taken, a dispatch run is never taken.
- The workflow file has no `push` trigger (fails while the temporary one is there, by design).
- The gate's harness sources and config are unchanged (diff check in review).
