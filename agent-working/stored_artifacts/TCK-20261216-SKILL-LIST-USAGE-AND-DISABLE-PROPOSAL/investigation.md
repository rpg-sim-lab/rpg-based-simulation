---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261216-SKILL-LIST-USAGE-AND-DISABLE-PROPOSAL
artifact_type: investigation
phase: done
date: 2026-12-22
tags: [skills, agent-monitoring, process-improvement]
---

# Investigation

- `skill_usage_metric.py` / `build_skill_usage_section` count `tool == Skill` rows of `tools.jsonl` only, and those rows carry no seat and no slash-command channel.
- `real_token_usage.iter_transcript_files` walks the transcripts; `parse_transcript_file` drops tool inputs and user text, so it cannot name a skill. The new tool reuses the walker and reads the three channels itself.
- The walker's glob is `*rpg-based-simulation*`; rpg trees under `/mnt/data2/rpg-wt/` have their own project dirs (`*rpg-wt*`), so both globs are read.
- A seat's skill list is an `attachment` row of type `skill_listing` (`content`, `names`): exact per-entry chars. One current list on u24 is 65 entries, 26,739 chars.
- Use channels: `Skill` tool_use; a user row starting `<command-name>/x`; an injected `Base directory for this skill:` row with no `sourceToolUseID`. `invoked_skills` attachments are re-injections after compaction, not uses.
- Agent definitions have no `skills:` preload. Workflows in `.claude/workflows/` are listed as skills.
- Tag-routed skills come from `tag_registry.get_skill_mapping()`, as in the retro's `covered_by_other_channel`.
