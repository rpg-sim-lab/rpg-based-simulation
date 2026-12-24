---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS
artifact_type: plan
tags: [testing]
---

# Plan — TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS

1. `registry.move_rows(rows, findings, MoveRequest(old_file, new_file, symbol, new_symbol)) -> MoveResult(rows, moved, left)`. The target key is `(new_file, new_symbol or symbol, tool, rule)`; only `file` and `symbol` change (`dataclasses.replace`). A request object, because six arguments break PLR0913.
2. Refusals: the existing ones, plus `--as` without `--symbol`, the same file with the same name, and (through the target-key check) `--as` naming a symbol with no finding in NEW_FILE.
3. Without `--symbol`: rows that did not move go to `left` with "still found at old key" or "no finding at new key", and exit 0.
4. `ratchet.likely_moves`: also pair a rename (`is_rename_pair`: the same non-empty prefix with a different last component, or the same last component with a different class prefix). The report shows "S -> NEW_S (rename?)" and a `--as` command. Ambiguity counts both kinds.
5. CLI `--as`, the usage text, and a python_code_standard.md section 2 paragraph.

Scope guard: codebase/health/, tests/codebase/, python_code_standard.md only. No change to what `check` blocks, or to `tighten`/`seed`.
