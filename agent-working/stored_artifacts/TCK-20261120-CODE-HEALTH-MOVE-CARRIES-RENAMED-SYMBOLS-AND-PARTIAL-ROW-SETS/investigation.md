---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS
artifact_type: investigation
tags: [testing]
---

# Investigation — TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS

- `move_rows` (registry.py) built the target as `(new_file, *row.key[1:])`: the symbol was fixed, so a rename could never match. With `--symbol` it raised on the first unmoved row; without `--symbol` it already left unmoved rows in place, but silently.
- `likely_moves` (ratchet.py) grouped new findings by `(symbol, tool, rule)`, so a renamed definition was never proposed.
- Callers of `move_rows`: `__main__._cmd_move` and tests/codebase/test_code_health_move.py only (grep across the repo).
- The intelligence split (#987) shape: `StrategicIntelligenceSystem.infer_blockers` -> `infer_blockers` in another file, which is the "class prefix dropped" rename shape.
- Self-lint: `ruff check codebase` must stay clean (test_codebase_self_lint.py). The code-health gate scans src/ only.
