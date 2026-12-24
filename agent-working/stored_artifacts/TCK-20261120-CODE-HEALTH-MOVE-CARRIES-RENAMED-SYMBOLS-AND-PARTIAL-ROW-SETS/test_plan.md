---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS
artifact_type: test_plan
tags: [testing]
---

# Test plan — TCK-20261120-CODE-HEALTH-MOVE-CARRIES-RENAMED-SYMBOLS-AND-PARTIAL-ROW-SETS

- Rename pairing: the two shapes are paired; bare->bare, both parts changed, and nested defs are not; in place; ceiling and rule guards; ambiguity with a plain move; the report and summary text.
- `--as`: a re-key with every other field byte-identical (reviewed, retiring_ticket, added_date set); in place; refusals (no finding at the new name, no `--symbol`, same key, old key still found, target row exists, over the ceiling).
- Partial set without `--symbol`: moved rows re-keyed, left rows listed with their reasons.
- Property: a refusal matrix (old found x new value x target row x mode, 96 cases). A refusal changes nothing; a move keeps the payload multiset, and no moved value is over its ceiling; plus a guard that some cases move.
- CLI end to end in the conftest scratch repo: `--as`, the partial move exits 0, and `--as` without `--symbol` exits 2 and writes nothing.
- Regression: the existing move, ratchet, CI-summary, staged-ratchet, edit-hook and blocking-policy test files; the full tests/codebase after the host GO; `codebase.health check`.
