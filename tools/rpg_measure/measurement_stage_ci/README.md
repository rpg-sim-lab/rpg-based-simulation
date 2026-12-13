# Measurement stage kit: day/night, portable

TCK-20261213-A-MEASUREMENT-STAGE-RUNS-ITS-CELLS-IN-PARALLEL-ON-GITHUB-ACTIONS. Lives on the evidence branch only, never in a main PR.
`.github/workflows/rpg-measure-stage.yml` takes it by commit sha (input `kit_sha`).

| file | what it is | sha256 |
|---|---|---|
| `hunger_spy.py` | unchanged host copy | 739b23a523ab7d9003cc4f56d129329a1f21c1635fadd0f3c41b46d3a216c711 |
| `hunger_kit_config.json` | unchanged host copy | c2c266905c002dbd30f79f1ead945268c35faa990d27029b7516d790260c0f7d |
| `day_night_table_v5.py` | unchanged host copy | e5cf2bf3264233991865b69bf62d355ef63a1d69437e4b0195189a00a9f6ae5f |
| `day_night_spy_v4.py` | host v3 (5781acbf) with the kit directory read from `MEASURE_KIT_DIR` | b03e392896432e4e6d6978e7ca4ae96acd162a56aaf9bc0fb70d0d209d6d8903 |
| `run_cell.sh` | one cell, plain then spy; the host pieces of the v5 driver (busy_gate, systemd-run, frozen venv) are not here | 772013be16689de1b8452c486ba18b08093e7b50bb76f0d822e82e89487b69c5 |
| `stage_plan.py` | the matrix from the dispatch inputs; refuses a partial stage before the table | 84d421f4d0b5c700e752eba2d30548282a4e8fdc3ff591d8ef199ce03e70e8b4 |

A stage never mixes host and CI cells.
