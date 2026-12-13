---
status: active
layer: testing
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT
tags: []
---

# test plan

Written at close (2026-12-12); it records what was planned in plan.md section 6 and what ran.

## Unit (tests/unit/ai/test_starving_search.py)
Extra rings by hunger and cap; homed and unhomed tiers; swept marks kept as rings grow; night probe at and below the line; night pull factor and sleep against a night search; night mark life and a night miss; load checks; the mark written now is never evicted; an empty ring takes the nearest remaining region; the strain changes only a body without night sight.

## Runs
- Targeted directories, mypy, import contracts, code health and architecture on 8038e8db; the one failing test re-run green on a36d7eec (test-only change).
- tests/integration and tests/mechanic_scenarios on 824a10b5. Two phase9_mining failures there were DuckDB out of memory on this host.
- Three gate worlds base against head (measure and death spy), see investigation.md.
- Full suite: CI on the PR.
