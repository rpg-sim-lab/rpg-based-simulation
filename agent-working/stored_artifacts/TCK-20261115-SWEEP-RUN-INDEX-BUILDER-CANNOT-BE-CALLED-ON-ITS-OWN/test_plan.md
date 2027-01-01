---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261115-SWEEP-RUN-INDEX-BUILDER-CANNOT-BE-CALLED-ON-ITS-OWN
tags: [observability]
---

# Test plan

1. `tests/unit/observability/test_run_index_builder.py`: keep the refusal asserts. Then, with run 1's manifest and report still gone, call `build_sweep_index` alone and assert two records, run 1 first, run 1 `FAILED` with health score 0.0 and `ticks_completed` equal to the requested ticks, run 2 unchanged, and a summary with one failed run. The old test re-ran the seeds, so it never checked the fallback values; these are stronger.
2. Same file or a new one: after an untouched sweep, calling the builder again leaves both files byte-identical.
3. A hand-made sweep dir, no engine run: a manifest that is not JSON, a report with missing keys, and an `anomalies.json` with a bad second element.
4. Before and after, once, result in the ticket: with the OLD code run one small sweep into a folder on /data, copy the two index files, then run the NEW builder on that same folder and `cmp` them. Two separate sweeps cannot be compared: health scores depend on host speed.

Scoped run: `tests/unit/observability/test_run_index_builder.py tests/unit/observability/test_scenario_sweeper.py tests/unit/observability/test_run_set_repository.py tests/integration/observability/test_multi_run_index_flow.py tests/integration/observability/test_sweep_execution_flow.py tests/integration/observability/test_world_farm_run_id_rules.py`, `--basetemp` on /data. CI runs the rest of tests/unit and tests/integration observability (AC 3); ask rpg-planner-ubuntu before running those folders here.
