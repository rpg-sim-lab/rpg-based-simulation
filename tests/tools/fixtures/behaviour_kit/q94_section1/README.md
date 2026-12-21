Fixtures for the behaviour kit's static-stage parsers, cut from the q94 kit's section 1 output (food-taboos-r2 `out_v1`, PR #1158's pair family), read-only copy.

- `health_head.out`, `health_base.out`, `contracts.out`, `mypy_clean.out`: byte copies of q94's `health.out`, `health_base.out`, `contracts.out`, `mypy.out`. No host path appears in them.
- `ruff_head.out`, `ruff_base.out`: q94 keeps ruff rows only after dropping line and column (`path: rule: message`). These are the same rows with a line and column put back (`path:<n>:1: ...`) and ruff's two closing lines, so the parser sees ruff's `--output-format concise` shape.
- `mypy_with_new.out`: the first three real rows of q94's `mypy_raw.txt` plus the kit's own summary line, standing in for a head that has new mypy errors.

q134_health/: byte copies of the `health_head.out` and `health_base.out` of a static-stage run (people-taboo `out_verify1`), where the head has one blocking complexipy row without a line (`route_interaction_intent`, 32 > ceiling 28) and base has none. No host path appears in them.
