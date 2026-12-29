# Project Instructions

Every session reads this file, so it holds only what every task needs and stays under 200 lines (a test checks it). The rest loads when it is needed:

| Before you | Read |
|---|---|
| close a ticket, or say that it is finished | the skill `closing-a-ticket`, or its file `.claude/skills/closing-a-ticket/SKILL.md` (closing steps, definition of done) |
| write a new ticket | `.claude/rules/tickets.md` (the format; it also loads when you read a ticket) |
| change game code, game data or a mechanics or engine doc | `.claude/rules/game-laws-and-docs.md` (which doc is the law for what; it also loads when you read such a file) |
| commit, push, open a PR, or wait for CI | `docs/guides/delivery_process.md` |

A rule loads by itself only when you read one matching file on its own, not two files in one command.

## Priority Order

1. Safety and user instruction
2. Repository architecture integrity
3. Traceability and workflow discipline
4. Tests and verification
5. Local convenience

## Hard Rules

* Do not act without validating context.
* Do not guess when uncertainty affects behavior or architecture.
* Do not ask questions already answered by repo patterns.
* Do not create hidden or implicit durable behavior.
* Do not mutate durable state outside authoritative flows.
* Do not break determinism.
* Do not expose raw domain models from APIs.
* Do not leave changes untested or untraceable.
* Every implement-ticket workflow run (including hotfix) must record a run entry and at least one event entry to `agent-working/agent-monitoring/`. Monitoring write failure must never fail the workflow.
* **Do not run grep, find, raw file reads, or spawn Explore agents for investigation before first calling `search_docs` (MCP) and `graphify query` for the topic.** These tools traverse inferred relationships and doc registries that raw grep cannot. Grep and file reads are permitted only as follow-up after the semantic search results are in hand.
* **Never edit an artifact to make an automated gate/check pass instead of fixing the underlying substance.** A gate's blocking result (`NEEDS_CHANGES`, `BLOCKED`, `NEEDS_HUMAN_INPUT`, a failing test, a failing validator, etc.) is correct information to report, not an obstacle to route around — stop and report it truthfully, even if it looks trivially resolvable. This applies at every level of agent delegation, including any sub-agent you spawn to carry out a step.
* **If you are a dispatched sub-agent (not the top-level orchestrator), never end your turn while your own `run_in_background` command is still running.** Nothing resumes you automatically, so the pipeline stalls until someone notices. Run the command in the foreground, or poll for its completion within the same turn.

## Context Scan (Mandatory)

Before any implementation or investigation (ticket creation, scoping, planning, "how does X work"), run these tools **in this order**:

1. `mcp__knowledge-search__search_docs` — semantic search over docs, tickets, and investigations. Always call this first.
2. `graphify query "<topic>"` — code structure, relationships, and inferred edges.
3. `python3 tools/knowledge_search.py query "<q>" --top-k 5` — fallback if MCP unavailable.
4. Then check: `agent-working/tickets/`, `docs/`, `agent-working/stored_artifacts/`, relevant code and tests.

Raw grep and direct file reads are **follow-up steps only** — they narrow down what the semantic tools already surfaced. Never start with grep.

Detect and stop on duplicate work, conflicting requirements, or architectural mismatch.

Start feature, design and architecture reviews from canonical specifications and documentation. Use recorded verification evidence and drift reports to establish review confidence. Inspect implementation selectively when evidence is insufficient, dependencies have changed, or risk requires independent verification. Do not infer implementation correctness solely from documentation freshness (rules: `docs/guides/delivery_process.md`, "Docs as the review source").

## Clarification Rule

Ask only if it changes outcomes: multiple valid implementations, unclear acceptance criteria, conflict with existing system, missing critical context. Otherwise, follow existing patterns.

## Workflow Rule

**Before work**

- Scan tickets, docs, stored artifacts, relevant code, and tests. Identify reuse opportunities and conflicts.
- Create `agent-working/tickets/inprogress/{ticket_id}.md`.
- **Standard/epic only:** Create `agent-working/stored_artifacts/{ticket_id}/` with `plan.md`, `investigation.md`, `test_plan.md`. They stay there; nothing moves at close. **Hotfix:** no artifacts, the ticket itself holds the intent.

**During work:** keep the ticket, plan and investigation aligned with the actual work and new findings. Validate continuously against repo patterns and architecture.

**After Work:** follow the skill `closing-a-ticket`. A ticket is not finished before its definition of done holds.

**Tiers** (pipeline per tier: `docs/guides/delivery_process.md`, "Tier Routing")

- `hotfix`: bug fix or minimal targeted change with self-evident intent.
- `standard`: any new feature, refactor, or substantive repair.
- `epic`: large multi-ticket initiative; scope only (tracks child tickets), no direct implementation.

**Commits:** reference the ticket ID in every commit: `TCK-YYYYMMDD-SHORT-SCOPE: Brief description of change` (`docs/guides/delivery_process.md`, "Commit Contract").

**Stopping:** before you propose `/clear` or end a session at a natural stopping point (a ticket closed, a batch handed off, a wait begun), check the reset boundary in `docs/guides/agent_session_reset_boundaries.md`. Over 250k context: reset at the next non-critical stop and take no new step or task until reset. A seat launched with the compaction window instead finishes its step, starts no new ticket and does not ask for `/clear`; at 275k without a compaction the reset rule applies again. Send heavy reads (logs, measurement tables, CI failures, long diffs) to a subagent and keep only its summary. A disposable background worker exits at the end of its step: it keeps no handover note, and these two rules do not apply to it.

## Worktree & Branch Isolation

**Default: one git worktree per unit of work**, not committing into a shared directory's current branch. Branch names never carry a date or phase number. Before switching branches in place, or if `EnterWorktree` refuses, follow `docs/guides/delivery_process.md` ("Worktree & Branch Isolation", "Branch Naming").

## Testing Rule

- Run relevant existing tests before claiming completion. Do not run the entire suite (`pytest tests/`) — scope to the domain under modification or use `pytest -m "not slow"`.
- Add or update tests whenever behavior changes.
- Prefer deterministic, isolated, readable tests. Test meaningful behavior, not superficial coverage.

**Required coverage:** normal flow, edge cases, failure modes, regression-prone paths.

**Architecture tests:** verify read-only logic did not mutate live state, authoritative application path was used, typed records serialize/deserialize correctly.

## Architecture Rule

### Core Boundaries

- Decision logic reads state. It does not authoritatively mutate durable state.
- Durable changes must be represented through typed records/updates.
- Authoritative application is the only place durable state should be committed.
- Shared world behavior should go through systems/registries, not scattered local hacks.
- API/routes present shaped read models through presenters/schemas, not raw domain objects.

### Durable State Rule

If something survives beyond the current tick or current function call, it must have a typed model, a stable location in entity/world/registry state, a defined lifecycle, inspection/debug visibility, and tests.

Do not store durable meaning in `reason` strings, free-form `metadata`, comments, or temporary local variables.

### Strategic/Tactical Rule

- Strategy owns enduring direction. Tactics own immediate execution.
- Do not solve strategic problems by stacking more tactical goal scoring.

### Uncertainty Rule

- Vague leads stay vague until evidence narrows them.
- Do not collapse investigation into exact coordinates too early.

## Authoritative Mechanics Rule

The **Mechanics Bible** (`docs/mechanics/`) and the **Engine Contracts** (`docs/engine/`) are the definitive sources for simulation laws, formulas, and pipeline behavior. When legacy behavior and the V2 Mechanics Bible disagree, the Mechanics Bible wins. When logic changes, update the corresponding doc in the same session. The full rule (divergences, citations, parity ledger) and the list of documents: `.claude/rules/game-laws-and-docs.md`.

## Proactive Tool Use

- Batch independent read-only checks (tests, greps, validators) into one call or one parallel batch.
- Searching across more than 3 files: an `Explore` agent instead of sequential greps.
- Editing or investigating `src/api/`: the skill `api-design-principles`.
- A traceback, test failure or unexpected runtime error: the skill `debugging-strategies`; in world assembly or content resolution (`src/worldassembly/`, `src/worldbuilding/`, `src/worldmodules/`, `src/content/`, `src/core/registries.py`) the agent `world-debugger` instead.
- A slow simulation tick or high-memory world assembly: the skill `python-performance-optimization`.
- A `git push` that triggers CI on an open PR: follow the checks to completion, and on a failure read the real logs before naming a cause (`docs/guides/delivery_process.md`, "CI Failure Triage").

### Needs the user (never on your own)

- **The `Workflow` tool** (`implement-ticket`, `investigate-simulation-result`, etc.): it spawns many agents and costs real tokens, so the user must ask for that scale. Offering is not invoking: when a plan becomes several tickets or a `agent-working/tickets/todos/<folder>/` is ready, briefly offer `/create-tickets` or `/implement-epic` with its rough cost and let the user choose.
- **Merging a PR, any push to `main`, deleting a remote branch, `git checkout`/merge to land a batch:** irreversible or visible to others, so the user decides. A seat's push of its own feature branch and its PR need its planner's check of the exact commit, not the user (`docs/guides/delivery_process.md`, "Who may push"); the lead merges PRs that change no game code (#1093 7836193209 item 6; same guide, "Who merges").

Single read or query tools are free to use. Multi-agent orchestration and anything that changes shared or remote state needs the user, except a planner-checked push of a seat's own feature branch and opening its PR.

### PR Lifecycle

`docs/guides/delivery_process.md`, "PR Lifecycle" (title and body: `tools/delivery/pr_render.py`). A squash-merged branch is finished and is never pushed to again. PR bodies carry no attribution trailer. Every PR closes at least one completed ticket; small no-code changes ride in the next PR on their track.

## Graphify Integration

The knowledge graph is in `graphify-out/`. For questions about how code is related, prefer `graphify query`, `graphify path "<A>" "<B>"` or `graphify explain "<concept>"` over grep. Worktrees read the main checkout's graph and never write it; the main checkout refreshes it after changes under `src/` or `tests/` (`docs/guidelines/agent_working_environment.md`, "Using the graphify graph").

`docs/REGISTRY.yaml` is a generated local copy, not a tracked file. Query it with `python3 tools/registry_query.py` before scanning raw directories.
