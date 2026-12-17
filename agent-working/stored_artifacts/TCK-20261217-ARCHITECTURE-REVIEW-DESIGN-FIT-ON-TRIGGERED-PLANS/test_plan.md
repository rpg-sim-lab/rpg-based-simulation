---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261217-ARCHITECTURE-REVIEW-DESIGN-FIT-ON-TRIGGERED-PLANS
tags: [process-improvement]
---

# Test plan

Pytest on GitHub CI only.

- New tests/tools/test_architecture_reviewer_design_fit.py: the card has the mode heading, the three questions, each cap, the reply fields, the three verdicts and the fourth reply NOT REVIEWABLE (with its rerun line), and that the mode is added to the rule review; `description:` names design-fit; the guide has the section with the trigger's three cases and the "do not run" line; the epic path it names is a `TCK-*.md` path under `agent-working/tickets/` whose file name is found in `todos/`, `inprogress/` or `done/`.
- Existing pins stay green: tool list (test_wave1_agent_tools_frontmatter.py), the two Architecture-Verify strings (test_arch_verify_test_quality_findings.py), the dashboard glossary reading `.claude/agents/`.
- implement-ticket.js is unchanged (diff check in review); neither of its prompts contains `design-fit`.
- Eval (not pytest): the three runs in plan.md section 6, outputs and token use stored.
- AC4: word count of each reply at most 150; tool calls at most 10, read from each run's record.
