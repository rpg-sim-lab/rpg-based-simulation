---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-LAUNCHER-STARTS-EACH-SEAT-ON-THE-MODEL-ITS-FUNCTION-RUNS
phase: done
date: 2026-12-25
tags: [process-improvement]
---

# TCK-20261225-THE-LAUNCHER-STARTS-EACH-SEAT-ON-THE-MODEL-ITS-FUNCTION-RUNS

## Title
The seat launcher sets no model, so a planner can start on the implementers' model

## Status
DONE

## Tier
hotfix

## Type
feature

## Priority
P2

## Route
R1

## Estimate
files 6; src 0; layers 1

## Request Summary
Owner rule #1093 8056112941 (2026-12-25), both hosts by the lead's reading: implementer seats run Sonnet 5.6 or a newer Sonnet; planner and designer seats, the leads included, run Opus 5.6 or a newer Opus. It holds from each seat's next launch. The launcher passes no model, so a seat gets the user's default (Sonnet today) unless someone sets ANTHROPIC_MODEL by hand.

## Scope
1. One table in the role registry gives the model alias per function: planner and designer opus, implementer sonnet. The registry check refuses a function without an entry.
2. `tools/sessions/launch.py` passes `--model` from that table, for a new session and for `--resume`. The dry run shows it.
3. `launch.py --model <name>` overrides the table for one launch and prints one line that names the rule it departs from.
4. A headless implementer worker gets its function's model the same way.
5. The launch section of the reset-boundaries guide says where the model comes from, with the rule's comment id.

## Out of Scope
The user's settings.json and its default model; subagent models; switching a seat that is already running (the owner does that with /model); which seats have the compaction window.

## Acceptance Criteria
1. A test over every role in the registry: the launch command names the alias of the role's function, once, for a new launch and for a resume.
2. A test: `--model` on launch.py replaces the alias and prints the line.
3. A test: the worker's start command names the implementer alias.
4. Shown on u24 with the installed CLI: what `opus` and `sonnet` resolve to (5.6 or newer), that `--model` wins over a set ANTHROPIC_MODEL, and that the 283,000 auto-compact window still fits the context size each alias gives. If an alias resolves to a smaller context window, stop and report before choosing another name.
5. The related launch, twin and card tests pass.

## Related Tickets
TCK-20261225-COMPACTION-WINDOW-FOR-THE-LAST-FOUR-U24-SEATS (the same command builder)

## Related Docs
docs/guides/agent_session_reset_boundaries.md ("Launching a role"), docs/guidelines/session_roles/functions/

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/launch.py (`build_command`), tools/sessions/roster.py, tools/sessions/validate.py, registries/session_roles.yaml, the headless worker start, tests/tools/test_session_launch.py

## Assumptions / Open Questions
- An alias follows "or newer" without an edit per release; a full model name would not. That is why the table holds aliases.
- A worker is an implementer, so the lead's reading of the rule covers it. The rule itself does not name workers.
- Until this lands, lead-planner-u24 sets the model by hand.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The owner's rule on models depends on a person remembering an environment variable at each launch.

## Approach
Read the alias from the role's function and pass it on the command line.

## Revert Path
Revert the commit; launches use the user's default model again.

## Implementation Notes
- `function_models` in `registries/session_roles.yaml`; `Role.model` carries the alias; `validate.py` reports `model-missing`.
- `build_command` appends `--model`, so new, resumed and headless-worker sessions all get it. `launch.py --model` prints a note only when it differs from the alias.
- Aliases checked on u24 only. Ubuntu's CLI version resolves its own aliases and was not checked; a host whose CLI maps an alias to an older version would not meet "5.6 or newer".

## Test Summary
- Criterion 4, u24, Claude Code 2.1.358, two `claude -p` prompts: `--model opus` with `ANTHROPIC_MODEL=sonnet` ran `claude-opus-5-6`; `--model sonnet` with `ANTHROPIC_MODEL=opus` ran `claude-sonnet-5-6`. So `--model` wins, and each alias reports a context window of 1,000,000, above the 283,000 auto-compact window. Both were print mode, not an interactive or resumed session.
- The 65 tests/tools files that load the roster, import the session tools or name the guide: 2034 passed (light runner). After a one-line type fix in roster.py, the launch, roster, worker, twin and card files passed again.
- `python3 -m tools.sessions.validate`: 0 findings. mypy: no new error in the changed files. ruff: the new findings are the test files' existing annotation style.

## Files Changed
- registries/session_roles.yaml
- tools/sessions/roster.py, validate.py, launch.py
- docs/guides/agent_session_reset_boundaries.md
- tests/tools/test_session_launch.py, test_session_roster.py, test_session_headless_worker.py

## Completion Summary
The launcher now starts each seat on the model its function runs: Opus for planners and designers, Sonnet for implementers. No real seat was launched; a running seat keeps its model until its next launch.
