---
status: historical
layer: architecture
authority: P1
audience: agent
ticket_id: TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH
phase: done
date: 2026-12-18
tags: [documentation]
---

# TCK-20261218-ROADMAP-RECORDS-M1-SLIMMING-AND-THE-POST-M1-PATH

## Title
The roadmap records the owner's milestone 1 slimming and the post-M1 path

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P1

## Route
R0

## Estimate
files 3; src 0; layers 0

## Request Summary
lead-planner-u24 (12-18) asked rpg-planner to update the M1 backlog and the roadmap §12.3/§12.5 disclosure plan to match the owner's rulings on the post-M1 milestone map v2 (#1093 7836525274, 7836541049), then send the revised M1 critical path and estimate.

## Scope
1. `docs/plans/systemic_world/roadmap.md` §12.5: an "Amended by the owner on 2026-12-18" block recording the four M1 cuts (item 7 deferred with done #1 disclosed-not-met for monster pairs plus a probe; R3 category 3 and item 5 ideas deferred; drive profiles to P1; record via nightly SimQ with the 3x5x5000 fallback), the P2 exception and the evidence tiers.
2. §12.5 "In scope": item 7 marked deferred and out of the done list.
3. §12.4: note that the living society/wild items move into the path as P5/P7; magic stays.
4. New §12.6: the post-M1 path table (observer-only lens; P0-P8 order; P9 stays in §12.4).
5. File the todo for the disclosure probe the owner asked for (faction-hostility decisions listed, a new name read is red).

## Out of Scope
The M1 status file outside the repo (/mnt/data2/rpg-measure/status, updated separately). Editing the item 7 ticket itself (stays parked in inprogress; its owner lane moves it at P5). The nightly SimQ design (separate, owner 7836193209 item 2).

## Acceptance Criteria
1. Every 12-18 owner ruling on the map and the slimming appears in the roadmap with its #1093 comment id, and nothing beyond them.
2. The disclosure-probe todo exists with its owner and its link to item 12.
3. tests/docs passes (GitHub CI); frontmatter valid.

## Related Tickets
- TCK-20261109-M1-RECORD-AND-M1-DISCLOSURE (item 12, the record)
- TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS (filed here)

## Related Docs
- docs/plans/systemic_world/roadmap.md (§12.3-§12.6)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/drafts/post_m1_milestone_map.md (sha256 01e798b9, the map the owner ruled on)
- .claude/handover/drafts/rpg-designer-post-m1-playable-pieces.md (sha256 80d9e3e8)

## Related Code Areas
None (docs).

## Assumptions / Open Questions
§12.5 says a change needs an owner ruling logged first; both rulings are on #1093 (7836525274, 7836541049) before this edit.

## Durable state, lifecycle and clocks
N/A: docs only.

## Problem
The roadmap still lists item 7 and the deferred items as M1 done criteria and keeps P5/P7 out of the plan, so seats would plan against superseded scope.

## Approach
Record the rulings verbatim in substance, each with its comment id, as an amendment block in §12.5 (the section's own change-control pattern), plus a §12.6 path table.

## Revert Path
Revert the doc commit; the owner rulings on #1093 stay authoritative either way.

## Implementation Notes
Hand-orchestrated by rpg-planner from origin/main 0fa906562. The amendment block sits after the 2026-11-16 amendment in §12.5, following that section's own change-control pattern; §12.6 is new. Each line cites its #1093 comment. The lead's 12-18 check that the mid-run-spawn senses fix is BEHAVIOUR tier is not a roadmap item and is not written here.

## Test Summary
Frontmatter validated (validate_frontmatter.py, 3 files OK). No local pytest: host job q94 was running (no pytest during measurement runs); tests/docs runs in GitHub CI.

## Files Changed
- docs/plans/systemic_world/roadmap.md
- agent-working/tickets/todos/TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS.md (new)
- this ticket

## Completion Summary
The roadmap now records the owner's 12-18 milestone 1 slimming (§12.5 amendment, item 7 marked deferred), the move of the living society/wild into the path (§12.4 note) and the post-M1 path (§12.6). The probe todo the owner's ruling requires is filed for the record (item 12).
