---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
tags: [process-improvement]
---

# Investigation: design-fit mode (read-only, 2026-12-17)

Executed: search_docs, graphify query, git fetch/show/diff/log, gh pr view and two gh api comment reads, route.py, a YAML read of mechanisms.yaml. Inspected only: tests, workflow, docs. No pytest, no src import, no eval run.

## 1. Reviewer card and constraints
- `.claude/agents/architecture-reviewer.md`: 8,586 chars. Frontmatter `tools:` Bash, Read, Write, ToolSearch, search_docs, Agent, Skill, SendMessage, TaskStop.
- Modes: two, with no selector field. Default is plan review ("What to Review"); "Post-Implementation Verification" applies when the caller says so and injects static-check JSON. The caller's prompt picks the mode.
- Inputs: plan.md or inline plan. "Registry Lookup" tells it to read every active architecture doc of the plan's layer. design-fit must state that this section does not apply to it, or the reading is unbounded.
- Output: APPROVED/NEEDS_CHANGES/BLOCKED, findings, parity ids, chapters, `summary` of 200 chars.
- Pins that must survive: exact tools list (tests/tools/test_wave1_agent_tools_frontmatter.py:68-84, :99; no Edit, Artifact or disallowedTools); strings "Open every changed test file" and "`tests_read`" (test_arch_verify_test_quality_findings.py:280).
- Other readers: test_agent_ops_dashboard_glossary.py:184 reads live `.claude/agents/*.md`; test_session_agent_generator.py:73 only rejects `session-*.md` there. test_prescan_mandate_instruction_draft.py:123 diffs a pinned commit, not this change.
- No generator or mirror: tools/sessions/generate_agents.py:8-10 keeps role cards out of the directory; no architecture-reviewer hit in `.agents/` or `.codex/`. docs/ai/agents.md:139 and docs/ai/ticket-lifecycle.md:262 describe the agent (doc step).
- Route: the card is owned by agent-working (route.py).

## 2. Pipeline Review phase (read only)
`.claude/workflows/implement-ticket.js:1096-1155`: agentType architecture-reviewer, reads plan.md, investigation.md and the ticket, seven rule checks, `REVIEW_SCHEMA` verdict enum APPROVED/NEEDS_CHANGES/BLOCKED (:1102); any non-APPROVED stops the run. Architecture-Verify and its shadow are at :1414-1479.
No behaviour change if design-fit runs only when the prompt names `design-fit`, and FIT/COUPLED/OWNER_DECISION are never returned otherwise. Neither prompt contains that word.

## 3. Trigger rule placement
No file is auto-loaded by every planner at plan stage except CLAUDE.md and the role cards, both out of scope. docs/guidelines/session_roles/functions/planner.md injects only `## Card` (:11).

| Option | Who reads it | Owner (route.py) | Weakness |
|---|---|---|---|
| A. New section in docs/guides/delivery_process.md (659 lines), near "Delivery routes" (:85-111) | Planners who open the guide; lead can cite it | unowned | Not loaded by itself. Short path (:111) skips plan review for R0/R1, so the rule must say the trigger applies regardless of route |
| B. Non-injected section in functions/planner.md | Only who opens the role source | agent-working | Weakest reach; cards do not point to it |
| C. Trigger clause in the card's frontmatter `description:` | Every session with the Agent tool sees it in the agent-type list | agent-working | Must be one line; adds to every seat's start context |
| (new guide) | Only who follows a link | unowned | One more file nobody loads |

Recommend A (full rule, with "when not to run") plus C (one clause naming the trigger and the guide section). Lead enforcement is #1093 7799831239: found at line 56 of the main checkout's `agent-working/lead/rules_in_force.md`; `git show origin/main:` of that file has no hit for the id.

## 4. Roadmap source for the consumer test
| Candidate | Size | Change rate | Fit |
|---|---|---|---|
| m1_status_and_backlog_1217.md | 38 lines, 4.6k chars | dated snapshot | outside repo |
| todos/TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC.md | 172 lines, 20.4k chars | ~10 commit dates since 11-09, last 12-06 | in repo; Scope at :34-57 lists children |
| docs/plans/systemic_world/roadmap.md | 1,596 lines, 144k chars | 4 commits since 11-17 | too big; "PROPOSED, not owner-approved" |
| docs/plans/systemic_world/cognition_milestone_design.md | 735 lines, 71k chars | not measured | next milestone; headings only |

Correction to the ticket's answer (3): there is no M1 epic todos folder. The M1 epic and its children are flat files in `agent-working/tickets/todos/` (plus some in inprogress/ and done/).
Recommend: the current milestone epic ticket's `## Scope` list as the one source, then the headings of cognition_milestone_design.md for post-M1 consumers. It stays current because child tickets are added there at filing. It carries no status, so a child in done/ is not a "planned" consumer (check by filename). The M1 path goes stale at M1 close: write the card as "the current milestone epic" and give the path in the guide section, one place to change.

## 5. Bounded reading and caps
- Principles page: `docs/world_rules/design_principles.md` is absent on origin/main. Draft: 56 lines, 5,252 chars. Owner rpg-planner.
- registries/mechanisms.yaml: 3,902 lines, 297k chars, 114 entries (entity 58, world 26, region 14, faction 12, group 4). Entry median 1.5k chars, max 13.4k. 103 have `implemented_by`. Fields: id, layer, state, systems, summary, depends_on, implemented_by, verified.
- No query CLI: tools/mechanism_registry/registry.py:908-928 only validates. Layer is too broad to select by. Select by `implemented_by` paths the plan names (three S3-like paths gave 6 entries, 11.6k chars), else by id. A `python3 -c` that loads the YAML and prints id, state and `summary[:600]` needs no new tool.

Proposed caps: principles page whole (max 80 lines); ticket + plan.md whole, investigation.md first 150 lines; max 5 mechanism entries at 600 chars each; epic Scope (max 40 lines) plus max 2 child `## Request Summary`; max 10 tool calls; no other docs or src; output max 150 words.

## 6. Eval pair
S3 = TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES. 7f6680fb8 (14:46 +07) predates the hold (#1093 7799757328, 15:17 +07) and is the PR head on origin. f30cabcb6 is on the local branch only (checked out in another worktree); not on origin, so copy its texts into the stored artifact.

```
S=TCK-20261216-VAGUE-AND-APPROXIMATE-LEADS-CARRY-NO-COORDINATES
# pre-hold
git show 7f6680fb8:agent-working/stored_artifacts/$S/plan.md
git show 7f6680fb8:agent-working/tickets/done/$S.md
# reworked
git show f30cabcb6:agent-working/stored_artifacts/$S/plan.md
git show f30cabcb6:agent-working/tickets/done/$S.md
```
(investigation.md and test_plan.md sit beside plan.md.)

- Not self-contained. plan.md is 20 lines, identical at both shas, and only says "`AreaSearch` records". So are investigation.md and test_plan.md.
- The identity is only in the ticket's "Durable state" line (:79). Pre-hold: `AreaSearch: material, region_id, started_tick, expires_tick` (shorter than the code's field list). Reworked: `intent_kind, subject, region_id, ...; keyed intent kind, subject, region; fixed things only`.
- The key `material@region_id` appears in code (7f6680fb8:src/core/cognition.py:323-325). The `known_node_of` lifecycle coupling is in neither plan.md.
- No reworked plan text exists; give each arm ticket + plan.md in the same shape. These are post-close tickets (they include results and rulings).

Leaks:
- Principles draft lines 37-38 (P6) name #1154 AreaSearch as the bad example and describe the good shape. Both arms would be told the answer. The eval needs a copy without those lines, stated in the output; the published page may still carry them.
- Reworked ticket: the "2026-12-17, owner decision, behaviour-neutral: the search lifecycle does not know why..." note (near :99). Remove it from the control input. Also the "Shape" bullet in docs/guidelines/intentional_divergences.md 2.275, the new ch04 bullet and the f30cabcb6 commit message.
- `.claude/handover/drafts/rpg-planner-s3-neutral-areasearch-design-review.md` (main checkout) holds an earlier architecture-reviewer verdict on the rework; #1093 7800077363 states the owner accepted it. Do not supply either.
- This ticket (inprogress) states the expected verdicts. The eval reviewer must be given extracted files and told not to search.
- Pre-hold ticket: grep for hold/owner found no mention of the hold.

## Open points for the plan
1. Run the eval with a redacted principles draft, or in "principles page absent" state (then only CLAUDE.md's Architecture Rule, per scope 1).
2. Whether a session picks up the edited agent file without restart was not checked.
