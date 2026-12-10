---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261205-CLOSE-CHECK-DOCS-REVERSE-FALSE-POSITIVES
artifact_type: investigation
tags: [ai, governance]
---

# Investigation: why condition 5 flags generated, folded and ride-along docs

Labels: executed = ran it; inspected = read source or output; nothing here was run against the 50-commit replay (that needs an S9).

## Evidence
- Replay classes, from the kept judgement output `/mnt/data2/tmp-u24/gate_job_replay/judge_reverse_classes.out` (inspected): over 17 flagged PRs the docs fall into: declared in folded form 25, undeclared hand-edited 25, generated view regenerated 16, parity-ledger entry updated but undeclared 12, named by a ride-along ticket file in the PR 6, named elsewhere in the closing ticket (a seventh shape, see below) a few. The ticket's rules (a), (b), (c) address folded 25, generated 16 and ride-along 6, about 47 docs, as the parent replay report counted.
- Code (inspected, `tools/gate_checks/post_close_check.py` at 40f51a393): `docs_reverse` l.259-278 reads only the closing tickets' `Files Changed` and `Related Docs`, matching `docs/[^\s`]+` tokens; `_path_touched` treats a touched entry as a directory only if it ends in "/". So a folded line (`docs/x/ a.md, b.md`) declares only the token `docs/x/`, and the touched `docs/x/a.md` is covered only if the flag logic uses the declared directory as the prefix: it does not (the reverse direction checks `_path_touched(declared, {touched})`, which is a prefix test of the declared path against a touched directory entry, the opposite way). Hence folded lines flag.
- `_GENERATED_DOCS_EXCLUDED_FROM_REVERSE_CHECK` is `{"docs/REGISTRY.yaml"}` only (done_checker_static.py l.809), a hand list of one.
- Generators with a docs output (inspected, grep of `tools/`): tools/mechanism_registry/generate_mechanism_{registry_view,priority_view,verification_view,system_rollup_view}.py and generate_mechanism_registry_html.py each carry a module-level `_DEFAULT_OUTPUT = _REPO_ROOT / "docs" / "brainstorm" / <name>`; tools/semantic_control_plane/generate_territory_control_view.py carries two (`_DEFAULT_OUTPUT`, `_COMBINED_DEFAULT_OUTPUT`); tools/perf/phase_inventory.py names `docs/performance/phase_inventory.md` only in its own regen command text; `docs/mechanics/content_usage_matrix.md` is written by `tests/unit/content/test_content_usage_matrix.py::test_generate_and_save_report` (l.116), not by a tools/ generator. No shared "generated" marker exists across these docs.
- Forward half: `_docs_forward` has no `_disposition` call, while `_condition_2` (l.217-231) does; #1001's flag is the gap (replay_report.md line 128).
- HEADER l.74-75 carries "owner practice while M1 is deferred"; docs/guides/delivery_process.md l.171-173 already carries the v4 sentence (inspected).

## Findings
1. A derived list is feasible for 8 of the 9 outputs by AST over module-level `*OUTPUT*` constants; phase_inventory needs the regen-command text; the usage matrix needs a rule for test writers or a marker. This is the one design choice left open for the planner (plan section 6).
2. The folded-form fix must be strict: only inside `Files Changed` / `Related Docs`, only with a directory token on the same line; the replay judged 25 docs from 4 tickets of exactly this shape.
3. Rules (a)-(c) do not change the other shapes: undeclared hand-edited 25 and parity-ledger-undeclared 12 keep flagging, which is the intended signal (the ticket's Out of Scope rules against accepting parity_ledger without naming the file).

## Docs Requiring Update
- `docs/guides/delivery_process.md`: its close-check paragraph was updated in #1082 (owner yes, #1045 7480898760).

Corrected after the merge, because the post-close check flagged the earlier "None required" line (1082#issuecomment-7484083745).
